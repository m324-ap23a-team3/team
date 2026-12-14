#!/usr/bin/env python3
"""Sammelskript für die Z1-Kennzahlen (team#54).

  python tools/kennzahlen/sammeln.py                              # alle Quellen, ganzes Projekt
  python tools/kennzahlen/sammeln.py --von 2026-12-01 --bis 2026-12-14
  python tools/kennzahlen/sammeln.py --quelle workflow_laeufe     # nur eine Quelle

Sammelt Rohdaten aus unserem System und schreibt pro Quelle eine CSV nach docs/kennzahlen/daten/.
Der Zugriff auf GitHub läuft über die angemeldete GitHub CLI (gh auth login), das Skript selbst
kennt keine Tokens. Nur Python-Standardbibliothek, ab Python 3.9. Details: README.md daneben.
"""
import argparse
import csv
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import dora_stabilitaet
import dora_tempo
import zeit_kennzahlen

REPO = Path(__file__).resolve().parents[2]
ZIEL = REPO / "docs" / "kennzahlen" / "daten"
ORG = "m324-ap23a-team3"
PROJEKTSTART = "2026-11-09"

# Repos mit GitHub Actions, aus denen Workflow-Läufe gesammelt werden
REPOS_ACTIONS = ("ms1", "ms2", "infra")

# Die Actions-API liefert pro Abfrage mit Datumsfilter höchstens 1000 Läufe
MAX_LAEUFE_PRO_ABFRAGE = 1000


class Fehler(Exception):
    """Erwarteter Fehler mit verständlicher Meldung (kein Stacktrace)."""


# --- GitHub CLI ---------------------------------------------------------------------------------

def gh(*argumente):
    """Ruft die GitHub CLI auf und gibt stdout zurück. Authentifizierung kommt aus `gh auth`."""
    try:
        ergebnis = subprocess.run(
            ["gh", *argumente], capture_output=True, text=True, encoding="utf-8", check=False
        )
    except FileNotFoundError:
        raise Fehler("GitHub CLI nicht gefunden. Installieren: https://cli.github.com/")
    if ergebnis.returncode != 0:
        raise Fehler(f"gh {' '.join(argumente)} fehlgeschlagen:\n{ergebnis.stderr.strip()}")
    return ergebnis.stdout


def pruefe_gh_login():
    if shutil.which("gh") is None:
        raise Fehler("GitHub CLI nicht gefunden. Installieren: https://cli.github.com/")
    # Nicht `gh auth status`: Das endet mit einem Fehler, sobald irgendein gespeichertes Konto ein
    # ungültiges Token hat, auch wenn das aktive Konto funktioniert. Ein echter Aufruf prüft genau das,
    # was das Skript braucht.
    try:
        gh("api", "user", "--jq", ".login")
    except Fehler:
        raise Fehler("GitHub CLI ist nicht angemeldet. Zuerst `gh auth login` ausführen.")


def gh_api_zeilen(pfad, jq):
    """GET über alle Seiten; jq muss ein JSON-Objekt pro Zeile liefern."""
    ausgabe = gh("api", "--paginate", pfad, "--jq", jq)
    return [json.loads(zeile) for zeile in ausgabe.splitlines() if zeile.strip()]


# --- Quellen ------------------------------------------------------------------------------------
# Eine Quelle ist eine Funktion (von, bis) -> Liste von Zeilen (dict). Die Spalten stehen in
# QUELLEN. Neue Quellen (Releases, Deployments, PRs, Board, Zeitlogging) kommen mit den
# Kennzahlen-Issues team#55 bis team#58 dazu: Funktion schreiben, in QUELLEN eintragen.

SPALTEN_WORKFLOW_LAEUFE = [
    "repo", "workflow", "workflow_datei", "lauf_id", "lauf_nummer", "versuch", "ausloeser",
    "branch", "commit", "status", "ergebnis", "erstellt", "gestartet", "aktualisiert",
    "dauer_s", "url",
]


def iso_zu_datetime(wert):
    if not wert:
        return None
    return dt.datetime.fromisoformat(wert.replace("Z", "+00:00"))


def dauer_sekunden(gestartet, aktualisiert, status):
    """Laufzeit eines abgeschlossenen Laufs; bei laufenden oder unvollständigen Daten leer."""
    start, ende = iso_zu_datetime(gestartet), iso_zu_datetime(aktualisiert)
    if status != "completed" or start is None or ende is None or ende < start:
        return ""
    return int((ende - start).total_seconds())


def workflow_lauf_zeile(repo, lauf):
    """Ein Lauf aus der Actions-API -> eine CSV-Zeile."""
    return {
        "repo": repo,
        "workflow": lauf.get("name") or "",
        "workflow_datei": lauf.get("path") or "",
        "lauf_id": lauf["id"],
        "lauf_nummer": lauf.get("run_number") or "",
        "versuch": lauf.get("run_attempt") or 1,
        "ausloeser": lauf.get("event") or "",
        "branch": lauf.get("head_branch") or "",
        "commit": lauf.get("head_sha") or "",
        "status": lauf.get("status") or "",
        "ergebnis": lauf.get("conclusion") or "",
        "erstellt": lauf.get("created_at") or "",
        "gestartet": lauf.get("run_started_at") or "",
        "aktualisiert": lauf.get("updated_at") or "",
        "dauer_s": dauer_sekunden(lauf.get("run_started_at"), lauf.get("updated_at"), lauf.get("status")),
        "url": lauf.get("html_url") or "",
    }


def workflow_laeufe(von, bis):
    """Alle GitHub-Actions-Läufe in ms1, ms2 und infra, erstellt zwischen von und bis (UTC, inklusiv)."""
    zeilen = []
    for repo in REPOS_ACTIONS:
        pfad = f"repos/{ORG}/{repo}/actions/runs?per_page=100&created={von}..{bis}"
        laeufe = gh_api_zeilen(pfad, ".workflow_runs[]")
        if len(laeufe) >= MAX_LAEUFE_PRO_ABFRAGE:
            print(f"  Warnung: {repo} hat {len(laeufe)} Läufe, die API liefert höchstens "
                  f"{MAX_LAEUFE_PRO_ABFRAGE}. Zeitraum kleiner wählen.", file=sys.stderr)
        zeilen.extend(workflow_lauf_zeile(repo, lauf) for lauf in laeufe)
        print(f"  {repo}: {len(laeufe)} Läufe")
    return sorted(zeilen, key=lambda z: (z["erstellt"], z["repo"], z["lauf_id"]))


SPALTEN_RELEASE_PRS = ["nummer", "app", "version", "erstellt", "gemergt", "merge_commit", "titel", "url"]

# Titel der Release-PRs aus infra: «ms2 1.2.0 auf temp-01 und aws-01», früher «ms2 v1.0.2 auf temp-01»
RELEASE_PR_TITEL = re.compile(r"^(ms[12])\s+v?(\d+\.\d+\.\d+)\b")


def release_pr_zeile(pr):
    """Gemergter PR aus infra -> Zeile, wenn er eine Version setzt (Release oder Rollback), sonst None."""
    treffer = RELEASE_PR_TITEL.match(pr.get("title") or "")
    if not treffer or not pr.get("merged_at"):
        return None
    return {
        "nummer": pr["number"],
        "app": treffer.group(1),
        "version": treffer.group(2),
        "erstellt": pr.get("created_at") or "",
        "gemergt": pr["merged_at"],
        "merge_commit": pr.get("merge_commit_sha") or "",
        "titel": pr["title"],
        "url": pr.get("html_url") or "",
    }


def im_zeitraum(zeitpunkt, von, bis):
    """ISO-Zeitstempel (UTC) liegt zwischen von und bis (Daten, inklusiv)."""
    return bool(zeitpunkt) and von <= zeitpunkt[:10] <= bis


def release_prs(von, bis):
    """Gemergte PRs in infra, die den Image-Tag von ms1 oder ms2 setzen. Ein Merge deployt."""
    prs = gh_api_zeilen(f"repos/{ORG}/infra/pulls?state=closed&per_page=100", ".[]")
    zeilen = [z for z in map(release_pr_zeile, prs) if z and im_zeitraum(z["gemergt"], von, bis)]
    print(f"  infra: {len(zeilen)} Release-PRs")
    return sorted(zeilen, key=lambda z: z["gemergt"])


SPALTEN_INCIDENTS = ["repo", "nummer", "titel", "status", "erstellt", "geschlossen", "url"]

# Repos, in denen Issues mit Label «incident» gesucht werden
REPOS_ISSUES = ("team", "ms1", "ms2", "infra")


def incident_zeile(repo, issue):
    return {
        "repo": repo,
        "nummer": issue["number"],
        "titel": issue.get("title") or "",
        "status": issue.get("state") or "",
        "erstellt": issue.get("created_at") or "",
        "geschlossen": issue.get("closed_at") or "",
        "url": issue.get("html_url") or "",
    }


def incidents(von, bis):
    """Issues mit Label «incident» in allen Repos, erstellt zwischen von und bis."""
    zeilen = []
    for repo in REPOS_ISSUES:
        issues = gh_api_zeilen(f"repos/{ORG}/{repo}/issues?labels=incident&state=all&per_page=100",
                               ".[] | select(.pull_request == null)")
        treffer = [incident_zeile(repo, i) for i in issues if im_zeitraum(i.get("created_at"), von, bis)]
        zeilen.extend(treffer)
        print(f"  {repo}: {len(treffer)} Incidents")
    return sorted(zeilen, key=lambda z: (z["erstellt"], z["repo"], z["nummer"]))


SPALTEN_RELEASES = ["repo", "tag", "version", "veroeffentlicht", "url"]

# Repos, deren Releases als Image nach temp-01 und aws-01 gehen
REPOS_APPS = ("ms1", "ms2")

VERSION_TAG = re.compile(r"^v(\d+\.\d+\.\d+)$")


def release_zeilen(repo):
    """Veröffentlichte Releases eines Repos mit Tag vX.Y.Z, nach Version aufsteigend."""
    alle = gh_api_zeilen(f"repos/{ORG}/{repo}/releases?per_page=100",
                         ".[] | select(.draft == false and .published_at != null)")
    zeilen = []
    for r in alle:
        treffer = VERSION_TAG.match(r.get("tag_name") or "")
        if treffer:
            zeilen.append({"repo": repo, "tag": r["tag_name"], "version": treffer.group(1),
                           "veroeffentlicht": r["published_at"], "url": r.get("html_url") or ""})
    return sorted(zeilen, key=lambda z: tuple(int(t) for t in z["version"].split(".")))


def releases(von, bis):
    """Releases von ms1 und ms2, unabhängig vom Zeitraum: PRs im Zeitraum können in älteren stecken."""
    zeilen = []
    for repo in REPOS_APPS:
        eigene = release_zeilen(repo)
        zeilen.extend(eigene)
        print(f"  {repo}: {len(eigene)} Releases")
    return zeilen


SPALTEN_RELEASE_COMMITS = ["repo", "tag", "commit"]


def release_commits(von, bis):
    """Welche Commits ein Release neu ausliefert: die Commits seit dem Release davor."""
    zeilen = []
    for repo in REPOS_APPS:
        vorher = None
        for release in release_zeilen(repo):
            tag = release["tag"]
            if vorher:
                pfad = f"repos/{ORG}/{repo}/compare/{vorher}...{tag}?per_page=100"
                shas = gh_api_zeilen(pfad, ".commits[] | {sha}")
            else:
                shas = gh_api_zeilen(f"repos/{ORG}/{repo}/commits?sha={tag}&per_page=100", ".[] | {sha}")
            zeilen.extend({"repo": repo, "tag": tag, "commit": s["sha"]} for s in shas)
            vorher = tag
        print(f"  {repo}: {sum(z['repo'] == repo for z in zeilen)} Commits")
    return zeilen


SPALTEN_APP_PRS = ["repo", "nummer", "titel", "erster_commit", "erstellt", "gemergt", "merge_commit", "url"]


def erster_commit(repo, nummer):
    """Frühestes Autordatum der Commits eines PRs, ohne Merge-Commits (z. B. «Merge branch 'main'»)."""
    commits = gh_api_zeilen(f"repos/{ORG}/{repo}/pulls/{nummer}/commits?per_page=100",
                            ".[] | select((.parents | length) == 1) | {datum: .commit.author.date}")
    daten = sorted(c["datum"] for c in commits if c.get("datum"))
    return daten[0] if daten else ""


def app_pr_zeile(repo, pr, erster):
    return {
        "repo": repo,
        "nummer": pr["number"],
        "titel": pr.get("title") or "",
        "erster_commit": erster,
        "erstellt": pr.get("created_at") or "",
        "gemergt": pr["merged_at"],
        "merge_commit": pr.get("merge_commit_sha") or "",
        "url": pr.get("html_url") or "",
    }


def app_prs(von, bis):
    """In main gemergte PRs von ms1 und ms2, gemergt zwischen von und bis, mit erstem Commit."""
    zeilen = []
    for repo in REPOS_APPS:
        prs = gh_api_zeilen(f"repos/{ORG}/{repo}/pulls?state=closed&base=main&per_page=100", ".[]")
        gemergt = [p for p in prs if im_zeitraum(p.get("merged_at"), von, bis)]
        zeilen.extend(app_pr_zeile(repo, p, erster_commit(repo, p["number"])) for p in gemergt)
        print(f"  {repo}: {len(gemergt)} PRs")
    return sorted(zeilen, key=lambda z: (z["gemergt"], z["repo"], z["nummer"]))


SPALTEN_BOARD_TICKETS = [
    "ticket", "repo", "nummer", "titel", "zustand", "geschlossen", "board_status", "schaetzung_min",
    "phase", "labels", "parent", "parent_titel",
]

# Nummer des GitHub Projects mit unserem Board und den Feldern «Schätzung (min)» und «Phase»
BOARD_PROJEKT = 3

BOARD_ABFRAGE = """
query($endCursor: String) {
  organization(login: "%s") {
    projectV2(number: %d) {
      items(first: 100, after: $endCursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          schaetzung: fieldValueByName(name: "Schätzung (min)") { ... on ProjectV2ItemFieldNumberValue { number } }
          phase: fieldValueByName(name: "Phase") { ... on ProjectV2ItemFieldSingleSelectValue { name } }
          content {
            ... on Issue {
              number title state closedAt
              repository { name }
              labels(first: 20) { nodes { name } }
              parent { number title repository { name } }
            }
          }
        }
      }
    }
  }
}
""" % (ORG, BOARD_PROJEKT)


def board_ticket_zeile(karte):
    """Eine Karte des Boards -> eine CSV-Zeile. Karten ohne Issue (Entwürfe, PRs) ergeben None."""
    issue = karte.get("content") or {}
    if not issue.get("number"):
        return None
    repo = issue["repository"]["name"]
    parent = issue.get("parent") or {}
    schaetzung = (karte.get("schaetzung") or {}).get("number")
    return {
        "ticket": f"{repo}#{issue['number']}",
        "repo": repo,
        "nummer": issue["number"],
        "titel": issue.get("title") or "",
        "zustand": issue.get("state") or "",
        "geschlossen": issue.get("closedAt") or "",
        "board_status": (karte.get("status") or {}).get("name") or "",
        "schaetzung_min": "" if schaetzung is None else int(schaetzung),
        "phase": (karte.get("phase") or {}).get("name") or "",
        "labels": ";".join(sorted(l["name"] for l in (issue.get("labels") or {}).get("nodes", []))),
        "parent": f"{parent['repository']['name']}#{parent['number']}" if parent else "",
        "parent_titel": parent.get("title") or "",
    }


def board_tickets(von, bis):
    """Alle Issues auf dem Board mit Schätzung, Phase und Epic. Momentaufnahme: von und bis wirken nicht."""
    ausgabe = gh("api", "graphql", "--paginate", "-f", f"query={BOARD_ABFRAGE}",
                 "--jq", ".data.organization.projectV2.items.nodes[]")
    karten = [json.loads(zeile) for zeile in ausgabe.splitlines() if zeile.strip()]
    zeilen = [z for z in map(board_ticket_zeile, karten) if z]
    print(f"  {len(zeilen)} Tickets, davon {sum(1 for z in zeilen if z['schaetzung_min'] != '')} mit Schätzung")
    return sorted(zeilen, key=lambda z: (z["repo"], z["nummer"]))


QUELLEN = {
    "workflow_laeufe": (workflow_laeufe, SPALTEN_WORKFLOW_LAEUFE),
    "release_prs": (release_prs, SPALTEN_RELEASE_PRS),
    "incidents": (incidents, SPALTEN_INCIDENTS),
    "releases": (releases, SPALTEN_RELEASES),
    "release_commits": (release_commits, SPALTEN_RELEASE_COMMITS),
    "app_prs": (app_prs, SPALTEN_APP_PRS),
    "board_tickets": (board_tickets, SPALTEN_BOARD_TICKETS),
}

# --- Kennzahlen ---------------------------------------------------------------------------------
# Eine Kennzahl rechnet aus den CSV-Dateien der Quellen und schreibt selbst eine CSV.
# Funktion (daten, stand, von) -> Liste von Zeilen; daten ist ein dict Quelle -> Zeilen aus der
# CSV, stand der Zeitpunkt für offene Fälle, von das Startdatum des Zeitraums.

KENNZAHLEN = {
    "deployment_frequenz": (dora_tempo.deployment_frequenz, dora_tempo.SPALTEN_DEPLOYMENT_FREQUENZ,
                            ("workflow_laeufe", "release_prs")),
    "lead_time": (dora_tempo.lead_time, dora_tempo.SPALTEN_LEAD_TIME,
                  ("workflow_laeufe", "release_prs", "releases", "release_commits", "app_prs")),
    "tempo": (dora_tempo.tempo, dora_tempo.SPALTEN_TEMPO,
              ("workflow_laeufe", "release_prs", "releases", "release_commits", "app_prs")),
    "change_failure": (dora_stabilitaet.change_failure, dora_stabilitaet.SPALTEN_CHANGE_FAILURE,
                       ("workflow_laeufe", "release_prs")),
    "stabilitaet": (dora_stabilitaet.stabilitaet, dora_stabilitaet.SPALTEN_STABILITAET,
                    ("workflow_laeufe", "release_prs", "incidents")),
    # zeitlogging.csv schreibt nicht dieses Skript, sondern tools/kennzahlen/zeitlogging (team#57)
    "schaetzung_ist": (zeit_kennzahlen.schaetzung_ist, zeit_kennzahlen.SPALTEN_SCHAETZUNG_IST,
                       ("board_tickets", "zeitlogging")),
    "zeitanteile": (zeit_kennzahlen.zeitanteile, zeit_kennzahlen.SPALTEN_ZEITANTEILE, ("zeitlogging",)),
    "zeit": (zeit_kennzahlen.zeit, zeit_kennzahlen.SPALTEN_ZEIT, ("board_tickets", "zeitlogging")),
}


# --- Ausgabe ------------------------------------------------------------------------------------

def schreibe_csv(pfad, spalten, zeilen):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with pfad.open("w", encoding="utf-8", newline="") as datei:
        schreiber = csv.DictWriter(
            datei, fieldnames=spalten, extrasaction="raise", lineterminator="\n"
        )
        schreiber.writeheader()
        schreiber.writerows(zeilen)


def lese_csv(pfad):
    with pfad.open(encoding="utf-8", newline="") as datei:
        return list(csv.DictReader(datei))


def rechne_kennzahlen(ziel, stand, von):
    """Rechnet alle Kennzahlen aus den CSV-Dateien in ziel. Fehlt eine Eingabe, wird sie übersprungen."""
    for name, (rechne, spalten, eingaben) in KENNZAHLEN.items():
        fehlend = [e for e in eingaben if not (ziel / f"{e}.csv").exists()]
        if fehlend:
            print(f"{name}: übersprungen, es fehlt {', '.join(f'{e}.csv' for e in fehlend)}")
            continue
        daten = {e: lese_csv(ziel / f"{e}.csv") for e in eingaben}
        zeilen = rechne(daten, stand, von)
        pfad = ziel / f"{name}.csv"
        schreibe_csv(pfad, spalten, zeilen)
        print(f"{name}: {len(zeilen)} Zeilen -> {pfad}")


# --- Aufruf -------------------------------------------------------------------------------------

def datum(wert):
    try:
        return dt.date.fromisoformat(wert)
    except ValueError:
        raise argparse.ArgumentTypeError(f"kein Datum im Format JJJJ-MM-TT: {wert}")


def stand_zeitpunkt(bis):
    """Bis wann offene Fälle gemessen werden: jetzt, oder Ende des Tages «bis», falls früher."""
    jetzt = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    tagesende = dt.datetime.combine(bis, dt.time(23, 59, 59), tzinfo=dt.timezone.utc)
    return min(jetzt, tagesende)


def argumente(argv=None):
    parser = argparse.ArgumentParser(description="Rohdaten für die Z1-Kennzahlen sammeln (team#54).")
    parser.add_argument("--von", type=datum, default=datum(PROJEKTSTART),
                        help=f"Startdatum, inklusiv (Standard: Projektstart {PROJEKTSTART})")
    parser.add_argument("--bis", type=datum, default=dt.date.today(),
                        help="Enddatum, inklusiv (Standard: heute)")
    parser.add_argument("--quelle", action="append", choices=sorted(QUELLEN), dest="quellen",
                        help="nur diese Quelle sammeln, mehrfach möglich (Standard: alle)")
    parser.add_argument("--ziel", type=Path, default=ZIEL,
                        help="Ordner für die CSV-Dateien (Standard: docs/kennzahlen/daten)")
    args = parser.parse_args(argv)
    if args.von > args.bis:
        parser.error("--von liegt nach --bis")
    args.quellen = args.quellen or list(QUELLEN)
    return args


def main(argv=None):
    # Umlaute auch in Git Bash und umgeleiteter Ausgabe unter Windows korrekt ausgeben
    for strom in (sys.stdout, sys.stderr):
        if hasattr(strom, "reconfigure"):
            strom.reconfigure(encoding="utf-8", errors="replace")
    args = argumente(argv)
    try:
        pruefe_gh_login()
        print(f"Zeitraum {args.von} bis {args.bis}, Ziel {args.ziel}")
        for name in args.quellen:
            sammle, spalten = QUELLEN[name]
            print(f"{name}:")
            zeilen = sammle(args.von.isoformat(), args.bis.isoformat())
            pfad = args.ziel / f"{name}.csv"
            schreibe_csv(pfad, spalten, zeilen)
            print(f"  {len(zeilen)} Zeilen -> {pfad}")
        rechne_kennzahlen(args.ziel, stand_zeitpunkt(args.bis), args.von)
    except Fehler as fehler:
        print(f"Fehler: {fehler}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
