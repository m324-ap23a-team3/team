"""Kennzahlen aus Zeitlogging und Board: Schätzung vs. Ist und Zeitanteile (team#58).

Rechnet nur mit den CSV-Dateien des Sammelskripts, ohne Netzwerk. Aufgerufen von sammeln.py.
Eingaben: board_tickets.csv (Board-Feld «Schätzung (min)») und zeitlogging.csv (aggregierter Export aus
tools/kennzahlen/zeitlogging). Definitionen und Begründung: docs/kennzahlen/Zeit.md
"""
import statistics

# Unsere Grenze für den Meeting-Anteil (docs/Meetings_Arbeitsprozesse.md, Kap. 1 und 8)
MEETING_GRENZE_PCT = 17.0

# Ab dieser Abweichung von der Schätzung gilt ein Ticket als Ausreisser
AUSREISSER_PCT = 50.0

# Unter so vielen Werten ist ein Median nicht aussagekräftig
MIN_WERTE = 5

SPALTEN_SCHAETZUNG_IST = [
    "ticket", "titel", "epic", "phase", "labels", "schaetzung_min", "ist_min",
    "abweichung_min", "abweichung_pct", "ausreisser", "hinweis",
]

SPALTEN_ZEITANTEILE = ["umfang", "art", "minuten", "anteil_pct"]

SPALTEN_ZEIT = ["kennzahl", "umfang", "anzahl", "wert", "einheit", "hinweis"]

OHNE_ZEIT = "keine Zeit geloggt"


def prozent(teil, ganzes):
    return round(100 * teil / ganzes, 1) if ganzes else 0.0


def ist_pro_ticket(zeitlogging):
    """Geloggte Minuten pro Ticket über alle Arten (Arbeit, Warten, Incident ...)."""
    summen = {}
    for zeile in zeitlogging:
        summen[zeile["ticket"]] = summen.get(zeile["ticket"], 0) + int(zeile["minuten"])
    return summen


def schaetzung_ist(daten, stand, von=None):
    """Eine Zeile pro geschlossenem Ticket mit Schätzung: geschätzte gegenüber geloggten Minuten."""
    ist = ist_pro_ticket(daten["zeitlogging"])
    zeilen = []
    for karte in daten["board_tickets"]:
        if karte["zustand"] != "CLOSED" or not karte["schaetzung_min"] or "epic" in karte["labels"].split(";"):
            continue
        schaetzung = int(float(karte["schaetzung_min"]))
        geloggt = ist.get(karte["ticket"], 0)
        zeile = {
            "ticket": karte["ticket"], "titel": karte["titel"], "epic": karte["parent_titel"],
            "phase": karte["phase"], "labels": karte["labels"],
            "schaetzung_min": schaetzung, "ist_min": geloggt,
            "abweichung_min": "", "abweichung_pct": "", "ausreisser": "", "hinweis": "",
        }
        if geloggt == 0:
            # Ohne geloggte Zeit wäre die Abweichung -100 % und würde den Median verfälschen
            zeile["hinweis"] = OHNE_ZEIT
        else:
            abweichung = prozent(geloggt - schaetzung, schaetzung)
            zeile.update({
                "abweichung_min": geloggt - schaetzung,
                "abweichung_pct": abweichung,
                "ausreisser": "ja" if abs(abweichung) >= AUSREISSER_PCT else "nein",
            })
        zeilen.append(zeile)
    return sorted(zeilen, key=lambda z: (z["epic"], z["ticket"]))


def zeitanteile(daten, stand, von=None):
    """Minuten und Anteil pro Art, gesamt und pro Modultag."""
    gesamt, pro_tag = {}, {}
    for zeile in daten["zeitlogging"]:
        minuten = int(zeile["minuten"])
        gesamt[zeile["art"]] = gesamt.get(zeile["art"], 0) + minuten
        tag = pro_tag.setdefault(zeile["datum"], {})
        tag[zeile["art"]] = tag.get(zeile["art"], 0) + minuten

    def zeilen(umfang, summen):
        total = sum(summen.values())
        return [{"umfang": umfang, "art": art, "minuten": minuten, "anteil_pct": prozent(minuten, total)}
                for art, minuten in sorted(summen.items())]

    ergebnis = zeilen("gesamt", gesamt)
    for datum in sorted(pro_tag):
        ergebnis.extend(zeilen(datum, pro_tag[datum]))
    return ergebnis


def hinweis_werte(werte):
    if not werte:
        return "keine Werte"
    if len(werte) < MIN_WERTE:
        return f"zu wenig Daten (weniger als {MIN_WERTE} Werte)"
    return ""


def zeit(daten, stand, von=None):
    """Zusammenfassung: Schätzgenauigkeit (gesamt und pro Epic), Meeting-Anteil gegen die Grenze, Warten nach Grund."""
    tickets = schaetzung_ist(daten, stand, von)
    mit_zeit = [t for t in tickets if t["hinweis"] != OHNE_ZEIT]
    ergebnis = []

    def abweichung(umfang, auswahl):
        werte = [t["abweichung_pct"] for t in auswahl]
        ausreisser = [t["ticket"] for t in auswahl if t["ausreisser"] == "ja"]
        hinweis = hinweis_werte(werte)
        if ausreisser:
            hinweis = "; ".join(filter(None, [hinweis, "Ausreisser: " + ", ".join(ausreisser)]))
        return {"kennzahl": "schaetzung_vs_ist", "umfang": umfang, "anzahl": len(werte),
                "wert": round(statistics.median(werte), 1) if werte else "",
                "einheit": "Median der Abweichung in %", "hinweis": hinweis}

    ergebnis.append(abweichung("alle geschlossenen Tickets mit Schätzung und geloggter Zeit", mit_zeit))
    for epic in sorted({t["epic"] for t in mit_zeit}):
        ergebnis.append(abweichung(epic or "ohne Epic", [t for t in mit_zeit if t["epic"] == epic]))
    ohne = [t["ticket"] for t in tickets if t["hinweis"] == OHNE_ZEIT]
    ergebnis.append({"kennzahl": "schaetzung_vs_ist", "umfang": "geschlossen, aber keine Zeit geloggt",
                     "anzahl": len(ohne), "wert": "", "einheit": "Tickets", "hinweis": ", ".join(ohne)})

    gesamt = {z["art"]: z for z in zeitanteile(daten, stand, von) if z["umfang"] == "gesamt"}
    total = sum(z["minuten"] for z in gesamt.values())
    for art in sorted(gesamt):
        ergebnis.append({"kennzahl": "zeitanteil", "umfang": art, "anzahl": gesamt[art]["minuten"],
                         "wert": gesamt[art]["anteil_pct"], "einheit": "% der geloggten Zeit",
                         "hinweis": f"{gesamt[art]['minuten']} von {total} Minuten"})

    meeting = gesamt.get("Meeting", {"anteil_pct": 0.0})["anteil_pct"]
    ergebnis.append({
        "kennzahl": "meeting_anteil", "umfang": f"gegen unsere Grenze von {MEETING_GRENZE_PCT:g} %",
        "anzahl": "", "wert": meeting, "einheit": "% der geloggten Zeit",
        "hinweis": ("über der Grenze" if meeting > MEETING_GRENZE_PCT else "innerhalb der Grenze") if total else "keine Werte",
    })

    gruende = {}
    for zeile in daten["zeitlogging"]:
        if zeile["art"] == "Warten":
            grund = zeile.get("grund") or "ohne Angabe"
            gruende[grund] = gruende.get(grund, 0) + int(zeile["minuten"])
    warten = sum(gruende.values())
    for grund, minuten in sorted(gruende.items(), key=lambda g: -g[1]):
        ergebnis.append({"kennzahl": "warten_nach_grund", "umfang": grund, "anzahl": minuten,
                         "wert": prozent(minuten, warten), "einheit": "% der Wartezeit", "hinweis": ""})
    if not gruende:
        ergebnis.append({"kennzahl": "warten_nach_grund", "umfang": "", "anzahl": 0, "wert": "",
                         "einheit": "% der Wartezeit", "hinweis": "keine Einträge mit Art Warten"})
    return ergebnis
