"""DORA-Kennzahlen zur Stabilität: Change Failure Rate und Time to Restore (team#56).

Rechnet nur mit den CSV-Dateien des Sammelskripts, ohne Netzwerk. Aufgerufen von sammeln.py.
Definitionen und Begründung: docs/kennzahlen/DORA_Stabilitaet.md
"""
import datetime as dt
import re
import statistics

# Welche Umgebung als Produktion gilt (gleiche Definition wie team#55). temp-01 ist das dauernd
# erreichbare System (docs/CD.md, Kap. 3); aws-01 wird trotzdem getrennt ausgewiesen.
PRODUKTION = "temp-01"

# Deploy-Workflows in infra: .github/workflows/deploy-<umgebung>.yml
DEPLOY_DATEI = re.compile(r"^\.github/workflows/deploy-([\w-]+)\.yml$")

# Rollback-PRs, die kein Fehler waren, sondern ein geplanter Test. Nummer im Repo infra -> Grund.
ROLLBACK_TESTS = {
    "38": "geplanter Rollback-Test ms2 1.3.0 -> 1.2.0 (infra#8, docs/rollback.md)",
}

# Unter so vielen behobenen Fällen ist ein Median nicht aussagekräftig
MIN_FAELLE = 5

SPALTEN_CHANGE_FAILURE = [
    "umgebung", "produktion", "lauf_nummer", "lauf_id", "commit", "erstellt", "ende", "ergebnis",
    "fehlgeschlagen", "grund", "fall", "wiederhergestellt", "time_to_restore_min", "url",
]

SPALTEN_STABILITAET = [
    "bereich", "produktion", "deployments", "fehlgeschlagen", "change_failure_rate_pct",
    "faelle", "faelle_behoben", "ttr_median_min", "ttr_min_min", "ttr_max_min",
    "faelle_offen", "offen_laengster_min", "hinweis",
]


def zeit(wert):
    return dt.datetime.fromisoformat(wert.replace("Z", "+00:00")) if wert else None


def minuten(start, ende):
    return round((ende - start).total_seconds() / 60, 1)


def version(text):
    return tuple(int(teil) for teil in text.split("."))


def deployments(workflow_laeufe):
    """Abgeschlossene Läufe der Deploy-Workflows in infra, pro Umgebung chronologisch."""
    ergebnis = []
    for lauf in workflow_laeufe:
        treffer = DEPLOY_DATEI.match(lauf["workflow_datei"])
        if lauf["repo"] != "infra" or not treffer or lauf["status"] != "completed":
            continue
        if lauf["ergebnis"] == "skipped":
            continue
        ergebnis.append({"umgebung": treffer.group(1), **lauf})
    return sorted(ergebnis, key=lambda l: (l["umgebung"], l["erstellt"], int(l["lauf_nummer"] or 0)))


def rollbacks(release_prs):
    """Release-PRs, die eine App auf eine tiefere Version setzen, mit dem PR, den sie zurücknehmen."""
    letzte = {}
    gefunden = []
    for pr in sorted(release_prs, key=lambda p: p["gemergt"]):
        vorher = letzte.get(pr["app"])
        if vorher and version(pr["version"]) < version(vorher["version"]):
            gefunden.append((pr, vorher))
        letzte[pr["app"]] = pr
    return gefunden


def change_failure(daten, stand, von=None):
    """Eine Zeile pro Deployment, mit Fehlerkennzeichen und Time to Restore pro Fall."""
    laeufe = deployments(daten["workflow_laeufe"])
    zeilen = []
    for lauf in laeufe:
        ok = lauf["ergebnis"] == "success"
        zeilen.append({
            "umgebung": lauf["umgebung"],
            "produktion": "ja" if lauf["umgebung"] == PRODUKTION else "nein",
            "lauf_nummer": lauf["lauf_nummer"],
            "lauf_id": lauf["lauf_id"],
            "commit": lauf["commit"],
            "erstellt": lauf["erstellt"],
            "ende": lauf["aktualisiert"],
            "ergebnis": lauf["ergebnis"],
            "fehlgeschlagen": "nein" if ok else "ja",
            "grund": "" if ok else f"Deploy-Lauf {lauf['ergebnis']}",
            "fall": "",
            "wiederhergestellt": "",
            "time_to_restore_min": "",
            "url": lauf["url"],
        })

    # Rollbacks: Das Deployment des zurückgenommenen Release-PRs war fehlerhaft, behoben ist es mit
    # dem Deployment des Rollback-PRs. Geplante Tests zählen nicht.
    for rollback, zurueckgenommen in rollbacks(daten["release_prs"]):
        if rollback["nummer"] in ROLLBACK_TESTS:
            continue
        for zeile in zeilen:
            if zeile["commit"] == zurueckgenommen["merge_commit"] and zeile["fehlgeschlagen"] == "nein":
                zeile["fehlgeschlagen"] = "ja"
                zeile["grund"] = f"Rollback mit infra#{rollback['nummer']}"
                behoben = next((z for z in zeilen if z["umgebung"] == zeile["umgebung"]
                                and z["commit"] == rollback["merge_commit"]
                                and z["ergebnis"] == "success"), None)
                zeile["fall"] = f"{zeile['umgebung']}#{zeile['lauf_nummer']}"
                if behoben:
                    zeile["wiederhergestellt"] = behoben["ende"]
                    zeile["time_to_restore_min"] = minuten(zeit(zeile["ende"]), zeit(behoben["ende"]))
                else:
                    zeile["wiederhergestellt"] = "offen"

    # Rote Deploy-Läufe: Aufeinanderfolgende Fehlschläge in einer Umgebung sind ein Fall. Er beginnt
    # mit dem ersten roten Lauf und endet mit dem nächsten erfolgreichen Deployment.
    offener_fall = {}
    for zeile in zeilen:
        if not zeile["grund"].startswith("Deploy-Lauf"):
            if zeile["ergebnis"] == "success":
                fall = offener_fall.pop(zeile["umgebung"], None)
                if fall:
                    fall["wiederhergestellt"] = zeile["ende"]
                    fall["time_to_restore_min"] = minuten(zeit(fall["ende"]), zeit(zeile["ende"]))
            continue
        fall = offener_fall.setdefault(zeile["umgebung"], zeile)
        zeile["fall"] = f"{fall['umgebung']}#{fall['lauf_nummer']}"
    for fall in offener_fall.values():
        fall["wiederhergestellt"] = "offen"
    return zeilen


def kennwerte(dauern):
    if not dauern:
        return {"ttr_median_min": "", "ttr_min_min": "", "ttr_max_min": ""}
    return {
        "ttr_median_min": round(statistics.median(dauern), 1),
        "ttr_min_min": min(dauern),
        "ttr_max_min": max(dauern),
    }


def hinweis(faelle, behoben):
    if faelle == 0:
        return "keine Fälle"
    if behoben == 0:
        return "noch kein Fall behoben"
    if behoben < MIN_FAELLE:
        return f"zu wenig Daten (weniger als {MIN_FAELLE} behobene Fälle)"
    return ""


def stabilitaet(daten, stand, von=None):
    """Zusammenfassung pro Umgebung und für Incidents."""
    zeilen = change_failure(daten, stand)
    ergebnis = []
    for umgebung in sorted({z["umgebung"] for z in zeilen}, key=lambda u: (u != PRODUKTION, u)):
        eigene = [z for z in zeilen if z["umgebung"] == umgebung]
        fehler = [z for z in eigene if z["fehlgeschlagen"] == "ja"]
        faelle = [z for z in eigene if z["wiederhergestellt"]]
        behoben = [z["time_to_restore_min"] for z in faelle if z["wiederhergestellt"] != "offen"]
        offen = [minuten(zeit(z["ende"]), stand) for z in faelle if z["wiederhergestellt"] == "offen"]
        ergebnis.append({
            "bereich": umgebung,
            "produktion": "ja" if umgebung == PRODUKTION else "nein",
            "deployments": len(eigene),
            "fehlgeschlagen": len(fehler),
            "change_failure_rate_pct": round(100 * len(fehler) / len(eigene), 1),
            "faelle": len(faelle),
            "faelle_behoben": len(behoben),
            **kennwerte(behoben),
            "faelle_offen": len(offen),
            "offen_laengster_min": max(offen) if offen else "",
            "hinweis": hinweis(len(faelle), len(behoben)),
        })

    incidents = daten["incidents"]
    behoben = [minuten(zeit(i["erstellt"]), zeit(i["geschlossen"])) for i in incidents if i["geschlossen"]]
    offen = [minuten(zeit(i["erstellt"]), stand) for i in incidents if not i["geschlossen"]]
    ergebnis.append({
        "bereich": "incidents",
        "produktion": "",
        "deployments": "",
        "fehlgeschlagen": "",
        "change_failure_rate_pct": "",
        "faelle": len(incidents),
        "faelle_behoben": len(behoben),
        **kennwerte(behoben),
        "faelle_offen": len(offen),
        "offen_laengster_min": max(offen) if offen else "",
        "hinweis": hinweis(len(incidents), len(behoben)),
    })
    return ergebnis
