# Continuous Integration und Artefakte

Themenblock CI gemäss D1 für P3 ([E4](https://github.com/m324-ap23a-team3/team/issues/9)): wie ms1 und ms2 gebaut, getestet und als versioniertes Image publiziert werden. Versionsregeln: [Branching_Versionierung.md](./Branching_Versionierung.md) (D2).

**Inhalt**

1. [Pipeline auf einen Blick](#1-pipeline-auf-einen-blick)
2. [Auslöser und Branch-Regeln](#2-auslöser-und-branch-regeln)
3. [Teststufen](#3-teststufen)
4. [Varianten und finale Wahl](#4-varianten-und-finale-wahl)
5. [Laufzeit und Caching](#5-laufzeit-und-caching)
6. [Artefakt](#6-artefakt)
7. [Bedienung](#7-bedienung)
8. [Änderungsverlauf](#8-änderungsverlauf)

---

## 1. Pipeline auf einen Blick

ms1 und ms2 haben je nur eine kurze `.github/workflows/ci.yml`. Sie ruft das gemeinsame Template [`service.yml`](https://github.com/m324-ap23a-team3/infra/blob/main/.github/workflows/service.yml) im Repo `infra` auf (`workflow_call`). Was im Template steht, gilt für beide Services.

```mermaid
flowchart LR
    T[Pull Request<br/>oder Push auf main] --> L
    subgraph J1[Job test: Pflicht-Check ci / test]
        direction LR
        L[Lint] --> B[Build] --> U[Unit Tests<br/>+ Coverage] --> I[Integration<br/>echte DB] --> S[System / API<br/>Newman] --> R[Testreport]
    end
    R -->|nur main, nur grün| P
    subgraph J2[Job release]
        direction TB
        P[Version aus PR-Label] --> D[Image bauen<br/>und pushen] --> G[GitHub Release] --> X[PR in infra]
    end
```

| Job | Läuft bei | Inhalt |
|---|---|---|
| `test` | jedem Pull Request, jedem Push auf `main`, von Hand | Lint, Build, alle Teststufen (Abschnitt 3), Testreport und Coverage in der Zusammenfassung des Laufs |
| `release` | Push auf `main`, nur wenn `test` grün ist und sich `src/` oder `Dockerfile` geändert hat | Version bestimmen, Image nach `ghcr.io` pushen, GitHub Release, Pull Request mit dem neuen Tag in `infra` (Abschnitt 6) |

## 2. Auslöser und Branch-Regeln

Wir arbeiten Trunk-based ([P1, 2.3](https://gitlab.com/ch-tbz-it/Stud/m324/-/blob/nuy/Projekt/P1_Einrichten.md#23-arbeitsweise-trunk-based-development), [D2](./Branching_Versionierung.md#1-branching-strategie)): kurze Branches von `main`, Merge nur über Pull Request.

| Ereignis | Was läuft | Warum |
|---|---|---|
| Pull Request (jeder Branch, auch Forks) | Job `test` | Jede Änderung wird vor dem Merge gebaut und geprüft. |
| Push auf `main` (= Merge eines PR) | Job `test`, danach `release` | Nur reviewter, getesteter Code wird zur Version. |
| Push auf einen Feature-Branch ohne PR | nichts | spart Läufe, der PR löst die Pipeline aus |
| `workflow_dispatch` (Actions → CI → Run workflow) | wie Push auf diesen Branch | für die Lehrperson und zum Nachmessen |

Branch-Schutz von `main` in ms1 und ms2:

- Pull Request mit 1 Approval, gilt auch für Admins (`enforce_admins`).
- Pflicht-Check **`ci / test`**. Weil alle Teststufen Schritte dieses einen Jobs sind, ist ein Merge nur möglich, wenn Lint, Build und alle Tests grün sind.
- Kein Direkt-Push auf `main`.

## 3. Teststufen

| Stufe | Werkzeug | Was wird geprüft | Wo |
|---|---|---|---|
| **Lint** | `dotnet format --verify-no-changes` | Code-Style aus `.editorconfig` (gleiche Datei in ms1 und ms2): Usings, Namespaces, Klammern, Modifizierer | erster Schritt, vor dem Build |
| **Unit** | xUnit, `tests/<Service>.Api.Tests` | Services einzeln und die API im Speicher (`WebApplicationFactory`) mit Fakes statt DB und statt MS1. ms1: 51 Tests, ms2: 44 Tests | `dotnet test` auf die Solution |
| **Integration** | xUnit, `tests/<Service>.Api.IntegrationTests` | ms1: US1 und US2 gegen eine echte MariaDB. ms2: US3 mit dem echten MS1 im Container und der echten DB von MS2 | `./integrationstest.sh` |
| **System / API von aussen** | Postman-Collection mit Newman, `tests/postman/` | Services als Container mit DB, Aufrufe über HTTP. ms1: Health, US1 Happy und Sad Path, US2. ms2: Systemtest MS2 → MS1 mit gültigem und unbekanntem Mitarbeiter, unbekanntem Status, leerem Objekt | `./integrationstest.sh` |

Details:

- Die Integrationsprojekte stehen bewusst nicht in der Solution: `dotnet test` lokal braucht weder Docker noch DB.
- `./integrationstest.sh` startet die Umgebung mit `docker-compose.integration.yml` (Daten nur im Speicher, jeder Lauf startet leer), führt Integrationstests und Newman aus und räumt danach auf. ms2 baut dafür MS1 aus dem ms1-Repo.
- **Testreport:** Die Pipeline schreibt TRX (.NET) und JUnit (Newman). Der Testreport mit jedem einzelnen Test und die Coverage-Tabelle stehen in der **Zusammenfassung des Laufs** (Actions → Lauf → Summary).
- **Coverage** wird bei den Unit Tests mit `coverlet` erhoben und mit ReportGenerator zusammengefasst.
- Jeder Test ist im Code mit `/// <summary>` beschrieben (Happy oder Sad Path, Abnahmekriterium).

Nachweise, dass ein Fehler die Pipeline rot macht (Demo-PRs, danach geschlossen):

| Fehler | Lauf | Ergebnis |
|---|---|---|
| unnötiges `using` in `Program.cs` (ms1#23) | [47778396743](https://github.com/m324-ap23a-team3/ms1/actions/runs/47778396743) | Schritt **Lint** rot: `IDE0005 Using directive is unnecessary` |
| Unit Test erwartet `202` statt `200` (ms1#24) | [47778411016](https://github.com/m324-ap23a-team3/ms1/actions/runs/47778411016) | Schritt **Unit Tests** rot: `Health_liefert_200`, 1 von 51 fehlgeschlagen, im Testreport sichtbar |

## 4. Varianten und finale Wahl

Ausgangslage und Messungen der Varianten 1 und 2: [ms1/docs/CI.md](https://github.com/m324-ap23a-team3/ms1/blob/main/docs/CI.md).

| | Variante 1: ein Job | Variante 2: getrennte Jobs | **Variante 3: Template (final)** |
|---|---|---|---|
| Aufbau | Job `test` (Build + Test), Job `image` | Jobs `build` → `test` → `publish`, Übergabe als Artefakt | Template in `infra`, Job `test` mit getrennten Schritten je Stufe, Job `release` |
| Datei | je Repo eine eigene `ci.yml` | je Repo `ci.yml` und `Dockerfile.ci` | eine `service.yml` für beide Repos, je Repo 20 Zeilen Aufruf |
| Teststufen | nur Unit | nur Unit | Lint, Unit mit Coverage, Integration, System/Newman, Report |
| Caching | keines | keines | NuGet-Cache |
| Version | Commit-SHA und `latest` | Commit-SHA und `latest` | SemVer aus PR-Label, `X.Y.Z` und `sha-<kurz>`, kein `latest` |
| Rückmeldung im PR | 36 s bis Testresultat (Median) | 62 s (Median) | Unit-Resultat nach rund 30–40 s, alle Stufen nach 74–100 s (mit Cache) |
| Image enthält getestete Binaries | nein (Dockerfile kompiliert neu) | ja | nein (Dockerfile kompiliert neu) |

Begründung der finalen Wahl (Variante 3):

- **Eine Stelle für beide Services.** Teststufen, Caching und Release sind einmal im Template umgesetzt. Ohne Template müssten ms1 und ms2 jede Änderung doppelt pflegen (in Variante 1 und 2 waren die Dateien Kopien).
- **Ein Pflicht-Check deckt alles ab.** Mit getrennten Jobs würde ein übersprungener Job als «erfolgreich» zählen, und jeder Job bräuchte einen eigenen Pflicht-Check. Als Schritte eines Jobs ist trotzdem im Log sichtbar, welche Stufe fehlgeschlagen ist (siehe Nachweise oben).
- **Kein Artefakt-Transfer, ein Restore.** Variante 2 war wegen zweier Runner, Upload/Download und doppeltem Restore 26 s langsamer bis zum Testresultat und hatte den Stolperstein «grüner Test-Job ohne Tests».
- **In Kauf genommen:** Das Image wird im Job `release` aus dem `Dockerfile` neu gebaut, enthält also nicht byte-genau die getesteten Binaries (Vorteil von Variante 2). Gleicher Commit, gleiche Pakete und reproduzierbarer Build halten das Risiko klein. Wer es schliessen will, übergibt die Publish-Ausgabe als Artefakt an `release` wie in Variante 2.
- **Nachteil Template:** Eine Änderung in `infra` wirkt sofort auf beide Services. Deshalb ist auch `infra/main` geschützt (PR mit Approval), und Änderungen am Template werden zuerst in einem PR von ms1/ms2 gegen den infra-Branch getestet.

## 5. Laufzeit und Caching

Zeiten aus der GitHub-API für Pull-Request-Läufe von [ms1#22](https://github.com/m324-ap23a-team3/ms1/pull/22) und [ms2#18](https://github.com/m324-ap23a-team3/ms2/pull/18) am 07.12.2026, Variante 3, in Sekunden. Der Restore der NuGet-Pakete passiert im Schritt Lint.

| Lauf | Cache | Lint (inkl. Restore) | Build | Unit | Integration + Newman | Job `test` gesamt |
|---|---|---|---|---|---|---|
| ms1 [47777714047](https://github.com/m324-ap23a-team3/ms1/actions/runs/47777714047) Versuch 1 | leer | 37 | 6 | 12 | 50 | 115 |
| ms2 [47777724684](https://github.com/m324-ap23a-team3/ms2/actions/runs/47777724684) Versuch 1 | leer | 47 | 5 | 16 | 42 | 122 |
| ms1 [47777714047](https://github.com/m324-ap23a-team3/ms1/actions/runs/47777714047) Versuch 2 | vorhanden | 22 | 7 | 9 | 41 | 90 |
| ms2 [47777724684](https://github.com/m324-ap23a-team3/ms2/actions/runs/47777724684) Versuch 2 | vorhanden | 17 | 5 | 7 | 42 | 82 |
| ms1 [47778319273](https://github.com/m324-ap23a-team3/ms1/actions/runs/47778319273) | vorhanden | 9 | 5 | 6 | 43 | 74 |
| ms2 [47778326939](https://github.com/m324-ap23a-team3/ms2/actions/runs/47778326939) | vorhanden | 20 | 6 | 8 | 49 | 100 |

- **NuGet-Cache** (`actions/cache` auf `~/.nuget/packages`, Schlüssel = Hash aller `*.csproj`): Restore von 37–47 s auf 9–22 s, der ganze Job rund 25–35 s schneller. Ändert sich ein `*.csproj`, wird der Cache neu aufgebaut.
- Den grössten Teil der Zeit brauchen die Integrations- und Systemtests (rund 45 s): Images ziehen, MS1/MS2 bauen, MariaDB starten. Möglich wären Docker-Layer-Caching oder fertige Images aus `ghcr.io` statt des Builds aus dem Quellcode.
- Die Messung ist klein (2 Läufe ohne, 4 mit Cache) und GitHub-Runner schwanken um mehrere Sekunden. Die Grössenordnung ist belastbar, einzelne Sekunden nicht.

## 6. Artefakt

### 6.1 Typ und Repository

| Entscheid | Begründung |
|---|---|
| **Container-Image** | ms1 und ms2 sind Web-APIs, die als Container laufen (lokal mit Docker Compose, auf temp-01, später auf AWS). Das Image enthält Laufzeit und Anwendung, das Deployment braucht nur noch Docker. Ein NuGet-Paket würde nicht deployt, sondern nur weiterverwendet. |
| **GitHub Container Registry** (`ghcr.io`) | Liegt dort, wo Code und Pipeline sind: Push mit dem `GITHUB_TOKEN` ohne weiteres Konto oder Secret, Rechte kommen vom Repo, das Paket ist mit dem Repo verknüpft. Kostenlos für öffentliche Pakete. Docker Hub bräuchte ein eigenes Konto und einen Token als Secret. |

### 6.2 Name, Tags, Version

| Was | Schema | Beispiel |
|---|---|---|
| Image | `ghcr.io/m324-ap23a-team3/<service>` | `ghcr.io/m324-ap23a-team3/ms2` |
| Release-Tag (wird deployt) | `MAJOR.MINOR.PATCH` ohne `v` | `ms2:1.0.3` |
| Build-Tag | `sha-<7 Zeichen Commit>` | `ms2:sha-9d73407` |
| Git-Tag und GitHub Release | `vMAJOR.MINOR.PATCH` | `v1.0.3` |

- Die Stufe kommt aus dem Label `major` oder `minor` am gemergten PR, ohne Label PATCH ([D2, 2.4](./Branching_Versionierung.md#24-wie-eine-version-entsteht)).
- **Kein `latest`.** Deployments verwenden immer einen festen Release-Tag.
- Bis 07.12.2026 hatten die Release-Images ein `v` im Tag (`ms1:v1.0.0`, `ms2:v1.0.2`). Diese bleiben, weil eine veröffentlichte Version nie verändert wird.

### 6.3 Publish-Job

Job `release` im Template: läuft nur bei Push auf `main` und nur nach grünem Job `test` (`needs: test`). Schritte: Version bestimmen, `docker build` mit dem `Dockerfile` des Service, `docker push --all-tags`, `gh release create` mit dem Image in den Release-Notes, `repository_dispatch` an `infra`. Das Log zeigt die gepushten Tags und den Digest.

### 6.4 Rechte und Secrets

| Wer / was | Recht | Wo festgelegt |
|---|---|---|
| **Pull** der Images | jede Person, ohne Login (Pakete sind public wie die Repos) | Paket-Einstellungen, Org erlaubt public Packages |
| **Push** der Images | nur die Pipeline im Job `release` mit dem `GITHUB_TOKEN` (`packages: write`) | Paket erbt die Rechte vom Repo; das Team `devops` hat Maintain |
| `GITHUB_TOKEN` im Job `test` | `contents: read`, `checks: write` (Testreport) | `service.yml` |
| `GITHUB_TOKEN` im Job `release` | `contents: write` (Tag, Release), `packages: write`, `pull-requests: read` (Label) | `service.yml`; Standard der Org ist nur lesen |
| `INFRA_DISPATCH_TOKEN` | Fine-grained Token, nur Repo `infra`, nur *Contents: Read and write*, gültig bis 01.12.2027. Startet den Release-PR in `infra` | Org-Secret, nur für ms1 und ms2 freigegeben |
| DB-Passwörter temp-01 | nur der Deploy-Job | Environment `temp-01` in `infra` |
| Lehrperson (yvesnussletbz) | Owner der Org: sieht und startet alle Pipelines, sieht Pakete und Settings | Org-Mitglieder |

Im Repo stehen keine Secrets. Die Passwörter in `docker-compose.integration.yml` gelten nur für die Wegwerf-DBs der Tests, die nach jedem Lauf gelöscht werden.

### 6.5 Nachweis

- Lauf mit Push des Images: [ms2 46397370013](https://github.com/m324-ap23a-team3/ms2/actions/runs/46397370013) (Job `release`, Merge von ms2#17)
- Release: [ms2 v1.0.2](https://github.com/m324-ap23a-team3/ms2/releases/tag/v1.0.2), [ms1 v1.0.0](https://github.com/m324-ap23a-team3/ms1/releases/tag/v1.0.0)
- Pakete: [ms1](https://github.com/orgs/m324-ap23a-team3/packages/container/package/ms1), [ms2](https://github.com/orgs/m324-ap23a-team3/packages/container/package/ms2) (Tags und Digests)

### 6.6 Bezug zu P4

Genau dieses Image wird deployt, ohne neuen Build:

1. Der Job `release` schickt Service und Version an `infra` (`repository_dispatch`).
2. `infra/.github/workflows/release-pr.yml` öffnet einen PR, der nur den Image-Tag in `deploy/temp-01/compose.yml` ändert, z. B. [infra#17](https://github.com/m324-ap23a-team3/infra/pull/17) «ms2 v1.0.2 auf temp-01».
3. Der Merge startet `deploy-temp-01.yml` auf dem Runner der VM temp-01: `docker compose up` zieht das Image mit dem festen Tag, danach Smoke Test ([Lauf 46398084482](https://github.com/m324-ap23a-team3/infra/actions/runs/46398084482)).
4. Läuft öffentlich unter https://m324.opten.beer/ms2/health. Rollback: Release-PR reverten, der Merge deployt den vorherigen Tag.

Details: [infra/docs/temp-01.md](https://github.com/m324-ap23a-team3/infra/blob/main/docs/temp-01.md).

## 7. Bedienung

| Ich will … | So geht es |
|---|---|
| eine Pipeline starten | ms1 oder ms2 → Actions → **CI** → **Run workflow** |
| sehen, warum ein Lauf rot ist | Lauf öffnen → Job `ci / test` → der rote Schritt zeigt die Stufe, Summary zeigt den Testreport |
| lokal prüfen wie die Pipeline | `dotnet format --verify-no-changes`, `dotnet test`, `./integrationstest.sh` (Docker nötig) |
| eine neue Minor- oder Major-Version | Label `minor` oder `major` am PR setzen, mergen |
| das Template ändern | PR in `infra`, vorher in einem PR von ms1/ms2 mit `uses: …/service.yml@<branch>` testen |

## 8. Änderungsverlauf

| Datum | Änderung |
|---|---|
| 07.12.2026 | Erste Version: Template mit allen Teststufen, NuGet-Cache, Varianten-Vergleich, Artefakt (team#22–#30, team#45–#47, ms2#9). |
