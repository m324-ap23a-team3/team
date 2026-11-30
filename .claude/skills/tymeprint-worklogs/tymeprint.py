#!/usr/bin/env python3
"""TymePrint worklog CLI (Python 3.9+, stdlib only). Uses the same API as the tymeprint.com web app.

Auth: email code login -> short-lived JWT (15 min) + httpOnly refresh cookie (~7 days).
Each user's session is stored in ~/.tymeprint/ (override with TYMEPRINT_HOME) — never commit it.

Usage:
  tymeprint.py status                             # exit 0 = logged in, 2 = login needed
  tymeprint.py login --email you@example.com      # sends a code by email
  tymeprint.py verify --code 123456               # finishes login, saves session
  tymeprint.py set-token <jwt>                    # fallback: token from browser localStorage (15 min)
  tymeprint.py logout
  tymeprint.py projects | tasks
  tymeprint.py list --from 2026-11-01 --to 2026-11-30   (dates inclusive)
  tymeprint.py log entries.json [--dry-run]       # book entries (format: see SKILL.md)
  tymeprint.py delete <id>

Env: TYMEPRINT_TZ (IANA zone for entry times, default Europe/Zurich), TYMEPRINT_TOKEN, TYMEPRINT_HOME.
"""
import argparse, base64, datetime as dt, http.cookiejar, json, os, sys, urllib.error, urllib.request

API = "https://api.tymeprint.com"
DIR = os.environ.get("TYMEPRINT_HOME") or os.path.join(os.path.expanduser("~"), ".tymeprint")
SESSION = os.path.join(DIR, "session.json")
COOKIES = os.path.join(DIR, "cookies.txt")
TZ = os.environ.get("TYMEPRINT_TZ", "Europe/Zurich")
NEED_LOGIN = 2

os.makedirs(DIR, exist_ok=True)
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass


def next_day(d):  # API's `to` is exclusive; CLI dates are inclusive
    return (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()


jar = http.cookiejar.MozillaCookieJar(COOKIES)
if os.path.exists(COOKIES):
    jar.load(ignore_discard=True, ignore_expires=True)
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def load_session():
    if os.path.exists(SESSION):
        with open(SESSION, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_session(s):
    with open(SESSION, "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)
    jar.save(ignore_discard=True, ignore_expires=True)


def raw(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with opener.open(req) as r:
            txt = r.read().decode()
            return r.status, (json.loads(txt) if txt else None)
    except urllib.error.HTTPError as e:
        txt = e.read().decode(errors="replace")
        try:
            j = json.loads(txt)
            txt = j.get("error") or j.get("title") or j.get("message") or txt
        except Exception:
            pass
        return e.code, txt


def refresh(s):
    code, res = raw("POST", "/api/Public/auth/refresh", {})
    if code == 200 and isinstance(res, dict) and res.get("token"):
        s["token"] = res["token"]
        save_session(s)
        return True
    return False


def call(method, path, body=None):
    s = load_session()
    token = os.environ.get("TYMEPRINT_TOKEN") or s.get("token")
    code, res = raw(method, path, body, token)
    if code == 401 and refresh(s):
        code, res = raw(method, path, body, s["token"])
    if code == 401:
        hint = f" (last used email: {s['email']})" if s.get("email") else " (no email saved yet - ask the user for it)"
        print(f"LOGIN_NEEDED: not logged in or session expired{hint}. "
              "Run: login --email <email>, then verify --code <code from the email>", file=sys.stderr)
        sys.exit(NEED_LOGIN)
    if code >= 400:
        sys.exit(f"ERROR {code} on {method} {path}: {res}")
    return res


def to_utc(date, hhmm):
    """Local wall time (TYMEPRINT_TZ) -> UTC ISO string like the web app sends."""
    naive = dt.datetime.fromisoformat(f"{date}T{hhmm}")
    try:
        from zoneinfo import ZoneInfo
        aware = naive.replace(tzinfo=ZoneInfo(TZ))
    except Exception:  # no tzdata on Windows -> use system local time zone
        aware = naive.astimezone()
    return aware.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def to_local(iso):
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    try:
        from zoneinfo import ZoneInfo
        return t.astimezone(ZoneInfo(TZ))
    except Exception:
        return t.astimezone()


def resolve(name_or_id, items, kind):
    if isinstance(name_or_id, int) or str(name_or_id).isdigit():
        return int(name_or_id)
    n = str(name_or_id).strip().lower()
    hits = [i for i in items if i["name"].lower() == n] or [i for i in items if n in i["name"].lower()]
    if len(hits) != 1:
        sys.exit(f"ERROR: {kind} '{name_or_id}' matches {len(hits)} of: {[i['name'] for i in items]}")
    return hits[0]["id"]


def cmd_log(path, dry):
    with open(path, encoding="utf-8") as f:
        entries = json.load(f)
    projects, tasks = call("GET", "/api/Project/projects"), call("GET", "/api/Project/tasks")
    dates = sorted(e["date"] for e in entries)
    existing = call("GET", f"/api/Worklog?from={dates[0]}&to={next_day(dates[-1])}") or []
    plan = []
    for e in entries:
        pid = resolve(e["project"], projects, "project")
        tid = resolve(e["task"], tasks, "task")
        proj = next(p for p in projects if p["id"] == pid)
        if proj.get("taskIds") and tid not in proj["taskIds"]:
            sys.exit(f"ERROR: task {tid} not allowed for project '{proj['name']}' (allowed: {proj['taskIds']})")
        start, end = to_utc(e["date"], e["start"]), to_utc(e["date"], e["end"])
        if end <= start:
            sys.exit(f"ERROR: end <= start in {e}")
        dup = any(w["start"][:16] < end[:16] and (w.get("end") or "9")[:16] > start[:16] for w in existing)
        body = {"projectId": pid, "taskId": tid, "start": start, "end": end}
        if e.get("description"):
            body["description"] = e["description"]
        plan.append((e, body, dup))
    for e, body, dup in plan:
        flag = "SKIP (overlaps existing)" if dup else ("dry-run" if dry else "booking")
        print(f"{e['date']} {e['start']}-{e['end']}  {e['project']} / {e['task']}  {e.get('description') or ''}  -> {flag}")
        if not dup and not dry:
            res = call("POST", "/api/Worklog/log", body)
            print(f"   created id={res.get('id') if isinstance(res, dict) else res}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("login"); p.add_argument("--email", required=True)
    p = sp.add_parser("verify"); p.add_argument("--code", required=True); p.add_argument("--email")
    p = sp.add_parser("set-token"); p.add_argument("token")
    sp.add_parser("status", aliases=["whoami"]); sp.add_parser("logout")
    sp.add_parser("projects"); sp.add_parser("tasks")
    p = sp.add_parser("list"); p.add_argument("--from", dest="frm"); p.add_argument("--to")
    p = sp.add_parser("log"); p.add_argument("file"); p.add_argument("--dry-run", action="store_true")
    p = sp.add_parser("delete"); p.add_argument("id", type=int)
    a = ap.parse_args()
    s = load_session()

    if a.cmd == "login":
        code, res = raw("POST", "/api/Public/auth/request-code", {"email": a.email, "timeZone": TZ})
        if code >= 400:
            sys.exit(f"ERROR {code}: {res}")
        s["email"] = a.email; save_session(s)
        print(f"Code sent to {a.email}. Next: tymeprint.py verify --code <code>")
    elif a.cmd == "verify":
        email = a.email or s.get("email") or sys.exit("ERROR: --email needed")
        code, res = raw("POST", "/api/Public/auth/verify-code", {"email": email, "code": a.code, "timeZone": TZ})
        if code >= 400 or not isinstance(res, dict) or not res.get("token"):
            sys.exit(f"ERROR {code}: {res}")
        s.update(email=email, token=res["token"]); save_session(s)
        print("Logged in; session saved (refresh cookie: " + ("yes" if len(jar) else "NO - re-login needed after 15 min") + ").")
    elif a.cmd == "set-token":
        s["token"] = a.token; save_session(s); print("Token saved (valid ~15 min, no refresh).")
    elif a.cmd == "logout":
        raw("POST", "/api/Public/auth/logout", {})
        for f in (SESSION, COOKIES):
            if os.path.exists(f):
                os.remove(f)
        print("Logged out; local session removed.")
    elif a.cmd in ("status", "whoami"):
        if not (os.environ.get("TYMEPRINT_TOKEN") or s.get("token")):
            hint = f" (last used email: {s['email']})" if s.get("email") else " (no email saved yet - ask the user for it)"
            print(f"LOGIN_NEEDED: no session{hint}", file=sys.stderr)
            sys.exit(NEED_LOGIN)
        n = len(call("GET", "/api/Project/projects"))  # refreshes the token if needed
        s = load_session()
        t = os.environ.get("TYMEPRINT_TOKEN") or s.get("token")
        pl = json.loads(base64.urlsafe_b64decode(t.split(".")[1] + "=="))
        rc = [c for c in jar if c.name == "refreshToken"]
        print(f"OK: {pl.get('unique_name')}, {n} projects; token expires {dt.datetime.fromtimestamp(pl['exp'])}"
              + (f"; refresh cookie expires {dt.datetime.fromtimestamp(rc[0].expires)}" if rc and rc[0].expires else ""))
    elif a.cmd in ("projects", "tasks"):
        print(json.dumps(call("GET", f"/api/Project/{a.cmd}"), indent=2, ensure_ascii=False))
    elif a.cmd == "list":
        q = "&".join(f"{k}={v}" for k, v in (("from", a.frm), ("to", a.to and next_day(a.to))) if v)
        for w in call("GET", "/api/Worklog" + (f"?{q}" if q else "")) or []:
            st = to_local(w["start"]); en = to_local(w["end"]) if w.get("end") else None
            print(f"#{w['id']}  {st:%Y-%m-%d %a} {st:%H:%M}-{en:%H:%M}" if en else f"#{w['id']}  {st:%Y-%m-%d %H:%M}-(running)",
                  f" {w['projectName']} / {w['taskName']}  {w.get('durationMinutes')}min  {w.get('description') or ''}")
    elif a.cmd == "log":
        cmd_log(a.file, a.dry_run)
    elif a.cmd == "delete":
        call("DELETE", f"/api/Worklog/{a.id}"); print(f"deleted {a.id}")


if __name__ == "__main__":
    main()
