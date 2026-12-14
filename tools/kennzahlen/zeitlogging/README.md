# Zeitlogging aus tymeprint

Macht unser Zeitlogging aus [tymeprint](https://tymeprint.com/worklogs) für die Kennzahlen auswertbar ([team#57](https://github.com/m324-ap23a-team3/team/issues/57), Z1). Grundlage für «Schätzung vs. Ist» und die Zeitanteile ([team#58](https://github.com/m324-ap23a-team3/team/issues/58)).

## Wie die Daten aus tymeprint kommen

Über die **API** von tymeprint (`GET /api/Worklog?from=…&to=…`), dieselbe, die die Web-App und unser Skill `tymeprint-worklogs` verwenden. Sie liefert nur die Einträge der **angemeldeten Person**: Einen Abruf für das ganze Team gibt es nicht. Jedes Teammitglied exportiert deshalb seine eigenen Einträge.

| Schritt | Wer | Befehl |
|---|---|---|
| 1. Anmelden (einmal pro Woche) | jede Person | `python .claude/skills/tymeprint-worklogs/tymeprint.py login --email <deine tymeprint-Adresse>`, danach `verify --code <Code aus der E-Mail>` |
| 2. Eigene Einträge exportieren | jede Person | `python tools/kennzahlen/zeitlogging/tymeprint_export.py export --wer <Vorname>` |
| 3. Zusammenfassen | eine Person, die alle vier Dateien hat | `python tools/kennzahlen/zeitlogging/tymeprint_export.py aggregieren` |

Voraussetzung: Python ab 3.9, keine zusätzlichen Pakete. Zeitraum: `--von` und `--bis`, Standard ist der ganze Projektzeitraum ab 09.11.2026.

| Ausgabe | Inhalt | Im Repo? |
|---|---|---|
| `tools/kennzahlen/lokal/zeitlogging-<vorname>.csv` | eine Zeile pro Eintrag: `datum, wer, ticket, art, minuten, beschreibung, projekt, task` | **nein**, der Ordner steht in `.gitignore` |
| `docs/kennzahlen/daten/zeitlogging.csv` | Summe pro Tag, Ticket, Art und Projekt: `datum, ticket, art, projekt, minuten, eintraege, grund` | ja, ohne Namen und ohne Beschreibungen. Nur bei Art `Warten` steht der Grund dabei (Text nach «auf», für [team#58](https://github.com/m324-ap23a-team3/team/issues/58)) |

Die aggregierte Datei ist die Schnittstelle zum Sammelskript ([team#54](https://github.com/m324-ap23a-team3/team/issues/54)): Es liest diese CSV, egal in welcher Sprache es geschrieben ist.

## Login und Token

Das Token von tymeprint liegt nur auf dem eigenen Rechner in `~/.tymeprint/` (15 Minuten gültig, wird über ein Cookie erneuert). Es steht nie im Repo, in keiner CSV und in keiner Ausgabe des Skripts. Das Export-Skript meldet sich nicht selbst an, sondern verwendet die Sitzung des Hilfsskripts aus dem Skill.

## Rohdaten oder aggregiert

**Vorschlag, im Team zu bestätigen:** Ins öffentliche Repo kommen nur aggregierte Werte. Die Zeilen pro Person bleiben lokal.

| | Rohdaten pro Person im Repo | nur aggregiert (Vorschlag) |
|---|---|---|
| Öffentlich sichtbar | wer an welchem Tag wie viele Minuten woran gearbeitet hat, mit Beschreibung | Minuten pro Tag, Ticket und Art für das ganze Team |
| Reicht für die Kennzahlen aus team#58 | ja | ja, sie brauchen keine Namen |
| Nachweis pro Person für die Lehrperson | im Repo | in tymeprint selbst, dort hat jede Person ihre Einträge |

Folge des Vorschlags: Für Schritt 3 müssen die vier lokalen Dateien bei einer Person zusammenkommen, z. B. über den Team-Chat. Entscheidet das Team anders, genügt es, den Ordner `lokal` aus `.gitignore` zu nehmen.

## Wie Ticket und Art bestimmt werden

tymeprint kennt Projekt, Task und Beschreibung, aber weder ein Ticket noch die Art aus dem [Zeitlogging-Auftrag](https://gitlab.com/ch-tbz-it/Stud/m324/-/blob/nuy/Zeitlogging.md). Beides leitet das Skript ab.

**Ticket**, in dieser Reihenfolge:

| Regel | Beispiel | Ergebnis |
|---|---|---|
| Erstes `repo#nummer` in der Beschreibung (`team`, `ms1`, `ms2`, `infra`) | «ms2#5 Validierung Datum und Status» | `ms2#5` |
| Sonst das Projekt als Dauerauftrag | Projekt `Meetings` | `Meetings` |
| | Projekt `Theorie` oder `Plenumsunterricht` | `Theorie` |
| | Projekt `Einrichtung` | `Einrichten` |
| Sonst | «alle ms1/2 Tickets erledigt» | `ohne Ticket` |

Die Schreibweise `repo#nummer` ist dieselbe wie in Commits und lässt sich direkt mit den GitHub-Issues verknüpfen. Ein `#5` ohne Repo zählt nicht, weil es in vier Repos vier verschiedene Tickets sein können. Stehen mehrere Tickets in einer Beschreibung, zählt die ganze Zeit auf das erste.

**Art**, in dieser Reihenfolge:

| Regel | Art |
|---|---|
| Projekt `Meetings` | `Meeting` |
| «Incident» in der Beschreibung | `Incident` |
| «warten», «wartet», «gewartet» oder «Wartezeit» in der Beschreibung | `Warten` |
| Projekt `Theorie` oder `Plenumsunterricht` | `Lernen` |
| alles andere | `Arbeit` |

Damit die Auswertung stimmt, beim Loggen in tymeprint:

- das Ticket als `repo#nummer` an den Anfang der Beschreibung schreiben, pro Eintrag ein Ticket
- Wartezeit als eigenen Eintrag mit «Warten auf …» und dem Grund erfassen
- Störungen mit «Incident» in der Beschreibung erfassen

`export` listet am Ende alle Einträge ohne Ticket auf. Diese in tymeprint ergänzen und nochmals exportieren.

## Grenzen

- `Warten` und `Incident` gibt es nur, wenn sie so in der Beschreibung stehen. Sonst zählt die Zeit als `Arbeit`, und die beiden Anteile sind zu tief.
- Ein Eintrag mit mehreren Tickets wird ganz dem ersten zugerechnet.
- Das Datum ist der Tag in Schweizer Zeit.
- Fehlt der Export einer Person, sind die Summen zu tief. `aggregieren` warnt, wenn weniger als vier Personen dabei sind.

## Tests

```bash
python -m unittest discover -s tools/kennzahlen/zeitlogging
```

Zehn Tests für die Regeln oben, ohne Netzwerk und ohne Login.
