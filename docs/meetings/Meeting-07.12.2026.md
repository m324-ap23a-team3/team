# Modultag M324 – 07.12.2026

Prozess: [Meetings und Arbeitsprozesse](../Meetings_Arbeitsprozesse.md)

> Protokoll aus einer Audioaufnahme erstellt. Die Sprecher sind über die Übergaben im Gespräch zugeordnet. Wo die Zuordnung nicht sicher ist, steht «nicht gesichert» oder «offen». Ticketnummern sind mit dem Board abgeglichen.

## Rollen

| Moderation | Protokoll | Timekeeper | Board | Abwesend |
|---|---|---|---|---|
| Nico | Ardit | Gabriel | Eduard | niemand |

Die Lehrperson war beim Board-Teil dabei und hat eine Rückfrage gestellt (siehe unten).

## Planning (15 min, Start: 09:15, Ende: 09:30)

**Massnahme aus letzter Retro:** «P3 in einzelne Tickets aufteilen und den Personen zuweisen» wurde nicht ausdrücklich besprochen. Laut Board ist sie umgesetzt: E4 ist in 16 Tickets aufgeteilt, alle erledigt.

**Rückblick auf die letzte Woche** (reihum):

| Person | Stand |
|---|---|
| Gabriel | Hat von der Lehrperson den AWS-Zugang erhalten, das ganze Team ist aufgeschaltet. Hat darauf Kubernetes (k3s) aufgesetzt. Wenig Neues gelernt, weil das Thema im letzten Modul schon vorkam. Seine Tickets dazu sind fertig. |
| Nico | Hat die meisten Tickets von MS1 und MS2 umgesetzt und viel an der Pipeline gearbeitet (Unit Tests, Verbesserungen). Hat noch drei Tickets in seinem Namen offen. |
| Ardit | Hat letzte Woche ein MS2-Ticket umgesetzt und viele Pull Requests reviewt. Reviewt auch heute zuerst: Ein PR von Nico ist wegen eines Problems im Template in infra blockiert, einer von Gabriel ist approved. Kein Blocker. Zieht danach das nächste Ticket. |
| Eduard | Hat die erste Deployment-Variante angeschaut, auf dem Proxmox-Server neue VMs erstellt und mit Docker Compose ein einfaches Setup gestartet. (Details aus der Aufnahme nicht gesichert.) |

**Tagesziel:** Offene Reviews abarbeiten und E5 (Continuous Deployment) vorantreiben: Rollout-Strategie und Doku-Themenblock CD.

| Person | Ticket(s) |
|---|---|
| Nico | Seine drei offenen Tickets (welche, wurde nicht genannt) |
| Ardit | Reviews, neues Ticket «Gemergte Branches automatisch löschen» ([team#50](https://github.com/m324-ap23a-team3/team/issues/50)), Klärung «Systemübersicht» ([team#20](https://github.com/m324-ap23a-team3/team/issues/20)) |
| Gabriel | Infra, Smoke Test nach Deployment ([infra#6](https://github.com/m324-ap23a-team3/infra/issues/6)) |
| Eduard | MS2-Tickets (Zuordnung nicht gesichert) |

**Board-Durchgang** (Eduard, von rechts nach links):

- **Review:** Die AWS-PRs von Gabriel sind reviewt, einer war approved und wurde nach dem Pipeline-Lauf gemergt. Weitere PRs warten auf Review, darunter die zur CI-Variante 3 (wiederverwendbarer Workflow), zum NuGet-Cache und zu den Integrationstests.
- **In Arbeit:** Eduard hat zwei Tickets.
- **Bereit:** leer.
- **Backlog:** Es bleiben noch rund 14 Tickets, danach kommen die Zusätze.

| Ticket | Besprochen |
|---|---|
| Umgebungen definieren ([team#32](https://github.com/m324-ap23a-team3/team/issues/32)) | Ist schon erledigt, beide Umgebungen sind definiert. |
| Klärung «Systemübersicht» mit der Lehrperson ([team#20](https://github.com/m324-ap23a-team3/team/issues/20)) | Ardit übernimmt. |
| Smoke Test nach Deployment ([infra#6](https://github.com/m324-ap23a-team3/infra/issues/6)) | Gabriel. |
| Health Checks und Log-Nachweis ([team#34](https://github.com/m324-ap23a-team3/team/issues/34)) | Der Log-Nachweis fehlt noch. Wer es übernimmt, blieb offen. |
| Rollout-Strategie umsetzen und testen ([infra#7](https://github.com/m324-ap23a-team3/infra/issues/7)) | Noch nicht gemacht, heute. |
| Doku-Themenblock CD inkl. offener Risiken ([team#36](https://github.com/m324-ap23a-team3/team/issues/36)) | Heute. |
| Skalierung und Ausfallsicherheit analysieren ([team#35](https://github.com/m324-ap23a-team3/team/issues/35)) | Später. |
| Z1 Kennzahlen ([team#37](https://github.com/m324-ap23a-team3/team/issues/37)) und weitere Zusätze | Zusatz, erst nach den übrigen Tickets. |

**Tickets in «Bereit» nach dem Planning:** 0 (Ziel: mind. 8)

**Rückfrage der Lehrperson:** Schätzt ihr die Tickets zusammen oder einzeln? Antwort des Teams: Zu Beginn gemeinsam, Tickets, die unterwegs dazukommen, einzeln. Hinweis der Lehrperson: Werden Tickets im Meeting neu definiert, sollen sie auch gemeinsam geschätzt werden.

**Fragen an die Lehrperson:**

- Reicht für die «Systemübersicht» (US1 AK7, US3 AK8) der Rückgabewert des POST, oder braucht MS2 einen GET-Endpunkt? ([team#20](https://github.com/m324-ap23a-team3/team/issues/20), Ardit)

## Check-in

Kein separates Check-in in der Aufnahme. Blocker aus dem Planning:

| Person | Auf Kurs? | Blocker / Warten auf |
|---|---|---|
| Nico | Ja | Ein PR in infra wartet auf die Korrektur eines Problems im Template |
| Ardit | Ja | Keiner |
| Gabriel | Ja | Keiner |
| Eduard | Ja | Keiner genannt |

Eine Person war nur noch eine Stunde anwesend (wer, ist aus der Aufnahme nicht ersichtlich).

## Entscheide

| Entscheid | Wer war dabei | Ticket |
|---|---|---|
| Das Team hat den AWS-Zugang von der Lehrperson. Möglicherweise muss der Account geteilt werden, damit weniger Kosten anfallen. Das ist für das Team in Ordnung. | Team | E5 |
| Es gibt zwei Zielsysteme: den Team-Server (Proxmox) mit Docker Compose und AWS mit Kubernetes (k3s). | Team | infra |
| Gemergte Branches sollen automatisch gelöscht werden, in allen vier Repos. Ardit erstellt das Ticket und setzt es um, Schätzung 15 Minuten. | Team | [team#50](https://github.com/m324-ap23a-team3/team/issues/50) |
| Tickets, die im Meeting neu definiert werden, schätzen wir gemeinsam (Hinweis der Lehrperson). | Team, Lehrperson | – |
| Die Zusätze (Z1–Z3) kommen erst nach den übrigen Tickets. | Team | E6 |
| «Umgebungen definieren» gilt als erledigt. | Team | [team#32](https://github.com/m324-ap23a-team3/team/issues/32) |

## Parkplatz

- Wie und wann Branches gelöscht werden: gehört nicht ins Daily und wurde auf nach dem Meeting verschoben (daraus entstand team#50).
- «Bereit» ist leer, das Minimum von 8 Tickets ist nicht erfüllt. Tickets aus dem Backlog verfeinern und nachziehen.
- team#20: Die Antwort der Lehrperson ist noch nicht im Issue festgehalten.

## Nachtrag nach dem Meeting

- [team#50](https://github.com/m324-ap23a-team3/team/issues/50) ist erstellt, umgesetzt und geschlossen: Der Workflow «Branch aufräumen» läuft in allen vier Repos.
- [team#34](https://github.com/m324-ap23a-team3/team/issues/34) ist erledigt: `/health` prüft die Datenbank, der Log-Auszug steht nach jedem Deployment in der Zusammenfassung des Laufs.
- [team#20](https://github.com/m324-ap23a-team3/team/issues/20) wurde bei der Board-Bereinigung geschlossen, ohne dass eine Antwort der Lehrperson im Issue steht.

## Retro

_Wird am Ende des Modultags ergänzt._

| Person | Gut | Besser |
|---|---|---|
| Nico |  |  |
| Ardit |  |  |
| Gabriel |  |  |
| Eduard |  |  |

**Massnahme für den nächsten Modultag:** <…> → Ticket <repo>#<nr>

**Abschluss-Check:** Board aktuell ☐ · Zeit geloggt (alle) ☐
