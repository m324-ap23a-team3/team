"""DORA-Kennzahlen zum Tempo: Deployment Frequency und Lead Time for Changes (team#55).

Rechnet nur mit den CSV-Dateien des Sammelskripts, ohne Netzwerk. Aufgerufen von sammeln.py.
Definitionen und Begründung: docs/kennzahlen/DORA_Tempo.md
"""
import datetime as dt
import statistics

from dora_stabilitaet import PRODUKTION, deployments, minuten, version, zeit

SPALTEN_DEPLOYMENT_FREQUENZ = [
    "woche_ab", "kalenderwoche", "deployments_produktion", "davon_release",
    "tage_mit_deployment", "deployments_andere_umgebungen",
]

SPALTEN_LEAD_TIME = [
    "repo", "pr", "titel", "status", "erster_commit", "pr_erstellt", "gemergt", "release",
    "release_veroeffentlicht", "release_pr", "deployt", "deploy_lauf",
    "lead_time_h", "ab_pr_h", "entwicklung_h", "bis_release_h", "bis_produktion_h", "url",
]

SPALTEN_TEMPO = ["kennzahl", "umfang", "anzahl", "mittel", "median", "min", "max", "einheit", "hinweis"]

IN_PRODUKTION = "in Produktion"
OHNE_RELEASE = "ohne Release"
NICHT_DEPLOYT = "Release nicht deployt"

# Unter so vielen Werten ist ein Median nicht aussagekräftig
MIN_WERTE = 5


def stunden(start, ende):
    return round(minuten(start, ende) / 60, 1)


def montag(tag):
    return tag - dt.timedelta(days=tag.weekday())


def erfolgreiche(laeufe, umgebung=None, andere=False):
    for lauf in laeufe:
        if lauf["ergebnis"] != "success":
            continue
        if umgebung and (lauf["umgebung"] != umgebung) != andere:
            continue
        yield lauf


def deployment_frequenz(daten, stand, von):
    """Erfolgreiche Deployments pro Kalenderwoche, auch Wochen ohne Deployment."""
    laeufe = deployments(daten["workflow_laeufe"])
    release_commits = {pr["merge_commit"] for pr in daten["release_prs"]}
    produktion = list(erfolgreiche(laeufe, PRODUKTION))
    andere = list(erfolgreiche(laeufe, PRODUKTION, andere=True))

    zeilen = []
    woche = montag(von)
    while woche <= stand.date():
        ende = woche + dt.timedelta(days=7)

        def in_woche(lauf):
            return woche <= zeit(lauf["aktualisiert"]).date() < ende

        eigene = [l for l in produktion if in_woche(l)]
        zeilen.append({
            "woche_ab": woche.isoformat(),
            "kalenderwoche": woche.isocalendar()[1],
            "deployments_produktion": len(eigene),
            "davon_release": sum(l["commit"] in release_commits for l in eigene),
            "tage_mit_deployment": len({zeit(l["aktualisiert"]).date() for l in eigene}),
            "deployments_andere_umgebungen": sum(in_woche(l) for l in andere),
        })
        woche = ende
    return zeilen


def lead_time(daten, stand, von=None):
    """Eine Zeile pro gemergtem PR in ms1/ms2: über welches Release und welchen Lauf er in Produktion kam."""
    release_von = {(c["repo"], c["commit"]): c["tag"] for c in daten["release_commits"]}
    releases = {(r["repo"], r["tag"]): r for r in daten["releases"]}
    release_prs = sorted(daten["release_prs"], key=lambda p: p["gemergt"])
    produktion = list(erfolgreiche(deployments(daten["workflow_laeufe"]), PRODUKTION))

    zeilen = []
    for pr in daten["app_prs"]:
        start = zeit(pr["erster_commit"] or pr["erstellt"])
        zeile = {spalte: "" for spalte in SPALTEN_LEAD_TIME}
        zeile.update({
            "repo": pr["repo"], "pr": pr["nummer"], "titel": pr["titel"], "status": OHNE_RELEASE,
            "erster_commit": pr["erster_commit"], "pr_erstellt": pr["erstellt"], "gemergt": pr["gemergt"],
            "entwicklung_h": stunden(start, zeit(pr["gemergt"])), "url": pr["url"],
        })
        zeilen.append(zeile)

        tag = release_von.get((pr["repo"], pr["merge_commit"]))
        release = releases.get((pr["repo"], tag))
        if not release:
            continue
        zeile.update({
            "status": NICHT_DEPLOYT, "release": tag, "release_veroeffentlicht": release["veroeffentlicht"],
            "bis_release_h": stunden(zeit(pr["gemergt"]), zeit(release["veroeffentlicht"])),
        })

        # Erster Release-PR in infra, der mindestens diese Version setzt. Ein Rollback auf eine
        # tiefere Version liefert die Änderung nicht aus.
        release_pr = next((p for p in release_prs if p["app"] == pr["repo"]
                           and version(p["version"]) >= version(release["version"])), None)
        if not release_pr:
            continue
        zeile["release_pr"] = f"infra#{release_pr['nummer']}"
        lauf = next((l for l in produktion if l["erstellt"] >= release_pr["gemergt"]), None)
        if not lauf:
            continue
        deployt = zeit(lauf["aktualisiert"])
        zeile.update({
            "status": IN_PRODUKTION, "deployt": lauf["aktualisiert"],
            "deploy_lauf": f"{PRODUKTION}#{lauf['lauf_nummer']}",
            "lead_time_h": stunden(start, deployt),
            "ab_pr_h": stunden(zeit(pr["erstellt"]), deployt),
            "bis_produktion_h": stunden(zeit(release["veroeffentlicht"]), deployt),
        })
    return zeilen


def kennwerte(werte):
    if not werte:
        return {"mittel": "", "median": "", "min": "", "max": ""}
    return {
        "mittel": round(statistics.mean(werte), 1),
        "median": round(statistics.median(werte), 1),
        "min": min(werte),
        "max": max(werte),
    }


def hinweis_werte(werte):
    if not werte:
        return "keine Werte"
    if len(werte) < MIN_WERTE:
        return f"zu wenig Daten (weniger als {MIN_WERTE} Werte)"
    return ""


def tempo(daten, stand, von):
    """Zusammenfassung: Deployment Frequency pro Woche, Lead Time (Median und Spannweite)."""
    wochen = deployment_frequenz(daten, stand, von)
    prs = lead_time(daten, stand, von)
    produktiv = [p for p in prs if p["status"] == IN_PRODUKTION]
    laeufe = list(erfolgreiche(deployments(daten["workflow_laeufe"]), PRODUKTION))
    erstes = min((l["aktualisiert"] for l in laeufe), default="")
    nach_start = [p for p in produktiv if erstes and p["gemergt"] >= erstes]

    # Vor dem ersten Deployment gab es keine Produktion. Diese Wochen zählen nicht als «0 Deployments».
    erste_woche = montag(zeit(erstes).date()).isoformat() if erstes else ""
    seit_start = [w for w in wochen if erstes and w["woche_ab"] >= erste_woche]

    def woche(spalte, umfang):
        werte = [w[spalte] for w in seit_start]
        aktiv = sum(1 for w in werte if w)
        hinweis = f"{aktiv} von {len(werte)} Wochen mit Deployment, ab Woche {erste_woche}" if werte else "keine Werte"
        return {"kennzahl": "deployment_frequency", "umfang": umfang, "anzahl": sum(werte),
                **kennwerte(werte), "einheit": "Deployments pro Woche", "hinweis": hinweis}

    def lead(spalte, umfang, auswahl):
        werte = [p[spalte] for p in auswahl]
        return {"kennzahl": "lead_time_for_changes", "umfang": umfang, "anzahl": len(werte),
                **kennwerte(werte), "einheit": "Stunden", "hinweis": hinweis_werte(werte)}

    offen = [p for p in prs if p["status"] != IN_PRODUKTION]
    return [
        woche("deployments_produktion", f"{PRODUKTION}, alle Deployments"),
        woche("davon_release", f"{PRODUKTION}, nur Releases von ms1/ms2"),
        lead("lead_time_h", "ab erstem Commit, alle PRs in Produktion", produktiv),
        lead("lead_time_h", f"ab erstem Commit, PRs gemergt nach dem ersten Deployment ({erstes[:10]})", nach_start),
        lead("ab_pr_h", "ab PR-Erstellung, alle PRs in Produktion", produktiv),
        {"kennzahl": "lead_time_for_changes", "umfang": "noch nicht in Produktion", "anzahl": len(offen),
         **kennwerte([]), "einheit": "PRs",
         "hinweis": ", ".join(f"{p['repo']}#{p['pr']} ({p['status']})" for p in offen)},
    ]
