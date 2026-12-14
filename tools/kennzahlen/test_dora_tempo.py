"""Tests für dora_tempo.py, ohne Netzwerk.

  python -m unittest discover -s tools/kennzahlen
"""
import datetime as dt
import unittest

import dora_tempo as tempo
from test_dora_stabilitaet import lauf, pr as release_pr

STAND = dt.datetime(2026, 12, 14, 12, 0, tzinfo=dt.timezone.utc)
VON = dt.date(2026, 11, 23)


def app_pr(repo, nummer, erster, erstellt, gemergt, commit):
    return {"repo": repo, "nummer": str(nummer), "titel": "", "erster_commit": erster,
            "erstellt": erstellt, "gemergt": gemergt, "merge_commit": commit, "url": ""}


def release(repo, tag, veroeffentlicht):
    return {"repo": repo, "tag": tag, "version": tag[1:], "veroeffentlicht": veroeffentlicht, "url": ""}


def daten(laeufe=(), release_prs=(), releases=(), release_commits=(), app_prs=()):
    return {"workflow_laeufe": list(laeufe), "release_prs": list(release_prs), "releases": list(releases),
            "release_commits": list(release_commits), "app_prs": list(app_prs)}


# Ein durchgehender Fall: PR ms2#5 -> Release v1.1.0 -> infra#20 -> Deploy temp-01 #8
DURCHGEHEND = daten(
    laeufe=[
        lauf("temp-01", 7, "success", "2026-11-30T10:00:00Z", "2026-11-30T10:01:00Z", "x"),
        lauf("temp-01", 8, "success", "2026-12-07T09:00:00Z", "2026-12-07T09:01:00Z", "r20"),
        lauf("aws-01", 2, "success", "2026-12-07T09:00:00Z", "2026-12-07T09:02:00Z", "r20"),
    ],
    release_prs=[release_pr(20, "ms2", "1.1.0", "2026-12-07T08:59:00Z", "r20")],
    releases=[release("ms2", "v1.1.0", "2026-12-07T08:58:00Z")],
    release_commits=[{"repo": "ms2", "tag": "v1.1.0", "commit": "m5"}],
    app_prs=[app_pr("ms2", 5, "2026-12-07T07:00:00Z", "2026-12-07T07:30:00Z", "2026-12-07T08:55:00Z", "m5")],
)


class DeploymentFrequenz(unittest.TestCase):
    def test_wochen_ohne_deployment_erscheinen_mit_null(self):
        wochen = tempo.deployment_frequenz(DURCHGEHEND, STAND, VON)
        self.assertEqual([w["woche_ab"] for w in wochen],
                         ["2026-11-23", "2026-11-30", "2026-12-07", "2026-12-14"])
        self.assertEqual([w["deployments_produktion"] for w in wochen], [0, 1, 1, 0])

    def test_release_und_andere_umgebungen(self):
        woche = tempo.deployment_frequenz(DURCHGEHEND, STAND, VON)[2]
        self.assertEqual(woche["davon_release"], 1)
        self.assertEqual(woche["deployments_andere_umgebungen"], 1)
        self.assertEqual(woche["kalenderwoche"], 50)

    def test_rote_laeufe_zaehlen_nicht(self):
        d = daten(laeufe=[lauf("temp-01", 1, "failure", "2026-12-07T09:00:00Z", "2026-12-07T09:01:00Z")])
        self.assertEqual(tempo.deployment_frequenz(d, STAND, VON)[2]["deployments_produktion"], 0)


class LeadTime(unittest.TestCase):
    def test_durchgehender_fall_mit_etappen(self):
        zeile = tempo.lead_time(DURCHGEHEND, STAND)[0]
        self.assertEqual(zeile["status"], tempo.IN_PRODUKTION)
        self.assertEqual((zeile["release"], zeile["release_pr"], zeile["deploy_lauf"]),
                         ("v1.1.0", "infra#20", "temp-01#8"))
        self.assertEqual(zeile["lead_time_h"], 2.0)
        self.assertEqual(zeile["ab_pr_h"], 1.5)
        self.assertEqual(zeile["entwicklung_h"], 1.9)

    def test_ohne_release(self):
        d = dict(DURCHGEHEND, release_commits=[])
        self.assertEqual(tempo.lead_time(d, STAND)[0]["status"], tempo.OHNE_RELEASE)

    def test_release_ohne_deployment(self):
        d = dict(DURCHGEHEND, workflow_laeufe=[])
        zeile = tempo.lead_time(d, STAND)[0]
        self.assertEqual(zeile["status"], tempo.NICHT_DEPLOYT)
        self.assertEqual(zeile["lead_time_h"], "")

    def test_uebersprungenes_release_kommt_mit_dem_naechsten(self):
        # v1.0.3 hatte keinen eigenen Release-PR, infra#20 setzt direkt 1.1.0
        d = dict(DURCHGEHEND, releases=[release("ms2", "v1.0.3", "2026-12-07T08:22:00Z")],
                 release_commits=[{"repo": "ms2", "tag": "v1.0.3", "commit": "m5"}])
        zeile = tempo.lead_time(d, STAND)[0]
        self.assertEqual((zeile["release"], zeile["release_pr"]), ("v1.0.3", "infra#20"))

    def test_rollback_auf_tiefere_version_liefert_nicht_aus(self):
        d = dict(DURCHGEHEND, release_prs=[release_pr(38, "ms2", "1.0.0", "2026-12-07T08:59:00Z", "r38")])
        self.assertEqual(tempo.lead_time(d, STAND)[0]["status"], tempo.NICHT_DEPLOYT)

    def test_ohne_ersten_commit_gilt_pr_erstellung(self):
        d = dict(DURCHGEHEND, app_prs=[dict(DURCHGEHEND["app_prs"][0], erster_commit="")])
        self.assertEqual(tempo.lead_time(d, STAND)[0]["lead_time_h"], 1.5)


class Tempo(unittest.TestCase):
    def test_zusammenfassung(self):
        zeilen = tempo.tempo(DURCHGEHEND, STAND, VON)
        alle, releases, lead, nach_start, ab_pr, offen = zeilen
        # Wochen vor dem ersten Deployment (23.11.) zählen nicht
        self.assertEqual((alle["anzahl"], alle["median"]), (2, 1))
        self.assertIn("2 von 3 Wochen", alle["hinweis"])
        self.assertEqual(releases["anzahl"], 1)
        self.assertEqual((lead["anzahl"], lead["median"]), (1, 2.0))
        self.assertIn("zu wenig Daten", lead["hinweis"])
        self.assertEqual(nach_start["anzahl"], 1)
        self.assertEqual(offen["anzahl"], 0)

    def test_ohne_daten(self):
        zeilen = tempo.tempo(daten(), STAND, VON)
        self.assertEqual(zeilen[0]["hinweis"], "keine Werte")
        self.assertEqual(zeilen[2]["hinweis"], "keine Werte")


if __name__ == "__main__":
    unittest.main()
