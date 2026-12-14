# Modultag M324 – 14.12.2026

Prozess: [Meetings und Arbeitsprozesse](../Meetings_Arbeitsprozesse.md)

> Protokoll aus einer Audioaufnahme erstellt. Die Sprecher sind über die Übergaben im Gespräch und den Rotationsplan zugeordnet. Wo die Zuordnung nicht sicher ist, steht «nicht gesichert» oder «offen». Ticketnummern sind mit dem Board abgeglichen. Repos ausserhalb von `team` (infra, ms1, ms2) konnten nicht abgeglichen werden.

## Rollen

| Moderation | Protokoll | Timekeeper | Board | Abwesend |
|---|---|---|---|---|
| Eduard | Nico | Ardit | Gabriel | niemand |

Rollen gemäss Rotationsplan (Modultag 2, 6, 10, …), in der Aufnahme nicht ausdrücklich genannt. Das Meeting wurde auf Schweizerdeutsch geführt. Die Lehrperson war gegen Ende dabei und hat Feedback gegeben (siehe unten).

## Planning (15 min, Start: __:__, Ende: __:__)

**Massnahme aus letzter Retro:** Die Retro vom 07.12. wurde nicht protokolliert, es gibt keine Massnahme.

**Rückblick auf die letzte Woche** (reihum):

| Person | Stand |
|---|---|
| Eduard | Hat hauptsächlich an den MS1- und MS2-Tickets gearbeitet und vieles abgeschlossen. Der ganze Prozess für MS1 und MS2 ist aus seiner Sicht fertig aufgestellt. |
| Ardit | Hat seine zwei Tickets abgeschlossen. Braucht dafür noch ein Review: ein PR in infra (in der Aufnahme «Infra 40», Nummer nicht gesichert) und einer in team. Für das Team braucht es noch die Doku und den Nachweis, dass das Rollback funktioniert. Das Review kann jemand aus dem Team übernehmen, kein Stress. Hat zudem einen PR von Gabriel angeschaut. |
| Gabriel | Hat den Smoke Test nach dem Deployment umgesetzt, er ist im Review. Hat PRs von Patrick und Nico reviewt (Name «Patrick» so in der Aufnahme). |
| Nico | War am letzten Modultag nur rund eine Stunde da. Hat wie besprochen die Issues für die Zusätze erstellt (Z1 und Z2 mit Sub-Issues). |

**Tagesziel:** Die letzten E5-Tickets im Review abschliessen und mit Z1 (Kennzahlen und Geschäftsreport) beginnen.

| Person | Ticket(s) |
|---|---|
| Nico | Review eines E5-Tickets, danach Z1 (welches, offen) |
| Ardit | Z1, beginnt sofort, während die anderen die letzten Reviews machen |
| Gabriel | Reviews der E5-Tickets, danach Z1 (welches, offen) |
| Eduard | Review Rollback, danach Z1 (welches, offen) |

**Board-Durchgang:**

- **Review:** Vier Tickets, alle Ardit zugewiesen, obwohl nur zwei von ihm sind. Beim Verschieben nach «Review» wird offenbar automatisch oder durch jemanden ein falscher Assignee gesetzt. Die Ursache ist unklar. Die Tickets wurden neu verteilt:

| Ticket | Besprochen |
|---|---|
| Doku-Themenblock CD inkl. offener Risiken ([team#36](https://github.com/m324-ap23a-team3/team/issues/36)) | Wird Eduard zugewiesen. |
| Rollout-Strategie / Rollback-Nachweis ([infra#7](https://github.com/m324-ap23a-team3/infra/issues/7), nicht abgeglichen) | Eduard übernimmt das Review (Zuordnung nicht ganz gesichert). |
| Health Checks und Log-Nachweis ([team#34](https://github.com/m324-ap23a-team3/team/issues/34)) | Review durch eine andere Person (Gabriel oder Nico, nicht gesichert). |
| Skalierung und Ausfallsicherheit analysieren ([team#35](https://github.com/m324-ap23a-team3/team/issues/35)) | Review durch eine andere Person (nicht gesichert). |

- **Backlog:** Ein Ticket ist niemandem zugewiesen. Ein Ticket aus E5 (Rollout-Strategie) war schon verschoben, ist aber wieder zurückgesprungen.
- **P3 / E5:** Damit sind wir durch, sobald die Reviews erledigt sind.
- **Z1:** Alle Z1-Tickets inklusive Sub-Issues sind nach «Bereit» verschoben. Jede Person nimmt sich selbst eins.

**Besprochen zu Z1** (Nico hat die Tickets erstellt):

| Ticket | Besprochen |
|---|---|
| Z1 Kennzahlen auswählen und erheben ([team#37](https://github.com/m324-ap23a-team3/team/issues/37)) | Kennzahlen wie in der ersten Prüfung. Nico hat DORA und Zeitlogging definiert. Wer das Ticket umsetzt, darf andere Kennzahlen wählen. Sub-Issues: [team#54](https://github.com/m324-ap23a-team3/team/issues/54) Sammelskript, [team#55](https://github.com/m324-ap23a-team3/team/issues/55) und [team#56](https://github.com/m324-ap23a-team3/team/issues/56) DORA, [team#57](https://github.com/m324-ap23a-team3/team/issues/57) und [team#58](https://github.com/m324-ap23a-team3/team/issues/58) Zeitlogging. |
| Z1 Geschäftsreport ([team#38](https://github.com/m324-ap23a-team3/team/issues/38)) | Ein Bericht als Markdown, HTML oder PDF mit Diagrammen und KPIs. Sub-Issues: [team#59](https://github.com/m324-ap23a-team3/team/issues/59) Report-Generator, [team#60](https://github.com/m324-ap23a-team3/team/issues/60) Kennzahlen erklären und Massnahmen ableiten. |
| Z2 Ticketsystem ([team#39](https://github.com/m324-ap23a-team3/team/issues/39), [team#40](https://github.com/m324-ap23a-team3/team/issues/40)) | Erst nach Z1. |

**Schätzung:** Die Z1-Tickets hat Nico beim Erstellen allein grob geschätzt. Alle Tickets sind geschätzt.

**Tickets in «Bereit» nach dem Planning:** 7 Z1-Sub-Issues ([team#54](https://github.com/m324-ap23a-team3/team/issues/54)–[team#60](https://github.com/m324-ap23a-team3/team/issues/60)) (Ziel: mind. 8). In der Aufnahme war von 18 Z1-Tickets die Rede, auf dem Board sind es 7 Sub-Issues unter den zwei Z1-Tickets.

**Fragen an die Lehrperson:** keine gestellt. Die Lehrperson hat von sich aus Feedback gegeben:

- **Gemeinsam schätzen:** Sie hat gesehen, dass alle Tickets geschätzt sind, aber jeweils von einer Person. Sie wünscht, dass neue Tickets im Meeting gemeinsam geschätzt werden, damit alle den Inhalt kennen.
- **Vorbereitung:** Um gemeinsam schätzen zu können, muss man den Auftrag vorher gelesen haben. Das ist ihr grösster Kritikpunkt an unseren Meetings.

## Check-in (5 min, Start: __:__)

Kein separates Check-in in der Aufnahme. Blocker aus dem Planning:

| Person | Auf Kurs? | Blocker / Warten auf |
|---|---|---|
| Nico | Ja | Keiner |
| Ardit | Ja | Wartet auf Review seiner zwei PRs (infra und team) |
| Gabriel | Ja | Smoke Test wartet auf Review |
| Eduard | Ja | Keiner |

## Entscheide

| Entscheid | Wer war dabei | Ticket |
|---|---|---|
| Zuerst Z1 fertig machen, erst danach Z2. | Team | [team#11](https://github.com/m324-ap23a-team3/team/issues/11) |
| Alle Z1-Tickets kommen nach «Bereit». Jede Person zieht sich selbst ein Ticket. | Team | [team#37](https://github.com/m324-ap23a-team3/team/issues/37), [team#38](https://github.com/m324-ap23a-team3/team/issues/38) |
| Kennzahlen für Z1: DORA und Zeitlogging. Wer umsetzt, darf andere Kennzahlen vorschlagen. | Team | [team#37](https://github.com/m324-ap23a-team3/team/issues/37) |
| Der Geschäftsreport ist ein Dokument (MD, HTML oder PDF) mit Diagrammen und KPIs. | Team | [team#38](https://github.com/m324-ap23a-team3/team/issues/38) |
| Die Review-Tickets werden neu verteilt, niemand reviewt sein eigenes Ticket. | Team | team#34, team#35, team#36, infra#7 |
| Für das Board nutzen wir die Ansicht «Übersicht» statt «Kanban», sobald Sub-Issues im Spiel sind. | Team | – |
| Neue Tickets schätzen wir im Meeting gemeinsam, dazu lesen alle den Auftrag vorher (Feedback der Lehrperson). | Team, Lehrperson | – |

## Parkplatz

- Tickets springen beim Verschieben auf dem Board ab und zu zurück oder erhalten einen falschen Assignee. Ursache klären (Automatisierung im Project oder manuelles Verschieben).
- Die Z1-Schätzungen von Nico gemeinsam validieren.
- Ein Ticket im Backlog hat keinen Assignee.

## Nachtrag nach dem Meeting

Stand Board am 14.12.2026 gegen Mittag:

- [team#36](https://github.com/m324-ap23a-team3/team/issues/36) und [team#35](https://github.com/m324-ap23a-team3/team/issues/35) sind mit PR [team#69](https://github.com/m324-ap23a-team3/team/pull/69) gemergt.
- Eduard hat [team#54](https://github.com/m324-ap23a-team3/team/issues/54) (Sammelskript), [team#55](https://github.com/m324-ap23a-team3/team/issues/55) und [team#56](https://github.com/m324-ap23a-team3/team/issues/56) (DORA) umgesetzt, alle geschlossen.
- Ardit hat [team#57](https://github.com/m324-ap23a-team3/team/issues/57) (Zeitlogging aus tymeprint) mit PR [team#70](https://github.com/m324-ap23a-team3/team/pull/70) umgesetzt, das Issue ist noch offen. [team#58](https://github.com/m324-ap23a-team3/team/issues/58) ist mit PR [team#75](https://github.com/m324-ap23a-team3/team/pull/75) im Review.
- [team#59](https://github.com/m324-ap23a-team3/team/issues/59) und [team#60](https://github.com/m324-ap23a-team3/team/issues/60) (Geschäftsreport) sind Eduard zugewiesen und noch offen.

## Retro (10 min, Start: __:__)

_Wird am Ende des Modultags ergänzt._

**Zeitlogging:** Warten gesamt <min>, grösste Abweichung Schätzung/Ist: <Ticket>

| Person | Gut | Besser |
|---|---|---|
| Nico |  |  |
| Ardit |  |  |
| Gabriel |  |  |
| Eduard |  |  |

**Massnahme für den nächsten Modultag:** <…> → Ticket <repo>#<nr>

**Abschluss-Check:** Board aktuell ☐ · Zeit geloggt (alle) ☐
