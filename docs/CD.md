# Continuous Delivery und Deployment

Themenblock CD gemäss D1 für P4 ([E5](https://github.com/m324-ap23a-team3/team/issues/10)): wie ein Release von ms1 und ms2 auf die Zielsysteme kommt, wie wir es prüfen und zurücknehmen, wo die Lösung an Grenzen stösst und welche Risiken offen bleiben. Wie das Artefakt entsteht, steht in [CI.md](./CI.md).

**Inhalt**

1. [Ablauf auf einen Blick](#1-ablauf-auf-einen-blick)
2. [Umgebungen](#2-umgebungen)
3. [Deployment-Varianten](#3-deployment-varianten)
4. [Nachweis des deployten Artefakts](#4-nachweis-des-deployten-artefakts)
5. [Prüfung nach dem Deployment](#5-prüfung-nach-dem-deployment)
6. [Rollout und Rollback](#6-rollout-und-rollback)
7. [Skalierung und Ausfallsicherheit](#7-skalierung-und-ausfallsicherheit)
8. [Offene Risiken](#8-offene-risiken)
9. [Änderungsverlauf](#9-änderungsverlauf)

---

## 1. Ablauf auf einen Blick

```mermaid
flowchart LR
    M[Merge auf main<br/>in ms1 oder ms2] --> R[Release vX.Y.Z<br/>Image in ghcr.io]
    R -->|automatisch| P[Pull Request in infra<br/>setzt den Image-Tag]
    P -->|Review und Merge| D1[Deploy temp-01<br/>Docker Compose]
    P -->|Review und Merge| D2[Deploy aws-01<br/>Kubernetes]
    D1 --> S[Smoke Test US1–US3<br/>Log-Auszug]
    D2 --> S
    S -->|Fehler| B[automatisch zurück<br/>auf den Stand vorher]
```

| Schritt | Automatisch? | Wo |
|---|---|---|
| Release und Image bei jedem Merge mit Code-Änderung | ja | Template `service.yml` ([CI.md](./CI.md)) |
| Pull Request mit dem neuen Tag in `infra` | ja | `release-pr.yml` |
| Freigabe des Deployments | **nein**, Review und Merge durch ein Teammitglied | Branch-Schutz von `infra/main` |
| Deployment, Smoke Test, Log-Auszug, Rollback bei Fehler | ja | `deploy-temp-01.yml`, `deploy-aws-01.yml` |

Das ist **Continuous Delivery**: Jede Version ist automatisch gebaut, getestet und zum Deployment bereit, ausgeliefert wird sie aber erst nach einer Freigabe. Volles Continuous Deployment wäre ein automatischer Merge des Release-PR. Darauf verzichten wir bewusst, damit vor jeder Auslieferung ein Mensch auf den Tag schaut.

Deployt wird nur aus `main`. Welche Version läuft, steht im Repo: der Image-Tag in `infra/deploy/…`. Git ist damit die einzige Quelle für den Soll-Zustand.

## 2. Umgebungen

| | Entwicklung (lokal) | temp-01 | aws-01 |
|---|---|---|---|
| Zweck | Entwickeln und Testen auf dem eigenen Rechner | Zielsystem, öffentlich erreichbar | zweites Zielsystem für den Vergleich mit Kubernetes |
| Wo | Laptop | VM auf dem Proxmox-Server eines Teammitglieds, 1 GB RAM, 2 vCPU | EC2 `t3.medium` im AWS Learner Lab, 4 GB RAM, 2 vCPU |
| Technik | `dotnet run` oder `docker-compose.lokal.yml` | Docker Compose | Kubernetes (k3s, ein Node) |
| Was läuft | der aktuelle Stand des Branches | die Release-Images mit festem Tag | dieselben Release-Images |
| Erreichbar | `localhost` | https://m324.opten.beer (Tunnel), `/ms1/…` und `/ms2/…` | öffentliche IP der Instanz, nur solange das Lab läuft |
| Konfiguration | `appsettings.Development.json` | Umgebungsvariablen in `compose.yml` | Umgebungsvariablen in den Manifesten |
| Secrets | lokale Standard-Passwörter, nur für die Entwicklung | GitHub Environment `temp-01` | Repo-Secrets in `infra` |
| Deployment | von Hand | Self-hosted Runner auf der VM | GitHub-Runner, per SSH |
| Doku | README von ms1 und ms2 | [infra/docs/temp-01.md](https://github.com/m324-ap23a-team3/infra/blob/main/docs/temp-01.md) | [infra/docs/aws-01.md](https://github.com/m324-ap23a-team3/infra/blob/main/docs/aws-01.md) |

Beide Zielsysteme bekommen bei einem Release dieselbe Version aus demselben Pull Request. Eine eigene Staging-Stufe vor der Produktion gibt es nicht (siehe Risiken).

## 3. Deployment-Varianten

| | Variante 1: Docker Compose auf einer VM (temp-01) | Variante 2: Kubernetes mit k3s (aws-01) |
|---|---|---|
| Beschreibung des Soll-Zustands | eine Datei `compose.yml` | Manifeste pro Dienst, mit Kustomize zusammengefasst |
| Wie die neue Version startet | `docker compose up` ersetzt den Container | Rolling Update: neuer Pod muss bereit sein, bevor der alte stoppt |
| Unterbruch beim Deployment | ja, kurz, während der Container ersetzt wird (nicht gemessen) | nein, solange die neue Version startet |
| Neustart bei Absturz | `restart: unless-stopped` | Kubernetes startet den Pod neu, Liveness-Probe auf `/health/live` |
| Fehlerhafte Version | läuft zuerst, der Smoke Test setzt danach zurück | bekommt gar keinen Verkehr, wenn die Readiness-Probe (`/health`) fehlschlägt |
| Mehrere Instanzen | möglich, aber von Hand und durch 1 GB RAM begrenzt | `replicas` erhöhen, der Service verteilt die Anfragen |
| Aufwand und Verständlichkeit | klein, eine Datei, für alle im Team lesbar | grösser: Deployment, Service, Ingress, StatefulSet, Probes |
| Kosten und Verfügbarkeit | eigener Server, läuft dauernd | Lab-Budget, Instanz stoppt mit dem Lab, IP wechselt |

**Bewertung:** Für zwei kleine Services ohne Lastspitzen reicht Variante 1, und sie ist am einfachsten zu erklären und zu betreiben. Variante 2 löst die Punkte, die Variante 1 nicht kann: Deployment ohne Unterbruch, eine fehlerhafte Version kommt nie an Benutzer, und Skalieren ist eine Zeile. temp-01 ist das dauernd erreichbare System, aws-01 die technisch stärkere Lösung, die aber am Learner Lab hängt. **Als Produktion gilt temp-01**, aws-01 wird getrennt ausgewiesen. So rechnen auch die DORA-Kennzahlen ([kennzahlen/DORA_Stabilitaet.md](./kennzahlen/DORA_Stabilitaet.md#was-als-produktion-zählt)).

## 4. Nachweis des deployten Artefakts

Die laufende Version ist auf drei Wegen nachvollziehbar:

| Was | Wo |
|---|---|
| Soll-Zustand | Image-Tags in [`deploy/temp-01/compose.yml`](https://github.com/m324-ap23a-team3/infra/blob/main/deploy/temp-01/compose.yml) und `deploy/aws-01/ms1.yaml`, `ms2.yaml` |
| Wann und durch wen eine Version ausgeliefert wurde | gemergte Release-PRs in [infra](https://github.com/m324-ap23a-team3/infra/pulls?q=is%3Apr+is%3Amerged+%22auf+temp-01%22), jeder verlinkt das GitHub Release |
| Was beim Deployment passiert ist | Läufe von [Deploy temp-01](https://github.com/m324-ap23a-team3/infra/actions/workflows/deploy-temp-01.yml) und [Deploy aws-01](https://github.com/m324-ap23a-team3/infra/actions/workflows/deploy-aws-01.yml): Version vorher, Smoke Test, Log-Auszug |

Stand 14.12.2026 auf temp-01:

| Service | Image | Release | Deployt mit |
|---|---|---|---|
| ms1 | `ghcr.io/m324-ap23a-team3/ms1:1.1.0` | [v1.1.0](https://github.com/m324-ap23a-team3/ms1/releases/tag/v1.1.0) | [infra#26](https://github.com/m324-ap23a-team3/infra/pull/26) |
| ms2 | `ghcr.io/m324-ap23a-team3/ms2:1.3.0` | [v1.3.0](https://github.com/m324-ap23a-team3/ms2/releases/tag/v1.3.0) | [infra#39](https://github.com/m324-ap23a-team3/infra/pull/39), [Lauf 49241728641](https://github.com/m324-ap23a-team3/infra/actions/runs/49241728641) |

Es wird genau das Image aus der Pipeline deployt, ohne neuen Build, und immer mit festem Tag, nie `latest`. Öffentlich prüfbar: https://m324.opten.beer/ms1/health und https://m324.opten.beer/ms2/health.

## 5. Prüfung nach dem Deployment

| Prüfung | Was sie zeigt | Wo |
|---|---|---|
| **Smoke Test** | US1, US2 und US3 funktionieren Ende zu Ende, inklusive Aufruf MS2 → MS1 (8 Prüfungen, aus den Abnahmekriterien abgeleitet) | `deploy/smoke-test.sh`, Schritt «Smoke Test» ([infra#6](https://github.com/m324-ap23a-team3/infra/issues/6)) |
| **Health-Check** | `/health` antwortet nur mit `200`, wenn der Service seine Datenbank erreicht. `/health/live` prüft nur den Prozess | ms1 und ms2 ([team#34](https://github.com/m324-ap23a-team3/team/issues/34)) |
| **Log-Auszug** | die letzten 40 Logzeilen von MS1 und MS2 nach dem Start | Zusammenfassung jedes Deploy-Laufs |

Schlägt der Smoke Test fehl, setzt der Workflow die Umgebung auf den Stand vor dem Deployment zurück, und der Lauf bleibt rot.

## 6. Rollout und Rollback

**Rollout:** Auf aws-01 ein Rolling Update mit `maxUnavailable: 0` und `maxSurge: 1`. Auf temp-01 ersetzt Compose den Container, mit kurzem Unterbruch. Die praktische Prüfung und der Vergleich weiterer Strategien gehören zu [infra#7](https://github.com/m324-ap23a-team3/infra/issues/7) und sind noch offen.

**Rollback:** Zurück geht es, indem eine frühere, schon gebaute Version erneut deployt wird. Dafür startet man den Workflow «Release-PR» von Hand mit der gewünschten Version und mergt den entstandenen Pull Request. Praktisch geprüft am 14.12.2026 auf temp-01 mit ms2 `1.3.0` → `1.2.0` → `1.3.0`: rund eine Minute vom Start bis zur laufenden alten Version. Ablauf, Notfallweg und Grenzen: [infra/docs/rollback.md](https://github.com/m324-ap23a-team3/infra/blob/main/docs/rollback.md) ([infra#8](https://github.com/m324-ap23a-team3/infra/issues/8)).

## 7. Skalierung und Ausfallsicherheit

Analyse zu [team#35](https://github.com/m324-ap23a-team3/team/issues/35). Sie beschreibt den heutigen Stand und was für mehr nötig wäre. Mehrere Instanzen haben wir nicht in Betrieb genommen und nicht unter Last getestet.

### Stand heute

Jeder Dienst läuft genau einmal: eine Instanz MS1, eine MS2, je eine MariaDB, auf einer VM (temp-01) bzw. einem Node (aws-01).

| Fällt aus | Folge auf temp-01 | Folge auf aws-01 |
|---|---|---|
| Prozess von MS1 oder MS2 | Docker startet den Container neu, Unterbruch von Sekunden | Kubernetes startet den Pod neu, Unterbruch von Sekunden |
| MS1 | MS2 antwortet beim Ticket-Erfassen mit `503`, weil der Mitarbeiter nicht geprüft werden kann | gleich |
| eine Datenbank | der betroffene Service antwortet mit `503`, `/health` wird rot | gleich, der Pod wird zusätzlich aus dem Verkehr genommen |
| VM bzw. Node | alles steht, bis die VM wieder läuft | alles steht, bis die Instanz wieder läuft |
| Tunnel oder Proxmox-Host | von aussen nicht erreichbar | nicht betroffen |
| Learner Lab gestoppt | nicht betroffen | alles steht, die IP ist danach eine andere |

### Mehrere Instanzen und Load Balancer

MS1 und MS2 halten keinen Zustand im Speicher, alles liegt in der Datenbank. Sie lassen sich deshalb ohne Code-Änderung mehrfach starten.

| | temp-01 (Compose) | aws-01 (Kubernetes) |
|---|---|---|
| Mehrere Instanzen starten | `docker compose up --scale ms2=2` | `replicas: 2` im Manifest |
| Wer verteilt die Anfragen | nginx löst den Dienstnamen über den Docker-DNS auf und bekommt beide Container (einfaches Round Robin, ohne Health-Check) | der Kubernetes-Service verteilt auf alle bereiten Pods, Traefik davor |
| Was die Grenze setzt | 1 GB RAM für vier Container und den Runner (wie viel davon frei ist, haben wir nicht gemessen) | 4 GB RAM und ein Node |
| Migrationen beim Start | EF Core setzt eine Sperre in der Datenbank (`GET_LOCK`, im Log-Auszug sichtbar), zwei Instanzen migrieren nicht gleichzeitig | gleich |
| Deployment ohne Unterbruch | erst mit zwei Instanzen und gestaffeltem Neustart, nicht eingerichtet | heute schon, durch das Rolling Update |

Mehr Instanzen von MS1 und MS2 helfen gegen Last und gegen den Absturz eines einzelnen Prozesses. Gegen den Ausfall der VM oder des Nodes helfen sie nicht, weil alle Instanzen auf derselben Maschine laufen.

### Grenzen der Lösung

- **Ein Server pro Umgebung.** Echte Ausfallsicherheit braucht mindestens zwei Maschinen und einen Load Balancer davor, auf AWS z. B. mehrere Nodes in zwei Availability Zones mit einem Elastic Load Balancer.
- **Die Datenbank ist der Engpass.** Jede MariaDB läuft einmal, mit lokalem Speicher auf derselben Maschine. Sie lässt sich nur vertikal vergrössern. Für Ausfallsicherheit bräuchte es Replikation (z. B. Galera) oder einen verwalteten Dienst wie Amazon RDS mit Multi-AZ.
- **Kein Backup eingerichtet.** Geht das Volume verloren, sind die Daten weg.
- **MS2 hängt synchron an MS1.** Ohne MS1 kann kein Ticket erfasst werden. Mehrere Instanzen von MS1 verringern das, ganz weg geht es nur mit einem Zwischenspeicher oder einer nachträglichen Prüfung.
- **MS2 lädt für jede Prüfung die ganze Mitarbeiterliste.** Das skaliert mit der Zahl der Mitarbeiter schlecht. Ein Endpunkt `GET /api/mitarbeiter/{id}` in MS1 würde es lösen.
- **Keine automatische Skalierung** und keine Lastmessung. Wie viele Anfragen eine Instanz verträgt, wissen wir nicht.
- **Der Runner von temp-01 läuft auf der VM, die er deployt.** Ist die VM überlastet oder weg, gibt es auch kein Deployment.

## 8. Offene Risiken

| Risiko | Folge | Wie es sich reduzieren liesse |
|---|---|---|
| Keine Staging-Umgebung: Ein Release geht nach dem Merge direkt auf beide Zielsysteme | Ein Fehler, den Tests und Smoke Test nicht finden, ist sofort live | aws-01 als Staging verwenden und temp-01 erst nach dessen grünem Lauf deployen |
| Datenbank ohne Backup und ohne Replikation | Datenverlust bei defektem Volume oder gelöschter VM | regelmässiger Dump auf einen anderen Speicher, Wiederherstellung einmal üben |
| Migrationen laufen nur vorwärts | Ein Rollback über eine Schema-Änderung hinweg kann scheitern | Migrationen nur additiv schreiben, Entfernen erst einen Release später; Rollback mit Migration einmal testen |
| Der Smoke Test schreibt bei jedem Deployment einen Mitarbeiter und ein Ticket | Testdaten sammeln sich in der Datenbank an | Testdaten kennzeichnen und aufräumen, oder ein Endpunkt zum Löschen |
| aws-01 hängt am Learner Lab | Deployment schlägt fehl, wenn das Lab gestoppt ist; nach jedem Neustart müssen IP und Host-Key neu gesetzt werden | Elastic IP, oder die Instanz nur für Vorführungen starten und den Lauf dann von Hand auslösen |
| SSH (Port 22) von aws-01 ist für alle Adressen offen | Angriffsfläche, auch wenn nur Schlüssel erlaubt sind | Self-hosted Runner auf der Instanz oder Zugriff über AWS Systems Manager |
| Secrets von aws-01 liegen als Repo-Secrets, nicht in einem Environment | Jeder Workflow im Repo `infra` könnte sie lesen | Environment `aws-01` durch einen Admin anlegen lassen und die Secrets verschieben |
| Ein Server pro Umgebung | Ausfall der Maschine heisst Ausfall von allem | zweite Maschine und Load Balancer (Abschnitt 7) |
| Deployment auf temp-01 mit kurzem Unterbruch | Anfragen während des Neustarts schlagen fehl | zwei Instanzen mit gestaffeltem Neustart, oder Kubernetes wie auf aws-01 |
| Kein Monitoring und keine Alarme | Ein Ausfall fällt erst auf, wenn jemand die Seite aufruft | Z3: Prometheus, Loki und Grafana ([infra#9](https://github.com/m324-ap23a-team3/infra/issues/9)) |
| Die APIs haben keine Anmeldung | Jede Person mit der URL kann Mitarbeiter und Tickets erfassen | Authentifizierung vor den APIs, im Auftrag nicht verlangt |

## 9. Änderungsverlauf

| Datum | Änderung |
|---|---|
| 14.12.2026 | Erste Version: Ablauf, Umgebungen, Varianten, Nachweis des Artefakts, Prüfung nach dem Deployment, Rollback, Skalierung und Ausfallsicherheit, offene Risiken (team#35, team#36). |
| 14.12.2026 | Produktion festgelegt: temp-01, wie in den DORA-Kennzahlen (team#55, team#56). |
