"""Tests für die Normalisierung des Zeitloggings (team#57). Ohne Netzwerk und ohne Login.

  python -m unittest discover -s tools/kennzahlen/zeitlogging
"""
import datetime as dt
import unittest

import tymeprint_export as tx


def utc(iso):
    """Ersatz für die Zeitzonen-Umrechnung des Skills: UTC bleibt UTC."""
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def eintrag(projekt, beschreibung, minuten=30, start="2026-12-07T09:00:00Z", task="Arbeit/Dev"):
    return {
        "projectName": projekt,
        "taskName": task,
        "description": beschreibung,
        "durationMinutes": minuten,
        "start": start,
    }


class TicketTests(unittest.TestCase):
    def test_ticket_aus_der_beschreibung(self):
        """Happy Path: Das Ticket steht in der Beschreibung und wird mit Repo und Nummer übernommen."""
        self.assertEqual("ms2#5", tx.ticket_aus("P2", "ms2#5 Validierung Datum und Status"))
        self.assertEqual("infra#8", tx.ticket_aus("P4", "Runbook für INFRA#8"))

    def test_erstes_ticket_gewinnt(self):
        """Stehen mehrere Tickets in der Beschreibung, zählt die Zeit auf das erste."""
        self.assertEqual("infra#18", tx.ticket_aus("P3", "Reviews: infra#18, ms1#22, ms2#18"))

    def test_dauerauftrag_aus_dem_projekt(self):
        """Ohne Ticket in der Beschreibung bestimmt das tymeprint-Projekt den Dauerauftrag."""
        self.assertEqual("Meetings", tx.ticket_aus("Meetings", "Team Meeting (Scrum)"))
        self.assertEqual("Theorie", tx.ticket_aus("Plenumsunterricht", "Notenskala besprochen"))
        self.assertEqual("Einrichten", tx.ticket_aus("Einrichtung", "Repos angelegt"))

    def test_ohne_ticket(self):
        """Sad Path: Weder Ticket noch Dauerauftrag erkennbar, der Eintrag wird als «ohne Ticket» markiert."""
        self.assertEqual(tx.OHNE_TICKET, tx.ticket_aus("P2", "alle ms1/2 Tickets erledigt"))
        self.assertEqual(tx.OHNE_TICKET, tx.ticket_aus("Various", "Prüfung LB1 und Pause"))

    def test_nummer_ohne_repo_zaehlt_nicht(self):
        """Sad Path: «#5» ohne Repo ist nicht eindeutig und wird nicht als Ticket gewertet."""
        self.assertEqual(tx.OHNE_TICKET, tx.ticket_aus("P2", "PR #5 angeschaut"))


class ArtTests(unittest.TestCase):
    def test_arten(self):
        """Die Art wird aus Projekt und Beschreibung abgeleitet, weil tymeprint keine Art kennt."""
        self.assertEqual("Meeting", tx.art_aus("Meetings", "Meeting im Team"))
        self.assertEqual("Lernen", tx.art_aus("Theorie", "B3 erarbeiten"))
        self.assertEqual("Warten", tx.art_aus("P2", "ms2#5 wartet auf Review von Nico"))
        self.assertEqual("Incident", tx.art_aus("P4", "infra#22 Incident temp-01"))
        self.assertEqual("Arbeit", tx.art_aus("P4", "infra#8 Rollback-Runbook"))

    def test_jede_art_ist_eine_der_fuenf(self):
        """Es entstehen nur die fünf Arten aus dem Zeitlogging-Auftrag."""
        for projekt, text in [("Meetings", ""), ("Theorie", ""), ("P2", "warten"), ("P2", "incident"), ("P2", "")]:
            self.assertIn(tx.art_aus(projekt, text), tx.ARTEN)


class ZeilenTests(unittest.TestCase):
    def test_normalisiere(self):
        """Happy Path: Ein Worklog wird zu einer Zeile im Format Datum, Wer, Ticket, Art, Minuten, Beschreibung."""
        zeile = tx.normalisiere(eintrag("P4", " infra#8 Rollback-Runbook ", 25), "Ardit", utc)
        self.assertEqual(
            {
                "datum": "2026-12-07",
                "wer": "Ardit",
                "ticket": "infra#8",
                "art": "Arbeit",
                "minuten": 25,
                "beschreibung": "infra#8 Rollback-Runbook",
                "projekt": "P4",
                "task": "Arbeit/Dev",
            },
            zeile,
        )

    def test_aggregiere_ohne_personen(self):
        """Die aggregierte Tabelle summiert über alle Personen und enthält weder Namen noch Beschreibungen."""
        zeilen = [
            tx.normalisiere(eintrag("Meetings", "Daily", 15), "Ardit", utc),
            tx.normalisiere(eintrag("Meetings", "Daily", 15), "Nico", utc),
            tx.normalisiere(eintrag("P4", "infra#8 Runbook", 25), "Ardit", utc),
        ]
        ergebnis = tx.aggregiere(zeilen)
        self.assertEqual(
            [
                {"datum": "2026-12-07", "ticket": "Meetings", "art": "Meeting", "projekt": "Meetings", "minuten": 30, "eintraege": 2, "grund": ""},
                {"datum": "2026-12-07", "ticket": "infra#8", "art": "Arbeit", "projekt": "P4", "minuten": 25, "eintraege": 1, "grund": ""},
            ],
            ergebnis,
        )
        for zeile in ergebnis:
            self.assertNotIn("wer", zeile)
            self.assertNotIn("beschreibung", zeile)

    def test_grund_nur_bei_wartezeit(self):
        """Der Grund kommt nur bei Art Warten in die aggregierte Datei, ohne Ticket und ohne «wartet auf»."""
        self.assertEqual("Review von Nico", tx.grund_aus("Warten", "ms2#5 wartet auf Review von Nico"))
        self.assertEqual("Pipeline", tx.grund_aus("Warten", "Warten auf Pipeline."))
        self.assertEqual("ohne Angabe", tx.grund_aus("Warten", "ms2#5 warten"))
        self.assertEqual("", tx.grund_aus("Arbeit", "ms2#5 Validierung, wartet nicht"))


if __name__ == "__main__":
    unittest.main()
