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
import shutil
import subprocess
import sys
from pathlib import Path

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


QUELLEN = {
    "workflow_laeufe": (workflow_laeufe, SPALTEN_WORKFLOW_LAEUFE),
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


# --- Aufruf -------------------------------------------------------------------------------------

def datum(wert):
    try:
        return dt.date.fromisoformat(wert)
    except ValueError:
        raise argparse.ArgumentTypeError(f"kein Datum im Format JJJJ-MM-TT: {wert}")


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
    except Fehler as fehler:
        print(f"Fehler: {fehler}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
