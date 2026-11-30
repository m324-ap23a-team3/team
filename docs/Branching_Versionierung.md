# Branching-Strategie und Versionierung

Themenblock gemäss D1/D2. Teil 1 beschreibt, wie wir mit Branches arbeiten ([team#17](https://github.com/m324-ap23a-team3/team/issues/17)), Teil 2, wie unsere Services ihre Versionsnummer bekommen ([team#18](https://github.com/m324-ap23a-team3/team/issues/18)).

**Inhalt**

1. [Branching-Strategie](#1-branching-strategie)
2. [Versionierung](#2-versionierung)
3. [Änderungsverlauf](#3-änderungsverlauf)

---

## 1. Branching-Strategie

> **Offen:** Die ausführliche Beschreibung (Branch-Typen, Merge-Wege, Diagramm, Anwendungsbeispiel) folgt mit [team#17](https://github.com/m324-ap23a-team3/team/issues/17). Hier steht nur, was heute schon gilt und worauf sich die Versionierung in Teil 2 stützt.

| Was | Stand heute |
|---|---|
| Hauptzweig | `main` ist in `ms1` und `ms2` geschützt und immer auslieferbar |
| Änderungen | nur über Pull Request mit 1 Approval und grünem Check `test` |
| Branches | kurzlebig, vom aktuellen `main`: `feature/<issue-nr>-<kurzname>`, `docs/…`, `chore/…` |
| Commits | `m324-ap23a-team3/<repo>#<nr> Kurzbeschreibung` ([Arbeitsprozess](./Meetings_Arbeitsprozesse.md#6-arbeitsprozess-eines-tickets)) |
| Release- oder Hotfix-Branches | keine |

---

## 2. Versionierung

Wir versionieren nach [Semantic Versioning 2.0.0](https://semver.org/lang/de/): `MAJOR.MINOR.PATCH`, z. B. `1.3.2`.

### 2.1 Was wird versioniert

| Repo | Version | Begründung |
|---|---|---|
| `ms1` | eigene Version | eigener Service mit eigener Pipeline und eigenem Image |
| `ms2` | eigene Version | eigener Service mit eigener Pipeline und eigenem Image |
| `team`, `infra` | keine | Dokumentation und Konfiguration, kein auslieferbares Artefakt |

Jeder Service zählt für sich. `ms1` kann bei `1.2.0` stehen, während `ms2` bei `1.0.1` steht. Es gibt keine gemeinsame Version für das Gesamtsystem.

### 2.2 Wann Major, Minor, Patch

Massgebend ist die **öffentliche Schnittstelle** eines Service, also alles, worauf sich jemand ausserhalb verlässt:

- die HTTP-API: Routen, Felder und Datentypen in Request und Response, Statuscodes, Fehlerformat
- die Konfiguration: Namen der Einstellungen und Umgebungsvariablen (z. B. `ConnectionStrings__Ms2Db`)

| Teil | Wann erhöhen | Zurücksetzen | Beispiele aus unserem Projekt |
|---|---|---|---|
| **MAJOR** | Die Änderung ist **nicht abwärtskompatibel**: Wer den Service bisher korrekt benutzt hat, muss etwas anpassen. | MINOR und PATCH auf 0 | Feld `beitrittsdatum` in MS1 wird umbenannt. `GET /api/mitarbeiter` liefert die Liste direkt statt in `mitarbeiter[]`. Ein bisher optionales Feld wird Pflicht. Eine Umgebungsvariable wird umbenannt. |
| **MINOR** | **Neue Funktion**, abwärtskompatibel: Bisherige Aufrufe funktionieren unverändert. | PATCH auf 0 | Neuer Endpunkt `GET /api/tickets`. Neues optionales Feld `reviewDatum` im Request von MS2. Neues Feld in einer Response. |
| **PATCH** | **Fehlerbehebung** oder interne Änderung, ohne neue Funktion und ohne Änderung der Schnittstelle. | nichts | Falsche Fehlermeldung korrigiert. Paket aktualisiert. Refactoring. Datenbank-Retries angepasst. |

Regeln dazu:

- **Im Zweifel die höhere Stufe.** Ein unnötiger MAJOR kostet nichts, ein versteckter Bruch in einem MINOR schon.
- **Strengere Validierung ist ein Bruch**, wenn bisher gültige Requests danach abgelehnt werden (MAJOR). Wird nur ein bisher falsch angenommener Wert korrekt abgelehnt, ist es eine Fehlerbehebung (PATCH).
- **Mehrere Änderungen in einem Release:** Es zählt die höchste Stufe.
- **Reine Doku-, Test- oder Pipeline-Änderungen** ergeben keine neue Version.
- **Eine veröffentlichte Version wird nie verändert.** Ein Tag wird nicht verschoben und nicht gelöscht. Ist eine Version fehlerhaft, folgt eine neue.

### 2.3 Version 0.x und 1.0.0

| Version | Bedeutung |
|---|---|
| `0.y.z` | Entwicklung bis zur Abnahme von P2. Die API darf sich noch ändern. MINOR für jede fertige Funktion, PATCH für Korrekturen. |
| `1.0.0` | «Applikation Version 1.0» gemäss P2: Alle User Stories des Service sind umgesetzt, getestet und abgenommen. Ab hier gelten die Regeln aus 2.2 streng. |

### 2.4 Wie eine Version entsteht

Eine Version ist ein **annotierter Git-Tag** `v<MAJOR>.<MINOR>.<PATCH>` auf einem Commit in `main` des jeweiligen Service-Repos.

1. Die Änderung ist über einen Pull Request in `main` gemergt, die Pipeline auf `main` ist grün.
2. Die Person, die den Release macht, bestimmt die Stufe nach 2.2 aus den Änderungen seit dem letzten Tag:
   ```bash
   git switch main && git pull
   git describe --tags --abbrev=0        # letzte Version, z. B. v1.1.0
   git log v1.1.0..HEAD --oneline        # was ist seither dazugekommen?
   ```
3. Tag setzen und pushen:
   ```bash
   git tag -a v1.2.0 -m "ms2 1.2.0: GET /api/tickets"
   git push origin v1.2.0
   ```

Nicht jeder Merge ergibt eine Version. Getaggt wird, wenn ein Stand ausgeliefert werden soll: mindestens vor jeder Abnahme und vor jedem Deployment in P4.

Die Schreibweise ist fest: Git-Tag mit `v` (`v1.2.0`), Image-Tag ohne (`ms2:1.2.0`).

### 2.5 Bezug zur Branching-Strategie

```mermaid
gitGraph
    commit id: "Grundstruktur"
    branch feature-a
    commit id: "US3 erfassen"
    checkout main
    merge feature-a tag: "v0.1.0"
    branch feature-b
    commit id: "Datum prüfen"
    checkout main
    merge feature-b tag: "v0.2.0"
    branch fix-c
    commit id: "Meldung korrigiert"
    checkout main
    merge fix-c tag: "v0.2.1"
```

| Regel | Folge für die Versionierung |
|---|---|
| `main` ist immer auslieferbar | Jeder Commit auf `main` kann getaggt werden. |
| Tags nur auf `main` | Auf Feature-Branches gibt es keine Versionen. Eine Version enthält nur reviewten Code mit grüner Pipeline. |
| Keine Release-Branches | Es gibt nur eine aktuelle Version pro Service. Ältere Versionen pflegen wir nicht parallel. |
| Keine Hotfix-Branches | Ein dringender Fix ist ein normaler kurzer Branch von `main` mit Pull Request und ergibt danach einen PATCH. |
| Rollback | Zurück geht es, indem die vorherige Version wieder deployt wird, nicht durch Verschieben eines Tags. |

Im Pull Request steht, welche Stufe die Änderung auslöst, sobald sie die Schnittstelle betrifft. So ist beim Taggen klar, was seit der letzten Version dazugekommen ist.

### 2.6 Version und Artefakt

**Stand heute:** Die Pipeline publiziert bei jedem Push auf `main` ein Image mit dem Commit-SHA und mit `latest` (`ghcr.io/m324-ap23a-team3/ms2:<sha>`). Auf Git-Tags reagiert sie noch nicht, und es ist noch keine Version getaggt.

**Ziel (P3 Teil B, P4):**

| Auslöser | Image-Tag | Verwendung |
|---|---|---|
| Push auf `main` | `sha-<kurz>` | jeder Stand ist eindeutig auffindbar |
| Git-Tag `v1.2.0` | `1.2.0` | Release, wird deployt |

Für Deployments verwenden wir eine feste Version und nie `latest`, weil `latest` bei jedem Build auf ein anderes Image zeigt. Umgesetzt wird das mit [team#27](https://github.com/m324-ap23a-team3/team/issues/27) (Tag-Schema), [team#28](https://github.com/m324-ap23a-team3/team/issues/28) (Publish-Job) und [team#33](https://github.com/m324-ap23a-team3/team/issues/33) (Release aus dem Git-Tag).

### 2.7 Abhängigkeit zwischen den Services

MS2 ruft `GET /api/mitarbeiter` von MS1 auf und liest `mitarbeiter[].id`. Die Version von MS1 sagt deshalb direkt, ob MS2 betroffen ist:

| Neue Version von MS1 | Bedeutung für MS2 |
|---|---|
| PATCH oder MINOR | MS2 läuft unverändert weiter. |
| MAJOR | Vor dem Deployment prüfen, ob MS2 angepasst werden muss. Falls ja, erhält MS2 ebenfalls eine neue Version. |

### 2.8 Beispiele

Ein möglicher Verlauf für `ms2`:

| Änderung | Stufe | Version |
|---|---|---|
| `POST /api/tickets` erfasst Tickets (ms2#4) | erste Funktion | `0.1.0` |
| Review- und Done-Datum im Request, mit Validierung (ms2#5) | MINOR | `0.2.0` |
| Fehlermeldung bei unbekanntem Status korrigiert | PATCH | `0.2.1` |
| US3 vollständig, P2 abgenommen | – | `1.0.0` |
| Neuer Endpunkt `GET /api/tickets` | MINOR | `1.1.0` |
| Paket mit Sicherheitslücke aktualisiert | PATCH | `1.1.1` |
| `status` wird als Zahl statt als Text erwartet | MAJOR | `2.0.0` |

Und für `ms1`:

| Änderung | Stufe | Version |
|---|---|---|
| US1 und US2 umgesetzt, P2 abgenommen | – | `1.0.0` |
| Neuer Endpunkt `GET /api/mitarbeiter/{id}` | MINOR | `1.1.0` |
| Sortierung der Liste korrigiert | PATCH | `1.1.1` |
| `GET /api/mitarbeiter` liefert die Liste direkt statt in `mitarbeiter[]` | MAJOR | `2.0.0`, MS2 muss angepasst werden |

---

## 3. Änderungsverlauf

| Datum | Änderung |
|---|---|
| 30.11.2026 | Erste Version: Versionierung nach Semantic Versioning (team#18). Branching-Strategie als Kurzfassung des heutigen Stands, ausführlich mit team#17. |
