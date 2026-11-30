# Modultag M324 – 30.11.2026

Daily der vierten Woche. Prozess: [Meetings und Arbeitsprozesse](../Meetings_Arbeitsprozesse.md)

> Protokoll aus einer Audioaufnahme ohne Sprecherzuordnung erstellt. Wo nicht klar ist, wer etwas gesagt oder übernommen hat, steht «offen».

## Rollen

| Moderation | Protokoll | Timekeeper | Board | Abwesend |
|---|---|---|---|---|
| offen | offen | offen | offen | Keine Angabe |

## Planning (5 min)

**Massnahme aus letzter Retro:** Wurde nicht besprochen.

**Stand:**

- P2 ist seit letzter Woche umgesetzt. Die PRs müssen noch reviewt und gemergt werden.
- MS1 ist fast fertig, das letzte MS2-Ticket ist im Review.
- Danach folgen das erste Deployment und erste Tests der laufenden Applikation.
- P3 ist noch weitgehend offen und liegt als ein einzelnes Epic vor. Die Arbeit muss in Tickets aufgeteilt werden.

**Tagesziel:** P2 reviewen und mergen, P3 aufteilen und das erste Deployment vorbereiten.

| Person | Ticket(s) |
|---|---|
| Nico | offen |
| Ardit | offen |
| Gabriel | offen |
| Eduard | offen |

**Aufgaben aus dem Daily** (Zuteilung aus der Aufnahme nicht eindeutig):

| Aufgabe | Wer |
|---|---|
| Deployment auf AWS mit Kubernetes (eine Node reicht) | offen |
| Deployment auf dem Proxmox-Server (Geschäftsserver eines Teammitglieds) mit Docker Compose | Besitzer des Servers |
| Lokales Deployment aufsetzen und manuell testen (Integrationstests) | offen |
| Pipeline-Ticket «Jobs dokumentieren» (MS1), Pipeline zusätzlich in getrennte Jobs aufteilen (Build, Test) | offen |
| Die letzten zwei Test-Tickets | offen |
| P4 (Continuous Monitoring) | offen, nach den Pipeline-Tickets |

**Tickets in «Bereit» nach dem Planning:** Keine Angabe (Ziel: mind. 8)

**Fragen an die Lehrperson:**

- Keine

## Check-in

| Person | Auf Kurs? | Blocker / Warten auf |
|---|---|---|
| Nico | Keine Angabe | Keine Angabe |
| Ardit | Keine Angabe | Keine Angabe |
| Gabriel | Keine Angabe | Keine Angabe |
| Eduard | Keine Angabe | Warten auf Review des letzten MS2-Tickets (Zuordnung nicht gesichert) |

## Entscheide

| Entscheid | Wer war dabei | Ticket |
|---|---|---|
| P3 wird auf mehreren Infrastrukturen umgesetzt: AWS, Proxmox-Server und lokal. Damit hat das ganze Team Arbeit. Das ersetzt den Entscheid vom 23.11.2026, AWS nicht zu verwenden. | Team | P3 (Epic) |
| AWS wird mit Kubernetes betrieben, eine Node genügt. | Team | P3 |
| Proxmox und lokal werden mit Docker Compose betrieben. | Team | P3 |
| Der AWS-Zugang kommt von einem Teammitglied. Das Budget wird möglichst tief gehalten. | Team | P3 |
| Die Pipeline-Tickets haben Vorrang vor den Zusätzen. | Team | Pipeline |
| Smoke-Tests für Infra werden später angegangen. | Team | infra |
| Die Tickets bleiben wie bisher im Board. | Team | – |

## Parkplatz

- Die drei Zusätze sind noch nicht angeschaut. Zuerst die Pipeline, danach die Zusätze.
- P4 (Continuous Monitoring) kann jemand übernehmen, sobald Kapazität frei ist.
- Smoke-Tests für Infra.
- AWS-Kosten im Auge behalten.

## Retro

Keine separate Retro. Der Rückblick auf die letzte Woche wurde im Planning besprochen (P2 umgesetzt, MS1 fast fertig, MS2 im Review).

| Person | Gut | Besser |
|---|---|---|
| Nico | Keine Angabe | Keine Angabe |
| Ardit | Keine Angabe | Keine Angabe |
| Gabriel | Keine Angabe | Keine Angabe |
| Eduard | Keine Angabe | Keine Angabe |

**Massnahme für den nächsten Modultag:** P3 in einzelne Tickets aufteilen und den Personen zuweisen. → Ticket offen

**Abschluss-Check:** Board aktuell [ ] · Zeit geloggt (alle) [ ]
