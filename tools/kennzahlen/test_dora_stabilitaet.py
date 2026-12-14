"""Tests für dora_stabilitaet.py, ohne Netzwerk.

  python -m unittest discover -s tools/kennzahlen
"""
import datetime as dt
import unittest

import dora_stabilitaet as dora

STAND = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.timezone.utc)


def lauf(umgebung, nummer, ergebnis, start, ende, commit="c"):
    return {
        "repo": "infra", "workflow": f"Deploy {umgebung}",
        "workflow_datei": f".github/workflows/deploy-{umgebung}.yml",
        "lauf_id": str(1000 + nummer), "lauf_nummer": str(nummer), "versuch": "1",
        "ausloeser": "push", "branch": "main", "commit": commit, "status": "completed",
        "ergebnis": ergebnis, "erstellt": start, "gestartet": start, "aktualisiert": ende,
        "dauer_s": "", "url": "",
    }


def pr(nummer, app, version, gemergt, commit):
    return {"nummer": str(nummer), "app": app, "version": version, "erstellt": gemergt,
            "gemergt": gemergt, "merge_commit": commit, "titel": "", "url": ""}


def daten(laeufe, prs=(), incidents=()):
    return {"workflow_laeufe": list(laeufe), "release_prs": list(prs), "incidents": list(incidents)}


class Deployments(unittest.TestCase):
    def test_nur_abgeschlossene_deploy_laeufe_aus_infra(self):
        laeufe = [
            lauf("temp-01", 1, "success", "2026-12-07T09:00:00Z", "2026-12-07T09:01:00Z"),
            dict(lauf("temp-01", 2, "", "2026-12-07T10:00:00Z", ""), status="in_progress"),
            dict(lauf("temp-01", 3, "success", "2026-12-07T11:00:00Z", "2026-12-07T11:01:00Z"),
                 workflow_datei=".github/workflows/release-pr.yml"),
            dict(lauf("temp-01", 4, "success", "2026-12-07T12:00:00Z", "2026-12-07T12:01:00Z"), repo="ms1"),
        ]
        self.assertEqual([l["lauf_nummer"] for l in dora.deployments(laeufe)], ["1"])

    def test_umgebung_auch_ohne_workflow_namen(self):
        l = dict(lauf("aws-01", 1, "startup_failure", "2026-12-07T09:00:00Z", "2026-12-07T09:00:01Z"),
                 workflow=".github/workflows/deploy-aws-01.yml")
        self.assertEqual(dora.deployments([l])[0]["umgebung"], "aws-01")


class ChangeFailure(unittest.TestCase):
    def test_rote_laeufe_in_folge_sind_ein_fall_bis_zum_naechsten_erfolg(self):
        zeilen = dora.change_failure(daten([
            lauf("aws-01", 1, "success", "2026-12-14T08:00:00Z", "2026-12-14T08:01:00Z"),
            lauf("aws-01", 2, "failure", "2026-12-14T09:00:00Z", "2026-12-14T09:10:00Z"),
            lauf("aws-01", 3, "cancelled", "2026-12-14T09:20:00Z", "2026-12-14T09:25:00Z"),
            lauf("aws-01", 4, "success", "2026-12-14T09:40:00Z", "2026-12-14T09:42:00Z"),
        ]), STAND)
        self.assertEqual([z["fehlgeschlagen"] for z in zeilen], ["nein", "ja", "ja", "nein"])
        self.assertEqual(zeilen[1]["fall"], "aws-01#2")
        self.assertEqual(zeilen[2]["fall"], "aws-01#2")
        self.assertEqual(zeilen[1]["wiederhergestellt"], "2026-12-14T09:42:00Z")
        self.assertEqual(zeilen[1]["time_to_restore_min"], 32.0)
        self.assertEqual(zeilen[2]["time_to_restore_min"], "")

    def test_fall_ohne_erfolg_danach_bleibt_offen(self):
        zeilen = dora.change_failure(daten([
            lauf("aws-01", 1, "failure", "2026-12-14T09:00:00Z", "2026-12-14T09:10:00Z"),
        ]), STAND)
        self.assertEqual(zeilen[0]["wiederhergestellt"], "offen")

    def test_umgebungen_werden_getrennt_bewertet(self):
        zeilen = dora.change_failure(daten([
            lauf("aws-01", 1, "failure", "2026-12-14T09:00:00Z", "2026-12-14T09:10:00Z"),
            lauf("temp-01", 1, "success", "2026-12-14T09:30:00Z", "2026-12-14T09:31:00Z"),
        ]), STAND)
        aws = next(z for z in zeilen if z["umgebung"] == "aws-01")
        self.assertEqual(aws["wiederhergestellt"], "offen")

    def test_rollback_markiert_das_zurueckgenommene_deployment(self):
        zeilen = dora.change_failure(daten(
            [
                lauf("temp-01", 1, "success", "2026-12-07T09:00:00Z", "2026-12-07T09:01:00Z", "a"),
                lauf("temp-01", 2, "success", "2026-12-07T10:00:00Z", "2026-12-07T10:01:00Z", "b"),
            ],
            [pr(50, "ms2", "1.3.0", "2026-12-07T08:59:00Z", "a"),
             pr(51, "ms2", "1.2.0", "2026-12-07T09:59:00Z", "b")],
        ), STAND)
        self.assertEqual(zeilen[0]["fehlgeschlagen"], "ja")
        self.assertEqual(zeilen[0]["grund"], "Rollback mit infra#51")
        self.assertEqual(zeilen[0]["time_to_restore_min"], 60.0)
        self.assertEqual(zeilen[1]["fehlgeschlagen"], "nein")

    def test_geplanter_rollback_test_zaehlt_nicht(self):
        nummer = next(iter(dora.ROLLBACK_TESTS))
        zeilen = dora.change_failure(daten(
            [lauf("temp-01", 1, "success", "2026-12-07T09:00:00Z", "2026-12-07T09:01:00Z", "a")],
            [pr(27, "ms2", "1.3.0", "2026-12-07T08:59:00Z", "a"),
             pr(nummer, "ms2", "1.2.0", "2026-12-14T08:09:00Z", "b")],
        ), STAND)
        self.assertEqual(zeilen[0]["fehlgeschlagen"], "nein")

    def test_hoehere_version_ist_kein_rollback(self):
        prs = [pr(1, "ms2", "1.2.0", "2026-12-07T09:00:00Z", "a"),
               pr(2, "ms1", "1.0.0", "2026-12-07T09:30:00Z", "b"),
               pr(3, "ms2", "1.10.0", "2026-12-07T10:00:00Z", "c")]
        self.assertEqual(dora.rollbacks(prs), [])


class Stabilitaet(unittest.TestCase):
    def test_zusammenfassung_pro_umgebung_und_incidents(self):
        ergebnis = dora.stabilitaet(daten(
            [
                lauf("temp-01", 1, "success", "2026-12-14T08:00:00Z", "2026-12-14T08:01:00Z"),
                lauf("temp-01", 2, "failure", "2026-12-14T09:00:00Z", "2026-12-14T09:10:00Z"),
                lauf("temp-01", 3, "success", "2026-12-14T09:20:00Z", "2026-12-14T09:30:00Z"),
                lauf("temp-01", 4, "success", "2026-12-14T10:00:00Z", "2026-12-14T10:01:00Z"),
                lauf("aws-01", 1, "failure", "2026-12-14T11:00:00Z", "2026-12-14T11:30:00Z"),
            ],
            incidents=[{"repo": "ms2", "nummer": "9", "titel": "", "status": "closed",
                        "erstellt": "2026-12-14T08:00:00Z", "geschlossen": "2026-12-14T09:30:00Z", "url": ""}],
        ), STAND)
        temp, aws, inc = ergebnis
        self.assertEqual((temp["bereich"], temp["produktion"]), ("temp-01", "ja"))
        self.assertEqual(temp["change_failure_rate_pct"], 25.0)
        self.assertEqual(temp["ttr_median_min"], 20.0)
        self.assertIn("zu wenig Daten", temp["hinweis"])
        self.assertEqual((aws["faelle_offen"], aws["offen_laengster_min"]), (1, 30.0))
        self.assertEqual(aws["hinweis"], "noch kein Fall behoben")
        self.assertEqual((inc["faelle"], inc["ttr_median_min"]), (1, 90.0))

    def test_ohne_incidents(self):
        inc = dora.stabilitaet(daten([]), STAND)[-1]
        self.assertEqual((inc["faelle"], inc["hinweis"]), (0, "keine Fälle"))


if __name__ == "__main__":
    unittest.main()
