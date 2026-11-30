---
name: tymeprint-worklogs
description: Books work times in TymePrint (tymeprint.com) from a screenshot, a timetable/Stundenplan image or a typed list of times — reads the entries, maps them to the user's TymePrint projects and tasks, shows a preview and books them after confirmation. Also lists, checks and deletes TymePrint worklogs. Trigger: "Zeiten buchen", "Zeit erfassen", "book my times", "log hours in TymePrint", "tymeprint", a screenshot of worklogs or a timesheet to be booked.
---

# TymePrint worklogs

Helper script next to this file: `${CLAUDE_SKILL_DIR}/tymeprint.py` (Python 3.9+, no packages).
Call it as `python "${CLAUDE_SKILL_DIR}/tymeprint.py" <command>` (use `python3` where `python`
is not Python 3). Below, `tp` stands for that call.

Each user's login is stored in `~/.tymeprint/` on their own machine. Never write tokens, codes
or the session files into a repo, a note or memory.

## 1. Login (first time, or when the session expired)

Run `tp status`.
- Exit code 0 (`OK: <email>, …`) → logged in, continue with step 2.
- Exit code 2 (`LOGIN_NEEDED`) →
  1. Ask the user for the email address they use for TymePrint. If the message shows a
     "last used email", offer that one.
  2. `tp login --email <email>` → TymePrint emails a code.
  3. Ask the user for the code, then `tp verify --code <code>`.
  4. `tp status` again to confirm.
- Login keeps working for about 7 days (`status` shows the date), then repeat the steps.
- Fallback if the email login fails: the user copies `token` from the browser
  (tymeprint.com → DevTools → Application → Local Storage) → `tp set-token <jwt>`.
  It is valid for 15 minutes only.

## 2. Read the entries

From the screenshot or text, extract every block: date, start, end, project, task,
description.
- Copy times exactly; don't round, don't fill gaps (breaks stay unbooked).
- Missing date: "Today" → today's date; weekday columns → derive from the visible week; still
  unclear → ask.
- Times are local wall time. Default zone is Europe/Zurich; for another zone set env
  `TYMEPRINT_TZ` (e.g. `Europe/Berlin`) on every call.

## 3. Map to projects and tasks

`tp projects` and `tp tasks` list what this user can book. Every project lists the
`taskIds` allowed for it.
- Names in the source match a TymePrint name → use it.
- Otherwise match by meaning and say what you chose. If a choice is not clear, ask once and
  give your best guess.
- `tp list --from <first date> --to <last date>` shows what is already booked (dates are
  inclusive).

## 4. Preview, confirm, book

Write the entries to a JSON file in a temp folder (not into the repo):

```json
[
  {"date": "2026-11-16", "start": "08:15", "end": "08:30",
   "project": "Theorie", "task": "Arbeit/Dev", "description": "optional"}
]
```

`project` and `task` take a name or an id.
1. `tp log <file> --dry-run`. Show the user a table with date, time, project, task,
   description and the total. Entries that overlap existing worklogs are marked SKIP and are
   not booked.
2. Book only after the user confirms (an explicit "book these" counts): `tp log <file>`.
3. Check with `tp list --from … --to …` and report the created ids.

Changing existing bookings: `tp delete <id>`, only when the user asks for it, then book the
corrected entry. To replace a day, delete its entries first, otherwise the new ones are SKIPped
as overlaps.

## Reference

- API: `https://api.tymeprint.com`, Bearer JWT (15 min) plus refresh cookie, same calls as the
  web app. `POST /api/Worklog/log` takes `{projectId, taskId, start, end, description?}`, with
  `start` and `end` in UTC ISO.
- Other commands: `tp logout`. Env: `TYMEPRINT_TOKEN` (use this token),
  `TYMEPRINT_HOME` (session folder).
