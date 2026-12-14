# Kennzahlen aus dem Zeitlogging: Schätzung vs. Ist und Zeitanteile

Kennzahlen zu unserer Arbeitsweise für Z1 ([team#58](https://github.com/m324-ap23a-team3/team/issues/58)). Sie zeigen, wie gut wir schätzen und wohin unsere Zeit geht. Die Retro schaut jeden Modultag auf dieselben Fragen ([Meetings und Arbeitsprozesse, Kap. 8](../Meetings_Arbeitsprozesse.md#8-kontinuierliche-verbesserung)).

Alle Werte stammen aus dem [Sammelskript](../../tools/kennzahlen/) und den CSV-Dateien in [`daten/`](./daten/). Neu rechnen: `python tools/kennzahlen/sammeln.py`.

## Quellen

| Datei | Woher | Inhalt |
|---|---|---|
| `board_tickets.csv` | GitHub Project #3 (unser Board) | jedes Ticket mit Zustand, Feld «Schätzung (min)», Phase, Labels und Epic |
| `zeitlogging.csv` | [tymeprint](https://tymeprint.com/worklogs), über den [Export aus team#57](../../tools/kennzahlen/zeitlogging/) | geloggte Minuten pro Tag, Ticket und Art für das ganze Team, ohne Namen |

Verknüpft werden beide über das Ticket in der Schreibweise `repo#nummer`, z. B. `ms2#5`.

## Schätzung vs. Ist

| | |
|---|---|
| **Definition** | Wie weit die geloggte Zeit eines Tickets von seiner Schätzung abweicht, in Prozent der Schätzung |
| **Quelle** | Schätzung aus `board_tickets.csv`, Ist aus `zeitlogging.csv` (alle Arten zusammen, also auch Wartezeit) |
| **Berechnung** | Pro geschlossenem Ticket mit Schätzung: (Ist − Schätzung) / Schätzung × 100. `+50 %` heisst: anderthalbmal so lange wie geschätzt, `−50 %`: halb so lange. Zusammengefasst als **Median**, gesamt und pro Epic. Ein Ticket mit mindestens ±50 % gilt als **Ausreisser** und wird namentlich aufgeführt. Epics selbst zählen nicht. |
| **Ergebnis** | `schaetzung_ist.csv` (pro Ticket), `zeit.csv` (Zeilen `schaetzung_vs_ist`) |

**Warum aussagekräftig:** Wir planen jeden Modultag mit den Schätzungen: Sie bestimmen, wie viele Tickets jemand zieht, und kein Ticket darf über 90 Minuten liegen. Liegt der Median deutlich über oder unter null, planen wir systematisch falsch. Die Ausreisser zeigen, bei welcher Art von Ticket wir uns am meisten verschätzen. Der Median statt des Mittelwerts, weil einzelne Ausreisser das Bild sonst verzerren.

Tickets, die geschlossen sind, aber keine geloggte Zeit haben, werden nicht gerechnet, sondern separat gezählt. Eine Abweichung von −100 % wäre dort kein Schätzfehler, sondern fehlendes Zeitlogging.

## Zeitanteile

| | |
|---|---|
| **Definition** | Anteil jeder Art (`Arbeit`, `Warten`, `Meeting`, `Incident`, `Lernen`) an der gesamten geloggten Zeit |
| **Quelle** | `zeitlogging.csv` |
| **Berechnung** | Minuten der Art / alle Minuten × 100, einmal über den ganzen Zeitraum und einmal pro Modultag |
| **Ergebnis** | `zeitanteile.csv` (gesamt und pro Tag), `zeit.csv` (Zeilen `zeitanteil`) |

**Warum aussagekräftig:** Die Anteile machen sichtbar, was weder Board noch Pipeline zeigen: wie viel Zeit in die eigentliche Umsetzung fliesst und wie viel in Warten, Meetings und Störungen. Pro Modultag sieht man, ob eine Massnahme aus der Retro gewirkt hat.

### Meeting-Anteil gegen unsere Grenze

Wir haben uns höchstens 30 von 180 Minuten Meetings pro Modultag vorgenommen, also rund **17 %** ([Meetings und Arbeitsprozesse, Kap. 1](../Meetings_Arbeitsprozesse.md#1-kurzüberblick)). Die Zeile `meeting_anteil` in `zeit.csv` vergleicht den gemessenen Anteil damit und sagt «innerhalb der Grenze» oder «über der Grenze». Liegt er darüber, kürzen wir Agenda oder Meetings.

### Warten nach Grund

Jeder Eintrag mit Art `Warten` trägt seinen Grund in der Beschreibung, z. B. «ms2#5 wartet auf Review von Nico». Der Export übernimmt den Text nach «auf» als Grund. Die Zeilen `warten_nach_grund` in `zeit.csv` summieren die Wartezeit pro Grund, der grösste zuerst.

**Warum aussagekräftig:** Warten ist verlorene Zeit, die sich oft vermeiden lässt. Der Grund zeigt, wo: auf Reviews, auf die Pipeline oder auf eine Antwort der Lehrperson.

## Stand 14.12.2026

Umgesetzt und mit echten Daten ausprobiert sind die Quelle `board_tickets` (91 Tickets, 84 mit Schätzung, eingecheckt) und alle drei Auswertungen. **Zahlen stehen hier noch keine**, weil `zeitlogging.csv` erst den Export einer von vier Personen enthält und deshalb nicht eingecheckt ist ([team#57](https://github.com/m324-ap23a-team3/team/issues/57)). Mit einem Viertel der Zeit wären alle Werte falsch. Sobald die vier Exporte zusammengefasst sind, rechnet `sammeln.py` die drei Dateien, und dieser Abschnitt wird nachgeführt.

Was sich schon jetzt zeigt:

- Mit dem einen vorhandenen Export haben 9 von 60 geschlossenen Tickets mit Schätzung geloggte Zeit. Wie viele es mit allen vier sind, ist offen.
- In diesem Export kommt die Art `Warten` nicht vor.

## Grenzen

- **Die Genauigkeit hängt am Zeitlogging.** Ein Eintrag ohne `repo#nummer` in der Beschreibung zählt zu keinem Ticket. Ein Eintrag mit mehreren Tickets zählt ganz zum ersten.
- **`Warten` und `Incident` gibt es nur, wenn sie so geloggt sind.** Sonst zählt die Zeit als `Arbeit`, und beide Anteile sind zu tief.
- **Die Schätzung ist der Wert im Board zum Zeitpunkt des Laufs.** Wurde sie nachträglich geändert, sieht man das nicht.
- **Reviews zählen zum reviewten Ticket**, wenn sie so geloggt sind. Das Ist enthält dann auch die Zeit der Person, die reviewt hat.
- **Wenige Werte pro Epic.** Unter fünf Tickets weist das Skript «zu wenig Daten» aus.
