# Sammelskript für die Kennzahlen (Z1)

Sammelt die Rohdaten für die Z1-Kennzahlen reproduzierbar aus unserem System ([team#54](https://github.com/m324-ap23a-team3/team/issues/54)). Die Messwerte stammen aus GitHub und dem Zeitlogging, nicht von einer KI ([Z1_Kennzahlen.md](https://gitlab.com/ch-tbz-it/Stud/m324/-/blob/nuy/Projekt/Z1_Kennzahlen.md)). Aus den CSV-Dateien entsteht später der Report ([team#59](https://github.com/m324-ap23a-team3/team/issues/59)).

## Voraussetzungen

| | |
|---|---|
| Python | ab 3.9, keine zusätzlichen Pakete |
| GitHub CLI | [`gh`](https://cli.github.com/), angemeldet mit `gh auth login` (Lesezugriff auf die Repos der Organisation) |

## Aufruf

Aus dem Wurzelordner des Repos `team`:

```bash
python tools/kennzahlen/sammeln.py                                  # alle Quellen, ganzes Projekt
python tools/kennzahlen/sammeln.py --von 2026-12-01 --bis 2026-12-14
python tools/kennzahlen/sammeln.py --quelle workflow_laeufe         # nur eine Quelle
```

| Parameter | Bedeutung | Standard |
|---|---|---|
| `--von` | Startdatum `JJJJ-MM-TT`, inklusiv | `2026-11-09` (Projektstart) |
| `--bis` | Enddatum `JJJJ-MM-TT`, inklusiv | heute |
| `--quelle` | nur diese Quelle sammeln, mehrfach möglich | alle |
| `--ziel` | Ordner für die CSV-Dateien | `docs/kennzahlen/daten/` |

Die Daten werden bei jedem Lauf vollständig neu geschrieben. Nach dem Lauf die geänderten CSV-Dateien committen, damit der Report auf einem nachvollziehbaren Stand beruht.

## Ausgabe

Eine CSV pro Quelle in [`docs/kennzahlen/daten/`](../../docs/kennzahlen/daten/), UTF-8, Komma als Trennzeichen, Zeitstempel in UTC (ISO 8601).

| Datei | Quelle | Inhalt | Für |
|---|---|---|---|
| `workflow_laeufe.csv` | GitHub Actions in `ms1`, `ms2`, `infra` | ein Lauf pro Zeile: `repo, workflow, workflow_datei, lauf_id, lauf_nummer, versuch, ausloeser, branch, commit, status, ergebnis, erstellt, gestartet, aktualisiert, dauer_s, url` | #55, #56 |
| `release_prs.csv` | gemergte PRs in `infra`, die den Image-Tag von `ms1` oder `ms2` setzen | `nummer, app, version, erstellt, gemergt, merge_commit, titel, url` | #55, #56 |
| `incidents.csv` | Issues mit Label `incident` in `team`, `ms1`, `ms2`, `infra` | `repo, nummer, titel, status, erstellt, geschlossen, url` | #56 |
| `releases.csv` | Releases von `ms1` und `ms2`, unabhängig vom Zeitraum | `repo, tag, version, veroeffentlicht, url` | #55 |
| `release_commits.csv` | Commits zwischen zwei Release-Tags | `repo, tag, commit`: welcher Commit mit welchem Release neu ausgeliefert wurde | #55 |
| `app_prs.csv` | in `main` gemergte PRs von `ms1` und `ms2` | `repo, nummer, titel, erster_commit, erstellt, gemergt, merge_commit, url` | #55 |
| `zeitlogging.csv` | tymeprint, aggregiert | wird nicht von diesem Skript, sondern vom Export aus [team#57](https://github.com/m324-ap23a-team3/team/issues/57) geschrieben | #58 |
| `board_tickets.csv` | GitHub Project #3 (Board) | ein Ticket pro Zeile: `ticket, repo, nummer, titel, zustand, geschlossen, board_status, schaetzung_min, phase, labels, parent, parent_titel`. Momentaufnahme, `--von` und `--bis` wirken nicht. Braucht den Scope `read:project` (`gh auth refresh -s read:project`) | #58 |

`dauer_s` ist die Zeit von `gestartet` bis `aktualisiert` und nur bei abgeschlossenen Läufen gesetzt. `ergebnis` ist leer, solange ein Lauf noch läuft.

### Kennzahlen

Nach den Quellen rechnet das Skript die Kennzahlen aus den CSV-Dateien im Zielordner und schreibt sie ebenfalls dorthin. Fehlt eine Eingabe, wird die Kennzahl übersprungen.

| Datei | Eingaben | Inhalt | Beschreibung |
|---|---|---|---|
| `deployment_frequenz.csv` | `workflow_laeufe`, `release_prs` | pro Kalenderwoche: Deployments in Produktion, davon Releases, Tage mit Deployment, andere Umgebungen | [DORA_Tempo.md](../../docs/kennzahlen/DORA_Tempo.md) |
| `lead_time.csv` | zusätzlich `releases`, `release_commits`, `app_prs` | pro PR: Release, Release-PR, Deploy-Lauf, Lead Time und Etappen in Stunden | [DORA_Tempo.md](../../docs/kennzahlen/DORA_Tempo.md) |
| `tempo.csv` | wie `lead_time` | Deployment Frequency und Lead Time: Mittel, Median, Min, Max | [DORA_Tempo.md](../../docs/kennzahlen/DORA_Tempo.md) |
| `schaetzung_ist.csv` | `board_tickets`, `zeitlogging` | pro geschlossenem Ticket: Schätzung, geloggte Zeit, Abweichung in Minuten und Prozent, Ausreisser | [Zeit.md](../../docs/kennzahlen/Zeit.md) |
| `zeitanteile.csv` | `zeitlogging` | Minuten und Anteil pro Art, gesamt und pro Modultag | [Zeit.md](../../docs/kennzahlen/Zeit.md) |
| `zeit.csv` | `board_tickets`, `zeitlogging` | Zusammenfassung: Median der Abweichung gesamt und pro Epic, Zeitanteile, Meeting-Anteil gegen 17 %, Warten nach Grund | [Zeit.md](../../docs/kennzahlen/Zeit.md) |
| `change_failure.csv` | `workflow_laeufe`, `release_prs` | ein Deployment pro Zeile, mit `fehlgeschlagen`, `grund`, `fall`, `wiederhergestellt`, `time_to_restore_min` | [DORA_Stabilitaet.md](../../docs/kennzahlen/DORA_Stabilitaet.md) |
| `stabilitaet.csv` | zusätzlich `incidents` | pro Umgebung und für Incidents: Change Failure Rate, Time to Restore (Median, Min, Max), offene Fälle | [DORA_Stabilitaet.md](../../docs/kennzahlen/DORA_Stabilitaet.md) |

Die Rechnung steht in `dora_tempo.py` und `dora_stabilitaet.py`. Eine neue Kennzahl kommt in `KENNZAHLEN` in `sammeln.py`: Funktion `(daten, stand, von)`, Spalten und die Namen der Quellen, die sie braucht.

### Weitere Quellen

Die Kennzahlen-Issues ergänzen die Quellen, die sie brauchen: Releases, Deployments und gemergte PRs ([#55](https://github.com/m324-ap23a-team3/team/issues/55), [#56](https://github.com/m324-ap23a-team3/team/issues/56)), Board-Feld «Schätzung (min)» ([#58](https://github.com/m324-ap23a-team3/team/issues/58)). Vorgehen in `sammeln.py`:

1. Funktion `name(von, bis)` schreiben, die eine Liste von Zeilen (dict) zurückgibt. Für GitHub `gh_api_zeilen(pfad, jq)` verwenden.
2. Spalten als Liste festlegen und beides in `QUELLEN` eintragen. Der Name wird zum Dateinamen `name.csv`.
3. Test in `test_sammeln.py` ergänzen und die Tabelle oben nachführen.

## Zugangsdaten

Das Skript enthält keine Tokens, Passwörter oder Keys und liest keine. Es ruft die GitHub CLI auf, die mit der eigenen Anmeldung (`gh auth login`) arbeitet. Das Token liegt nur im Schlüsselbund des eigenen Rechners. In GitHub Actions würde `GH_TOKEN: ${{ github.token }}` als Umgebungsvariable genügen.

## Warum Python

Vorschlag im Ticket war PowerShell 7. Umgesetzt ist **Python**, im Team zu bestätigen:

- Das Zeitlogging-Skript aus team#57 und das Hilfsskript des Skills `tymeprint-worklogs` sind bereits in Python. Mit einer Sprache bleibt die Werkzeugkette einheitlich und die Tests laufen gleich.
- Python 3 läuft wie PowerShell 7 auf Windows, macOS, Linux und in GitHub Actions (auf den Runnern vorinstalliert).
- Nur die Standardbibliothek: kein `pip install`, keine Abhängigkeiten zu pflegen.
- CSV, JSON und Datumsrechnung sind in der Standardbibliothek enthalten.

## Grenzen

- Die Actions-API liefert pro Abfrage mit Datumsfilter höchstens 1000 Läufe. Das Skript warnt, wenn ein Repo diese Grenze erreicht; dann den Zeitraum aufteilen.
- `--von` und `--bis` beziehen sich auf das Erstelldatum in UTC. Ein Lauf kurz nach Mitternacht Schweizer Zeit zählt zum Vortag.
- Läufe, die wegen eines Fehlers in der Workflow-Datei nicht starten, haben als `workflow` den Dateipfad statt des Namens.

## Tests

```bash
python -m unittest discover -s tools/kennzahlen
```

Ohne Netzwerk und ohne Login.
