# DORA-Kennzahlen: Deployment Frequency und Lead Time for Changes

Zwei der vier [DORA-Kennzahlen](https://dora.dev/guides/dora-metrics-four-keys/) für Z1 ([team#55](https://github.com/m324-ap23a-team3/team/issues/55)). Sie messen das **Tempo** unserer Auslieferung: wie oft wir ausliefern und wie lange eine Änderung bis in Produktion braucht. Die Stabilität (Change Failure Rate, Time to Restore) steht in [DORA_Stabilitaet.md](./DORA_Stabilitaet.md).

Alle Werte stammen aus dem [Sammelskript](../../tools/kennzahlen/) und den CSV-Dateien in [`daten/`](./daten/). Neu rechnen: `python tools/kennzahlen/sammeln.py`.

## Was als Produktion zählt

**temp-01 ist Produktion, aws-01 wird getrennt ausgewiesen**, wie in [DORA_Stabilitaet.md](./DORA_Stabilitaet.md#was-als-produktion-zählt) begründet: temp-01 ist dauernd unter <https://m324.opten.beer> erreichbar, aws-01 nur, solange das AWS Learner Lab läuft. Bestätigt im Review von [#72](https://github.com/m324-ap23a-team3/team/pull/72). Die Festlegung steht an einer Stelle (`PRODUKTION` in `tools/kennzahlen/dora_stabilitaet.py`) und gilt für alle vier Kennzahlen.

## Der Weg einer Änderung in Produktion

```mermaid
flowchart LR
    C[Erster Commit<br/>im PR] --> M[PR in main<br/>ms1/ms2]
    M --> R[Release vX.Y.Z<br/>ms1/ms2]
    R --> P[Release-PR<br/>in infra gemergt]
    P --> D[Deploy temp-01<br/>grün]
```

Jede Etappe hinterlässt eine Spur in GitHub, die das Skript sammelt:

| Etappe | Quelle | CSV |
|---|---|---|
| Erster Commit, PR erstellt und gemergt | PRs in `main` von ms1 und ms2 | `app_prs.csv` |
| In welchem Release der PR steckt | Commits zwischen zwei Release-Tags (Merge-Commit des PRs) | `release_commits.csv`, `releases.csv` |
| Welcher Release-PR die Version ausliefert | erster gemergter Release-PR in `infra` mit dieser oder einer höheren Version | `release_prs.csv` |
| Wann sie in Produktion läuft | erster grüner Lauf von «Deploy temp-01» nach dem Merge des Release-PRs | `workflow_laeufe.csv` |

## Deployment Frequency

| | |
|---|---|
| **Definition** | Anzahl erfolgreicher Deployments in Produktion pro Woche |
| **Quelle** | `workflow_laeufe.csv`: grüne Läufe von «Deploy temp-01» in `infra` |
| **Berechnung** | Pro Kalenderwoche (Montag bis Sonntag, UTC) zählen. Zusätzlich «davon Release»: Läufe, die ein Release-PR ausgelöst hat (eine neue Version von ms1 oder ms2), im Unterschied zu Änderungen an der Konfiguration. Wochen vor dem ersten Deployment zählen nicht in Mittel und Median, weil es noch keine Produktion gab. |
| **Ergebnis** | `deployment_frequenz.csv` (pro Woche), `tempo.csv` (Mittel, Median, Min, Max) |

**Pro Woche oder pro Modultag:** Bei uns dasselbe. Wir arbeiten einmal pro Woche am Modultag (Montag), und alle Deployments fanden an einem Modultag statt (Spalte `tage_mit_deployment` ist immer 1).

**Warum aussagekräftig:** Kleine, häufige Deployments sind das Ziel von CD. Die Zahl zeigt, ob wir Änderungen einzeln ausliefern oder sammeln. Rote Läufe zählen nicht, sie stehen in der Change Failure Rate.

## Lead Time for Changes

| | |
|---|---|
| **Definition** | Zeit vom ersten Commit einer Änderung bis sie in Produktion läuft |
| **Quelle** | alle Etappen oben |
| **Berechnung** | Pro gemergtem PR in ms1 und ms2: Ende des ersten grünen Deploy-Laufs auf temp-01 nach dem Release-PR minus Autordatum des ersten Commits im PR (ohne Merge-Commits wie «Merge branch 'main'»). Ausgewiesen: Median, Mittel und Spannweite (Min bis Max). Zusätzlich die drei Etappen Entwicklung (erster Commit bis Merge), bis Release (Merge bis Release veröffentlicht) und bis Produktion (Release bis Deployment). |
| **Ergebnis** | `lead_time.csv` (pro PR mit Etappen), `tempo.csv` |

**Entscheid: ab dem ersten Commit, nicht ab der PR-Erstellung.** So definiert DORA die Kennzahl, und so ist sie mit anderen Teams vergleichbar. Die Lead Time ab PR-Erstellung rechnet das Skript trotzdem mit (`ab_pr_h`). Bei uns sind beide praktisch gleich: Der erste Commit entsteht 1 bis 34 Sekunden vor dem PR (Median 9 s), weil wir lokal arbeiten und erst am Schluss committen, pushen und den PR öffnen. Arbeit, die vor dem ersten Commit liegt, misst keine der beiden Varianten.

**Warum aussagekräftig:** Die Lead Time zeigt, wie schnell eine fertige Änderung beim Benutzer ankommt. Die Etappen zeigen, wo die Zeit liegt: in der Entwicklung und im Review, im Release oder in der Auslieferung.

## Stand 14.12.2026

Zeitraum 09.11. bis 14.12.2026, aus `tempo.csv` und `deployment_frequenz.csv`:

**Deployment Frequency (temp-01)**

| Woche ab | KW | Deployments | davon Release | aws-01 |
|---|---|---|---|---|
| 09.11. bis 23.11. | 46 bis 48 | – | – | – (noch keine Produktion) |
| 30.11. | 49 | 7 | 4 | 0 |
| 07.12. | 50 | 6 | 4 | 7 |
| 14.12. | 51 | 3 | 2 | 0 |
| **Median pro Woche** | | **6** (Spannweite 3 bis 7) | **4** (2 bis 4) | |

**Lead Time for Changes**

| Umfang | PRs | Median | Mittel | Spannweite |
|---|---|---|---|---|
| alle PRs in Produktion | 22 | **1,1 h** | 69,3 h | 0,3 h bis 335,8 h |
| PRs gemergt ab dem ersten Deployment (30.11.) | 13 | **0,4 h** | 13,5 h | 0,3 h bis 169,2 h |

Etappen über alle 22 PRs (Median): Entwicklung 0,2 h, bis Release 0,5 h, bis Produktion 0,1 h. Noch nicht in Produktion: ms1#25 (kein Release seit dem Merge, ändert nur einen Workflow).

**Einordnung:**

- **Die langen Lead Times haben zwei Ursachen.** Fünf PRs wurden zwischen 16.11. und 23.11. gemergt und kamen erst mit dem ersten Deployment am 30.11. auf temp-01 (168 h bis 336 h, fast alles in der Etappe «bis Release»). Zwei PRs waren je eine Woche offen, von einem Modultag zum nächsten: ms2#11 (US3 Ticket erfassen, 168 h) und ms2#13 (Validierung Datum und Status, 169 h). Bei ihnen liegt die Zeit in der Entwicklung; Release und Auslieferung dauerten danach unter einer Stunde.
- **Ab dem ersten Deployment liegt der Median bei 0,4 h.** Einziger Ausreisser ist ms2#13.
- **Release und Auslieferung sind schnell.** Vom Release bis zur Produktion vergehen höchstens 0,6 h, im Median 6 Minuten. Die Pipeline ist nicht der Engpass; wenn eine Änderung lange braucht, dann bis zum Merge.
- **Deployment Frequency:** Wir deployen mehrmals pro Woche, aber nur am Modultag. Nach DORA-Einteilung ist das «zwischen einmal pro Tag und einmal pro Woche». Mehr ist bei einem Arbeitstag pro Woche nicht zu erwarten.
- **Wenig Daten:** Drei Wochen mit Produktion und 22 PRs. Die Werte zeigen eine Richtung, sind aber kein stabiler Durchschnitt.

## Grenzen

- Gezählt werden nur PRs in ms1 und ms2. Änderungen an `infra` (Deploy-Konfiguration, Workflows) zählen in der Deployment Frequency, aber nicht in der Lead Time.
- Ein PR ohne neues Release (z. B. nur Workflow oder Doku) bleibt «ohne Release», bis das nächste Release ihn mitnimmt. Er erscheint unter «noch nicht in Produktion».
- Eine Version, die nur auf aws-01 ausgeliefert wurde, zählt nicht als «in Produktion».
- Releases werden unabhängig vom Zeitraum gesammelt; die Deploy-Läufe nur im Zeitraum. Mit `--bis` vor dem Deployment bleibt ein PR deshalb «Release nicht deployt».
