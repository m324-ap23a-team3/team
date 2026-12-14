"""Tests für Schätzung vs. Ist und Zeitanteile (team#58). Ohne Netzwerk und ohne Login."""
import unittest

import zeit_kennzahlen as zk


def karte(ticket, schaetzung, zustand="CLOSED", epic="E3 MS2 Tickets (US3)", labels="ms2"):
    return {"ticket": ticket, "titel": f"Titel {ticket}", "zustand": zustand, "schaetzung_min": schaetzung,
            "parent_titel": epic, "phase": "P2", "labels": labels}


def log(ticket, minuten, art="Arbeit", datum="2026-12-07", grund=""):
    return {"datum": datum, "ticket": ticket, "art": art, "projekt": "P2", "minuten": str(minuten),
            "eintraege": "1", "grund": grund}


class SchaetzungIst(unittest.TestCase):
    def test_abweichung_in_minuten_und_prozent(self):
        """Happy Path: 60 geschätzt, 90 geloggt ergibt +30 Minuten und +50 %, das ist ein Ausreisser."""
        daten = {"board_tickets": [karte("ms2#5", "60")],
                 "zeitlogging": [log("ms2#5", 50), log("ms2#5", 40, art="Warten")]}
        zeile, = zk.schaetzung_ist(daten, None)
        self.assertEqual((zeile["schaetzung_min"], zeile["ist_min"]), (60, 90))
        self.assertEqual((zeile["abweichung_min"], zeile["abweichung_pct"], zeile["ausreisser"]), (30, 50.0, "ja"))

    def test_unter_der_schaetzung_ist_negativ(self):
        """Happy Path: Weniger gebraucht als geschätzt ergibt eine negative Abweichung."""
        daten = {"board_tickets": [karte("ms2#2", "90")], "zeitlogging": [log("ms2#2", 72)]}
        zeile, = zk.schaetzung_ist(daten, None)
        self.assertEqual((zeile["abweichung_pct"], zeile["ausreisser"]), (-20.0, "nein"))

    def test_offene_tickets_epics_und_tickets_ohne_schaetzung_fallen_weg(self):
        """Sad Path: Verglichen wird nur, was geschlossen ist, eine Schätzung hat und kein Epic ist."""
        daten = {"board_tickets": [karte("ms2#6", "90", zustand="OPEN"), karte("ms2#7", ""),
                                   karte("team#8", "480", labels="epic;ms2")],
                 "zeitlogging": [log("ms2#6", 30)]}
        self.assertEqual([], zk.schaetzung_ist(daten, None))

    def test_ticket_ohne_geloggte_zeit_wird_markiert_statt_gerechnet(self):
        """Sad Path: Ohne geloggte Zeit gibt es keine Abweichung, sonst würde -100 % den Median verfälschen."""
        daten = {"board_tickets": [karte("ms1#4", "90")], "zeitlogging": []}
        zeile, = zk.schaetzung_ist(daten, None)
        self.assertEqual((zeile["ist_min"], zeile["abweichung_pct"], zeile["hinweis"]), (0, "", zk.OHNE_ZEIT))


class Zeitanteile(unittest.TestCase):
    DATEN = {"zeitlogging": [log("Meetings", 15, art="Meeting"), log("ms2#5", 60),
                             log("ms2#5", 25, art="Warten"), log("Meetings", 20, art="Meeting", datum="2026-12-14"),
                             log("infra#8", 80, datum="2026-12-14")]}

    def test_anteile_gesamt_ergeben_100_prozent(self):
        """Happy Path: Die Anteile der Arten am Total summieren sich auf 100 %."""
        gesamt = [z for z in zk.zeitanteile(self.DATEN, None) if z["umfang"] == "gesamt"]
        self.assertEqual({z["art"]: z["minuten"] for z in gesamt}, {"Arbeit": 140, "Meeting": 35, "Warten": 25})
        self.assertAlmostEqual(sum(z["anteil_pct"] for z in gesamt), 100.0, places=1)

    def test_anteile_pro_modultag(self):
        """Happy Path: Jeder Modultag hat seine eigenen Anteile."""
        tag = {z["art"]: z["anteil_pct"] for z in zk.zeitanteile(self.DATEN, None) if z["umfang"] == "2026-12-14"}
        self.assertEqual(tag, {"Arbeit": 80.0, "Meeting": 20.0})


class Zusammenfassung(unittest.TestCase):
    def daten(self, meeting_minuten):
        return {"board_tickets": [karte("ms2#5", "60"), karte("ms2#2", "90"), karte("ms1#4", "90", epic="E2 MS1")],
                "zeitlogging": [log("ms2#5", 90), log("ms2#2", 72), log("Meetings", meeting_minuten, art="Meeting"),
                                log("ms2#5", 20, art="Warten", grund="Review"),
                                log("ms2#2", 10, art="Warten", grund="Pipeline")]}

    def zeile(self, ergebnis, kennzahl, umfang_beginnt=""):
        return next(z for z in ergebnis if z["kennzahl"] == kennzahl and z["umfang"].startswith(umfang_beginnt))

    def test_median_ausreisser_und_tickets_ohne_zeit(self):
        """Der Median rechnet nur mit Tickets mit geloggter Zeit, Ausreisser und Tickets ohne Zeit sind benannt."""
        ergebnis = zk.zeit(self.daten(30), None)
        alle = self.zeile(ergebnis, "schaetzung_vs_ist", "alle")
        # ms2#5: 60 geschätzt, 110 geloggt (+83.3 %); ms2#2: 90 geschätzt, 82 geloggt (-8.9 %)
        self.assertEqual((alle["anzahl"], alle["wert"]), (2, 37.2))
        self.assertIn("Ausreisser: ms2#5", alle["hinweis"])
        self.assertIn("zu wenig Daten", alle["hinweis"])
        ohne = self.zeile(ergebnis, "schaetzung_vs_ist", "geschlossen, aber")
        self.assertEqual((ohne["anzahl"], ohne["hinweis"]), (1, "ms1#4"))

    def test_meeting_anteil_gegen_die_grenze(self):
        """Der Meeting-Anteil wird mit unserer Grenze von 17 % verglichen."""
        unter = self.zeile(zk.zeit(self.daten(30), None), "meeting_anteil")
        ueber = self.zeile(zk.zeit(self.daten(120), None), "meeting_anteil")
        self.assertEqual(unter["hinweis"], "innerhalb der Grenze")
        self.assertEqual(ueber["hinweis"], "über der Grenze")
        self.assertGreater(ueber["wert"], zk.MEETING_GRENZE_PCT)

    def test_warten_nach_grund(self):
        """Wartezeit wird nach Grund aufgeteilt, der grösste zuerst."""
        gruende = [z for z in zk.zeit(self.daten(30), None) if z["kennzahl"] == "warten_nach_grund"]
        self.assertEqual([(g["umfang"], g["anzahl"], g["wert"]) for g in gruende],
                         [("Review", 20, 66.7), ("Pipeline", 10, 33.3)])

    def test_ohne_wartezeit_steht_das_da(self):
        """Sad Path: Gibt es keinen Eintrag mit Art Warten, weist die Zusammenfassung das aus."""
        ergebnis = zk.zeit({"board_tickets": [], "zeitlogging": [log("ms2#5", 30)]}, None)
        self.assertEqual(self.zeile(ergebnis, "warten_nach_grund")["hinweis"], "keine Einträge mit Art Warten")


if __name__ == "__main__":
    unittest.main()
