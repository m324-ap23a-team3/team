"""Tests für sammeln.py, ohne Netzwerk und ohne gh-Login.

  python -m unittest discover -s tools/kennzahlen
"""
import csv
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import sammeln

LAUF = {
    "id": 47789155865,
    "name": "CI",
    "path": ".github/workflows/ci.yml",
    "run_number": 12,
    "run_attempt": 2,
    "event": "pull_request",
    "head_branch": "feature/4-post",
    "head_sha": "d9156371ac2ac0b7f0102005370f48696777dc19",
    "status": "completed",
    "conclusion": "failure",
    "created_at": "2026-12-07T09:21:40Z",
    "run_started_at": "2026-12-07T09:21:40Z",
    "updated_at": "2026-12-07T09:23:10Z",
    "html_url": "https://github.com/m324-ap23a-team3/ms1/actions/runs/47789155865",
}


class WorkflowLaufZeile(unittest.TestCase):
    def test_felder_werden_uebernommen(self):
        zeile = sammeln.workflow_lauf_zeile("ms1", LAUF)
        self.assertEqual(zeile["repo"], "ms1")
        self.assertEqual(zeile["workflow"], "CI")
        self.assertEqual(zeile["ergebnis"], "failure")
        self.assertEqual(zeile["versuch"], 2)
        self.assertEqual(zeile["dauer_s"], 90)

    def test_zeile_hat_genau_die_spalten(self):
        zeile = sammeln.workflow_lauf_zeile("ms1", LAUF)
        self.assertEqual(list(zeile), sammeln.SPALTEN_WORKFLOW_LAEUFE)

    def test_laufender_lauf_hat_keine_dauer_und_kein_ergebnis(self):
        lauf = dict(LAUF, status="in_progress", conclusion=None)
        zeile = sammeln.workflow_lauf_zeile("ms1", lauf)
        self.assertEqual(zeile["dauer_s"], "")
        self.assertEqual(zeile["ergebnis"], "")


class WorkflowLaeufe(unittest.TestCase):
    def test_sammelt_alle_repos_mit_zeitraum_und_sortiert(self):
        aufrufe = []

        def falsches_gh(pfad, jq):
            aufrufe.append(pfad)
            if "/ms2/" in pfad:
                return [dict(LAUF, id=2, created_at="2026-12-01T08:00:00Z")]
            if "/infra/" in pfad:
                return [dict(LAUF, id=3, created_at="2026-12-10T08:00:00Z")]
            return [LAUF]

        with mock.patch.object(sammeln, "gh_api_zeilen", falsches_gh), \
                mock.patch("builtins.print"):
            zeilen = sammeln.workflow_laeufe("2026-11-09", "2026-12-14")

        self.assertEqual(len(aufrufe), 3)
        self.assertTrue(all("created=2026-11-09..2026-12-14" in pfad for pfad in aufrufe))
        self.assertEqual([z["repo"] for z in zeilen], ["ms2", "ms1", "infra"])


class GhLogin(unittest.TestCase):
    def test_login_wird_mit_einem_echten_aufruf_geprueft(self):
        """Happy Path: Geprüft wird mit `gh api user`, nicht mit `gh auth status` (scheitert bei einem
        ungültigen Token eines inaktiven Kontos, obwohl das aktive Konto funktioniert)."""
        with mock.patch.object(sammeln.shutil, "which", return_value="gh"), \
                mock.patch.object(sammeln, "gh", return_value="ardit\n") as gh:
            sammeln.pruefe_gh_login()
        gh.assert_called_once_with("api", "user", "--jq", ".login")

    def test_ohne_login_gibt_es_eine_verstaendliche_meldung(self):
        """Sad Path: Schlägt der Aufruf fehl, sagt die Meldung, was zu tun ist."""
        with mock.patch.object(sammeln.shutil, "which", return_value="gh"), \
                mock.patch.object(sammeln, "gh", side_effect=sammeln.Fehler("HTTP 401")):
            with self.assertRaisesRegex(sammeln.Fehler, "gh auth login"):
                sammeln.pruefe_gh_login()


class ReleasePrs(unittest.TestCase):
    def test_titel_mit_und_ohne_v(self):
        for titel, erwartet in [("ms2 1.2.0 auf temp-01 und aws-01", ("ms2", "1.2.0")),
                                ("ms1 v1.0.0 auf temp-01", ("ms1", "1.0.0"))]:
            zeile = sammeln.release_pr_zeile({"number": 1, "title": titel, "merged_at": "2026-12-07T09:00:00Z"})
            self.assertEqual((zeile["app"], zeile["version"]), erwartet)

    def test_andere_und_nicht_gemergte_prs_fallen_weg(self):
        self.assertIsNone(sammeln.release_pr_zeile(
            {"number": 1, "title": "infra#8 Rollback-Runbook", "merged_at": "2026-12-07T09:00:00Z"}))
        self.assertIsNone(sammeln.release_pr_zeile({"number": 2, "title": "ms2 1.2.0 auf temp-01", "merged_at": None}))

    def test_nur_im_zeitraum(self):
        prs = [{"number": 1, "title": "ms2 1.2.0 auf temp-01", "merged_at": "2026-11-30T10:00:00Z"},
               {"number": 2, "title": "ms2 1.3.0 auf temp-01", "merged_at": "2026-12-07T10:00:00Z"}]
        with mock.patch.object(sammeln, "gh_api_zeilen", return_value=prs), mock.patch("builtins.print"):
            zeilen = sammeln.release_prs("2026-12-01", "2026-12-14")
        self.assertEqual([z["nummer"] for z in zeilen], [2])


class Releases(unittest.TestCase):
    def test_nach_version_sortiert_und_nur_vx_y_z(self):
        roh = [{"tag_name": "v1.10.0", "published_at": "2026-12-07T09:00:00Z"},
               {"tag_name": "v1.2.0", "published_at": "2026-12-01T09:00:00Z"},
               {"tag_name": "test", "published_at": "2026-12-01T09:00:00Z"}]
        with mock.patch.object(sammeln, "gh_api_zeilen", return_value=roh):
            self.assertEqual([r["tag"] for r in sammeln.release_zeilen("ms2")], ["v1.2.0", "v1.10.0"])

    def test_commits_pro_release_seit_dem_vorherigen(self):
        aufrufe = []

        def falsches_gh(pfad, jq):
            aufrufe.append(pfad)
            if "/releases" in pfad:
                return [{"tag_name": "v1.0.0", "published_at": "x"}, {"tag_name": "v1.1.0", "published_at": "y"}]
            return [{"sha": "a"}]

        with mock.patch.object(sammeln, "gh_api_zeilen", falsches_gh), mock.patch("builtins.print"):
            zeilen = sammeln.release_commits("2026-11-09", "2026-12-14")
        self.assertTrue(any("commits?sha=v1.0.0" in p for p in aufrufe))
        self.assertTrue(any("compare/v1.0.0...v1.1.0" in p for p in aufrufe))
        self.assertEqual(len(zeilen), 4)  # 2 Repos x 2 Releases x 1 Commit


class AppPrs(unittest.TestCase):
    def test_erster_commit_ohne_merge_commits(self):
        with mock.patch.object(sammeln, "gh_api_zeilen",
                               return_value=[{"datum": "2026-12-07T09:00:00Z"}, {"datum": "2026-12-07T08:00:00Z"}]):
            self.assertEqual(sammeln.erster_commit("ms2", 5), "2026-12-07T08:00:00Z")

    def test_nur_gemergte_im_zeitraum(self):
        prs = [{"number": 1, "title": "a", "merged_at": "2026-12-07T09:00:00Z", "created_at": "2026-12-07T08:00:00Z"},
               {"number": 2, "title": "b", "merged_at": None, "created_at": "2026-12-07T08:00:00Z"},
               {"number": 3, "title": "c", "merged_at": "2026-11-01T09:00:00Z", "created_at": "2026-11-01T08:00:00Z"}]
        with mock.patch.object(sammeln, "gh_api_zeilen", return_value=prs), \
                mock.patch.object(sammeln, "erster_commit", return_value=""), mock.patch("builtins.print"):
            zeilen = sammeln.app_prs("2026-11-09", "2026-12-14")
        self.assertEqual([z["nummer"] for z in zeilen], [1, 1])  # je einmal aus ms1 und ms2


class Kennzahlen(unittest.TestCase):
    def test_fehlende_eingabe_wird_uebersprungen(self):
        with tempfile.TemporaryDirectory() as ordner, mock.patch("builtins.print"):
            sammeln.rechne_kennzahlen(Path(ordner), dt.datetime.now(dt.timezone.utc), dt.date(2026, 11, 9))
            self.assertEqual(list(Path(ordner).iterdir()), [])


class BoardTickets(unittest.TestCase):
    KARTE = {
        "status": {"name": "Done"}, "schaetzung": {"number": 60.0}, "phase": {"name": "P2"},
        "content": {"number": 5, "title": "US3 Validierung", "state": "CLOSED", "closedAt": "2026-12-07T08:56:24Z",
                    "repository": {"name": "ms2"}, "labels": {"nodes": [{"name": "ms2"}]},
                    "parent": {"number": 8, "title": "E3 MS2 Tickets (US3)", "repository": {"name": "team"}}},
    }

    def test_karte_wird_zur_zeile_mit_ticket_schaetzung_und_epic(self):
        """Happy Path: Das Ticket heisst wie im Zeitlogging (repo#nummer), die Schätzung ist eine ganze Zahl."""
        zeile = sammeln.board_ticket_zeile(self.KARTE)
        self.assertEqual(list(zeile), sammeln.SPALTEN_BOARD_TICKETS)
        self.assertEqual((zeile["ticket"], zeile["schaetzung_min"], zeile["parent"], zeile["parent_titel"]),
                         ("ms2#5", 60, "team#8", "E3 MS2 Tickets (US3)"))

    def test_karte_ohne_schaetzung_und_ohne_epic(self):
        """Sad Path: Fehlen Schätzung, Phase und Epic, bleiben die Felder leer statt 0."""
        karte = {"status": None, "schaetzung": None, "phase": None,
                 "content": {"number": 1, "title": "Kickoff", "state": "OPEN", "closedAt": None,
                             "repository": {"name": "team"}, "labels": {"nodes": []}, "parent": None}}
        zeile = sammeln.board_ticket_zeile(karte)
        self.assertEqual((zeile["schaetzung_min"], zeile["phase"], zeile["parent"], zeile["geschlossen"]), ("", "", "", ""))

    def test_karte_ohne_issue_faellt_weg(self):
        """Sad Path: Entwürfe und Pull Requests auf dem Board sind keine Tickets."""
        self.assertIsNone(sammeln.board_ticket_zeile({"content": {}}))


class Argumente(unittest.TestCase):
    def test_standard_ist_ganzes_projekt_und_alle_quellen(self):
        args = sammeln.argumente([])
        self.assertEqual(args.von, dt.date(2026, 11, 9))
        self.assertEqual(args.bis, dt.date.today())
        self.assertEqual(args.quellen, list(sammeln.QUELLEN))

    def test_von_nach_bis_wird_abgelehnt(self):
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            sammeln.argumente(["--von", "2026-12-14", "--bis", "2026-12-01"])

    def test_falsches_datum_wird_abgelehnt(self):
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            sammeln.argumente(["--von", "14.12.2026"])


class SchreibeCsv(unittest.TestCase):
    def test_kopfzeile_und_inhalt(self):
        with tempfile.TemporaryDirectory() as ordner:
            pfad = Path(ordner) / "unter" / "test.csv"
            zeile = sammeln.workflow_lauf_zeile("ms1", LAUF)
            sammeln.schreibe_csv(pfad, sammeln.SPALTEN_WORKFLOW_LAEUFE, [zeile])
            with pfad.open(encoding="utf-8", newline="") as datei:
                gelesen = list(csv.DictReader(datei))
        self.assertEqual(len(gelesen), 1)
        self.assertEqual(gelesen[0]["lauf_id"], "47789155865")


if __name__ == "__main__":
    unittest.main()
