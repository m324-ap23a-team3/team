#!/usr/bin/env python3
"""Zeitlogging aus tymeprint für die Kennzahlen (Z1, team#57).

  python tymeprint_export.py export --wer Ardit      # eigene Einträge -> tools/kennzahlen/lokal/
  python tymeprint_export.py aggregieren             # alle lokalen Dateien -> docs/kennzahlen/daten/

tymeprint liefert über die API nur die Einträge der angemeldeten Person. Jedes Teammitglied führt
deshalb «export» mit dem eigenen Login aus. Die Anmeldung übernimmt das Hilfsskript des Skills
tymeprint-worklogs (Sitzung in ~/.tymeprint, nie im Repo). Details und Regeln: README.md daneben.
Nur Python-Standardbibliothek, ab Python 3.9.
"""
import argparse
import csv
import datetime as dt
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SKILL = REPO / ".claude" / "skills" / "tymeprint-worklogs" / "tymeprint.py"
LOKAL = REPO / "tools" / "kennzahlen" / "lokal"
AGGREGIERT = REPO / "docs" / "kennzahlen" / "daten" / "zeitlogging.csv"
PROJEKTSTART = "2026-11-09"

SPALTEN = ["datum", "wer", "ticket", "art", "minuten", "beschreibung", "projekt", "task"]
SPALTEN_AGGREGIERT = ["datum", "ticket", "art", "projekt", "minuten", "eintraege", "grund"]

# Ticket in der Beschreibung, z. B. «ms2#5 Validierung» -> ms2#5. Ohne Repo-Angabe ist ein #5 nicht eindeutig.
TICKET = re.compile(r"\b(team|ms1|ms2|infra)#(\d+)\b", re.IGNORECASE)

# tymeprint-Projekt -> Dauerauftrag aus dem Zeitlogging-Auftrag (Meetings, Einrichten, Theorie)
DAUERAUFTRAEGE = {
    "meetings": "Meetings",
    "einrichtung": "Einrichten",
    "theorie": "Theorie",
    "plenumsunterricht": "Theorie",
}
OHNE_TICKET = "ohne Ticket"

ARTEN = ("Arbeit", "Warten", "Meeting", "Incident", "Lernen")


def ticket_aus(projekt, beschreibung):
    """Erstes Ticket aus der Beschreibung, sonst der Dauerauftrag des Projekts, sonst «ohne Ticket»."""
    treffer = TICKET.search(beschreibung or "")
    if treffer:
        return f"{treffer.group(1).lower()}#{treffer.group(2)}"
    return DAUERAUFTRAEGE.get((projekt or "").strip().lower(), OHNE_TICKET)


def art_aus(projekt, beschreibung):
    """Art gemäss Zeitlogging-Auftrag. tymeprint kennt keine Art, sie wird aus Projekt und Beschreibung abgeleitet."""
    text = (beschreibung or "").lower()
    name = (projekt or "").strip().lower()
    if name == "meetings":
        return "Meeting"
    if re.search(r"\bincident\b", text):
        return "Incident"
    if re.search(r"\b(warten|wartet|gewartet|wartezeit)\b", text):
        return "Warten"
    if name in ("theorie", "plenumsunterricht"):
        return "Lernen"
    return "Arbeit"


def lokales_datum(iso_utc, zu_lokal):
    return zu_lokal(iso_utc).date().isoformat()


def normalisiere(eintrag, wer, zu_lokal):
    """Ein Worklog aus der API -> eine Zeile im Format des Zeitlogging-Auftrags."""
    projekt = eintrag.get("projectName") or ""
    beschreibung = (eintrag.get("description") or "").strip()
    return {
        "datum": lokales_datum(eintrag["start"], zu_lokal),
        "wer": wer,
        "ticket": ticket_aus(projekt, beschreibung),
        "art": art_aus(projekt, beschreibung),
        "minuten": int(eintrag.get("durationMinutes") or 0),
        "beschreibung": beschreibung,
        "projekt": projekt,
        "task": eintrag.get("taskName") or "",
    }


def grund_aus(art, beschreibung):
    """Grund der Wartezeit für die Auswertung «Warten nach Grund» (team#58): der Text nach «auf»,
    ohne Ticket. Für alle anderen Arten leer, damit keine Beschreibungen ins öffentliche Repo kommen."""
    if art != "Warten":
        return ""
    text = TICKET.sub("", beschreibung or "")
    treffer = re.search(r"\b(?:warten|wartet|gewartet|wartezeit)\b(?:\s+auf)?\s*(.*)", text, re.IGNORECASE)
    grund = (treffer.group(1) if treffer else text).strip(" .,:;-")
    return grund[:60] if grund else "ohne Angabe"


def aggregiere(zeilen):
    """Summe pro Tag, Ticket, Art und Projekt über alle Personen. Ohne Namen und ohne Beschreibung,
    nur bei Wartezeit mit dem Grund."""
    summen = {}
    for z in zeilen:
        schluessel = (z["datum"], z["ticket"], z["art"], z["projekt"], grund_aus(z["art"], z.get("beschreibung")))
        minuten, anzahl = summen.get(schluessel, (0, 0))
        summen[schluessel] = (minuten + int(z["minuten"]), anzahl + 1)
    return [
        {"datum": d, "ticket": t, "art": a, "projekt": p, "minuten": m, "eintraege": n, "grund": g}
        for (d, t, a, p, g), (m, n) in sorted(summen.items())
    ]


def schreibe(pfad, spalten, zeilen):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with open(pfad, "w", encoding="utf-8", newline="") as datei:
        schreiber = csv.DictWriter(datei, fieldnames=spalten, lineterminator="\n")
        schreiber.writeheader()
        schreiber.writerows(zeilen)


def lade_skill():
    """Lädt das Hilfsskript des Skills. Es kennt Login, Token-Erneuerung und die Zeitzone."""
    if not SKILL.exists():
        sys.exit(f"Hilfsskript fehlt: {SKILL}")
    spec = importlib.util.spec_from_file_location("tymeprint", SKILL)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def cmd_export(args):
    tp = lade_skill()
    # «to» ist in der API exklusiv
    bis = (dt.date.fromisoformat(args.bis) + dt.timedelta(days=1)).isoformat()
    eintraege = tp.call("GET", f"/api/Worklog?from={args.von}&to={bis}") or []
    zeilen = sorted(
        (normalisiere(e, args.wer, tp.to_local) for e in eintraege),
        key=lambda z: (z["datum"], z["ticket"]),
    )
    ziel = LOKAL / f"zeitlogging-{args.wer.lower()}.csv"
    schreibe(ziel, SPALTEN, zeilen)
    ohne = [z for z in zeilen if z["ticket"] == OHNE_TICKET]
    print(f"{len(zeilen)} Einträge, {sum(z['minuten'] for z in zeilen)} Minuten -> {ziel}")
    if ohne:
        print(f"{len(ohne)} Einträge ohne Ticket (in tymeprint die Beschreibung mit z. B. «ms2#5» ergänzen):")
        for z in ohne:
            print(f"  {z['datum']}  {z['minuten']:>3} min  {z['projekt']}: {z['beschreibung']}")


def cmd_aggregieren(args):
    dateien = sorted(LOKAL.glob("zeitlogging-*.csv"))
    if not dateien:
        sys.exit(f"Keine Dateien in {LOKAL}. Zuerst «export» ausführen.")
    zeilen = []
    for datei in dateien:
        with open(datei, encoding="utf-8", newline="") as f:
            zeilen.extend(csv.DictReader(f))
    personen = sorted({z["wer"] for z in zeilen})
    schreibe(AGGREGIERT, SPALTEN_AGGREGIERT, aggregiere(zeilen))
    print(f"{len(zeilen)} Einträge von {len(personen)} Person(en) ({', '.join(personen)}) -> {AGGREGIERT}")
    if len(personen) < args.erwartet:
        print(f"Achtung: erwartet sind {args.erwartet} Personen. Die Summen sind noch nicht die des ganzen Teams.")


def main():
    try:  # Umlaute auch in der Windows-Konsole und bei Umleitung in eine Datei
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    parser = argparse.ArgumentParser(description="Zeitlogging aus tymeprint exportieren und aggregieren")
    befehle = parser.add_subparsers(dest="befehl", required=True)
    export = befehle.add_parser("export", help="eigene Einträge in eine lokale CSV schreiben")
    export.add_argument("--wer", required=True, help="Vorname, wie im Zeitlogging-Auftrag (z. B. Ardit)")
    export.add_argument("--von", default=PROJEKTSTART, help=f"erstes Datum, Standard {PROJEKTSTART}")
    export.add_argument("--bis", default=dt.date.today().isoformat(), help="letztes Datum, Standard heute")
    export.set_defaults(funktion=cmd_export)
    agg = befehle.add_parser("aggregieren", help="lokale CSV aller Personen ohne Namen zusammenfassen")
    agg.add_argument("--erwartet", type=int, default=4, help="Anzahl Teammitglieder, Standard 4")
    agg.set_defaults(funktion=cmd_aggregieren)
    args = parser.parse_args()
    args.funktion(args)


if __name__ == "__main__":
    main()
