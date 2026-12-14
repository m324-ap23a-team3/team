# DORA-Kennzahlen: Change Failure Rate und Time to Restore

Zwei der vier [DORA-Kennzahlen](https://dora.dev/guides/dora-metrics-four-keys/) für Z1 ([team#56](https://github.com/m324-ap23a-team3/team/issues/56)). Sie messen die **Stabilität** unserer Auslieferung: wie oft ein Deployment schiefgeht und wie schnell wir uns davon erholen. Die beiden anderen (Deployment Frequency, Lead Time for Changes) messen das Tempo: [DORA_Tempo.md](./DORA_Tempo.md).

Alle Werte stammen aus dem [Sammelskript](../../tools/kennzahlen/) und den CSV-Dateien in [`daten/`](./daten/). Neu rechnen: `python tools/kennzahlen/sammeln.py`.

## Was als Produktion zählt

**temp-01 ist Produktion, aws-01 wird getrennt ausgewiesen.** temp-01 ist das System, das dauernd unter <https://m324.opten.beer> erreichbar ist ([CD.md, Kap. 3](../CD.md#3-deployment-varianten)). aws-01 hängt am AWS Learner Lab und ist nur erreichbar, solange das Lab läuft. Dieselbe Festlegung gilt für [Deployment Frequency und Lead Time](./DORA_Tempo.md); ändert das Team sie, genügt es, `PRODUKTION` in `tools/kennzahlen/dora_stabilitaet.py` anzupassen.

Ein **Deployment** ist ein abgeschlossener Lauf der Workflows «Deploy temp-01» oder «Deploy aws-01» in `infra`. Jeder Merge auf `main`, der `deploy/<umgebung>/` ändert, startet einen solchen Lauf: Releases, Rollbacks und Änderungen an der Konfiguration.

## Was als fehlgeschlagene Änderung zählt

| Signal | Zählt? | Begründung |
|---|---|---|
| Deploy-Lauf rot (`failure`) | **ja** | Deployment oder Smoke Test ist gescheitert. Auf temp-01 setzt der Lauf die Images von vorher zurück, auf aws-01 nimmt Kubernetes die neue Version nicht in Betrieb. Die Änderung ist nicht wie gewollt in Produktion. |
| Deploy-Lauf abgebrochen (`cancelled`) | **ja** | Wurde bisher nur von Hand abgebrochen, weil der Lauf hing. Die Änderung ist ebenfalls nicht angekommen. |
| Rollback über einen Release-PR | **ja**, ausser geplanter Test | Ein PR setzt eine App auf eine tiefere Version als der PR davor. Fehlerhaft war das Deployment des zurückgenommenen PRs. Ausgenommen ist infra#38, der geplante Rollback-Test aus [infra#8](https://github.com/m324-ap23a-team3/infra/issues/8). |
| Issue mit Label `incident` | eigene Zeile | Lässt sich nicht automatisch einem Deployment zuordnen. Zählt deshalb nicht in die Change Failure Rate, aber in die Time to Restore der Incidents. |
| Patch-Release (z. B. ms2 v1.0.1) | **nein** | Bei uns kein Hotfix-Signal: v1.0.1 und v1.0.2 von ms2 enthalten neue Funktionen, weil die Stufe vor [D2](../Branching_Versionierung.md) noch nicht per Label gesteuert war. |

## Change Failure Rate

| | |
|---|---|
| **Definition** | Anteil der Deployments in Produktion, die fehlgeschlagen sind |
| **Quelle** | `workflow_laeufe.csv` (Deploy-Läufe in `infra`), `release_prs.csv` (Rollbacks) |
| **Berechnung** | fehlgeschlagene Deployments / alle Deployments × 100, pro Umgebung. Laufende und übersprungene Läufe zählen nicht. |
| **Ergebnis** | `change_failure.csv` (pro Deployment), `stabilitaet.csv` (Spalte `change_failure_rate_pct`) |

**Warum aussagekräftig:** Jedes Release geht ohne Staging direkt auf beide Umgebungen ([CD.md, Kap. 8](../CD.md#8-offene-risiken)). Ob Tests, Smoke Test und Review Fehler vor der Produktion abfangen, zeigt sich genau an dieser Zahl. Steigt sie, ist das ein Grund, über eine Staging-Stufe nachzudenken.

## Time to Restore

| | |
|---|---|
| **Definition** | Zeit vom Fehlschlag bis die Umgebung wieder ein erfolgreiches Deployment hat |
| **Quelle** | wie oben, dazu `incidents.csv` |
| **Berechnung** | Rote oder abgebrochene Läufe in Folge sind **ein Fall**. Er beginnt mit dem Ende des ersten fehlgeschlagenen Laufs und endet mit dem Ende des nächsten erfolgreichen Laufs in derselben Umgebung. Bei einem Rollback endet er mit dem erfolgreichen Deployment des Rollback-PRs. Bei Incidents: vom Erstellen bis zum Schliessen des Issues. Ausgewiesen werden Median, Minimum und Maximum der behobenen Fälle; offene Fälle separat mit ihrem Alter. |
| **Ergebnis** | `change_failure.csv` (Spalten `fall`, `wiederhergestellt`, `time_to_restore_min`), `stabilitaet.csv` |

**Warum aussagekräftig:** Fehler lassen sich nicht ganz vermeiden. Entscheidend für Benutzer ist, wie lange der Zustand dauert. Die Zahl zeigt, ob Smoke Test, automatischer Rollback und [Rollback-Runbook](https://github.com/m324-ap23a-team3/infra/blob/main/docs/rollback.md) in der Praxis schnell genug sind.

**Was sie nicht misst:** Ob Benutzer einen Ausfall bemerkt haben. Bei einem roten Lauf läuft auf temp-01 nach dem automatischen Rollback meist schon die alte Version, auf aws-01 bleibt sie dank Readiness-Probe ohnehin in Betrieb. Gemessen wird, wie lange die Änderung nicht sauber ausgeliefert ist. Eine Messung der Verfügbarkeit kommt mit dem Monitoring (Z3).

## Stand 14.12.2026

Zeitraum 09.11. bis 14.12.2026, aus `stabilitaet.csv`:

| Umgebung | Deployments | fehlgeschlagen | Change Failure Rate | Time to Restore |
|---|---|---|---|---|
| **temp-01 (Produktion)** | 16 | 0 | **0 %** | keine Fälle |
| aws-01 | 11 | 4 | 36 % | 1 Fall, seit 14.12.2026 09:23 UTC offen |
| Incidents | – | – | – | keine Issues mit Label `incident` |

**Einordnung:**

- **Zu wenig Daten für eine Aussage über die Time to Restore.** Es gibt keinen behobenen Fall. Das Skript weist das in der Spalte `hinweis` aus, solange weniger als 5 Fälle behoben sind.
- **Die 36 % auf aws-01 sind Ausfälle der Umgebung, keine fehlerhaften Änderungen.** Lauf 8 und 11 scheiterten, weil aws-01 per SSH nicht erreichbar war (Learner Lab gestoppt, «Connection timed out»). Lauf 9 und 10 hingen an derselben Stelle und wurden abgebrochen; seit [infra#41](https://github.com/m324-ap23a-team3/infra/pull/41) bricht SSH nach 15 s ab. Dieselben Versionen liefen auf temp-01 fehlerfrei. Das stützt die Festlegung von temp-01 als Produktion.
- **Der Rollback vom 14.12.2026** (infra#38, ms2 1.3.0 → 1.2.0 → 1.3.0) war ein geplanter Test und zählt nicht.
- **Keine Incidents**, auch weil wir das Label `incident` bisher nicht gebraucht haben. Störungen ab jetzt als Issue mit diesem Label erfassen, sonst bleibt diese Zeile leer.

## Grenzen

- Ein Deployment, das grün ist, aber einen Fehler ausliefert, den der Smoke Test nicht findet, zählt nur, wenn danach ein Rollback-PR oder ein `incident`-Issue folgt. Eine Korrektur «nach vorne» mit einer neuen Version erkennt das Skript nicht.
- Erkannt werden nur Rollbacks über Weg A (Workflow «Release-PR» von Hand). Ein Revert-PR (Weg B) heisst «Revert "ms2 … "» und wird nicht erkannt, Weg C (`kubectl rollout undo`) hinterlässt keine Spur in GitHub. Für die Kennzahl deshalb Weg A verwenden oder ein `incident`-Issue anlegen.
- Neue geplante Rollback-Tests müssen in `ROLLBACK_TESTS` in `dora_stabilitaet.py` eingetragen werden.
- Offene Fälle wachsen bei jedem Lauf des Skripts: `offen_laengster_min` misst bis zum Zeitpunkt des Laufs.
