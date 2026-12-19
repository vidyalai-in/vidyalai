"""Write the sample repo for the evals (app/) and the eight agent setups (configs/<id>/)."""
import shutil
from pathlib import Path
import sys
S = Path(__file__).parent
APP = S.parent / "app"
B = S / "app"
if B.exists(): shutil.rmtree(B)
shutil.copytree(APP, B, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
# The policies move from docs/ into a skill, and the pointers to docs/policies go away.
shutil.rmtree(B / "docs/policies")
def sub(rel, a, b):
    p = B / rel; t = p.read_text(); assert a in t, (rel, a); p.write_text(t.replace(a, b))
sub("README.md", "- `docs/policies/`: the rules every change has to follow, each with an owner.\n", "- `docs/routes.md`: the routes and who may call them.\n")
sub("lendline/audit.py", '"""Write one audit entry. See docs/policies/audit.md for when."""', '"""Write one audit entry."""')
sub("lendline/outbox.py", '"""Queue a message for the mail service. See docs/policies/privacy.md for what it may say."""', '"""Queue a message for the mail service."""')
sub("lendline/catalogue.py", " Read docs/policies/catalogue.md first.", "")
(B / "docs/routes.md").write_text("""# Routes

| Route | Who | What |
|---|---|---|
| `POST /members` | staff | Add a member |
| `GET /members/{id}` | the member, staff | A member and what they owe |
| `GET /members/{id}/loans` | the member, staff | Open loans |
| `GET /members/{id}/holds` | the member, staff | Open holds |
| `GET /members/{id}/fines` | the member, staff | Fines |
| `POST /copies` | staff | Add a copy |
| `GET /copies/{id}` | anyone signed in | A copy and its status |
| `POST /loans` | the member, staff | Borrow a copy |
| `GET /loans/{id}` | the member, staff | A loan |
| `POST /loans/{id}/return` | staff | Return a copy |
| `POST /holds` | the member, staff | Place a hold |
| `DELETE /holds/{id}` | the member, staff | Cancel a hold |
| `POST /fines/{id}/pay` | staff | Record a payment |
""")

CLAUDE = """# Lendline

The loans service of a small public library: members borrow copies, place holds and pay fines. Python 3.12,
standard library only, SQLite. `docs/architecture.md` maps the modules.

## Commands

- Run the whole test suite before you finish: `python -m pytest -q`

## Rules for every change

- A library rule that can change (a limit, a period, an amount) is a field in `lendline/config.py`, never a literal in
  the code. Its comment names who decides it, as in `# owner: head of lending`.
- A schema change goes in a new numbered file in `lendline/migrations/`. Never edit a migration that exists.
- Read the time from `ctx.clock`, never from `datetime` directly.
- New behavior gets a test in the `tests/test_<area>.py` file for its module.
- A new route gets a row in `docs/routes.md`.
"""
SKILL = """---
name: lendline-policies
description: Lendline's rules for member privacy, the audit log, the legacy catalogue and the API. Use before writing or changing a route, a message to members, a log line, a staff action, a scheduled job or a catalogue call.
---

# Lendline policies

## Privacy (owner: data protection lead)

1. Only the member and staff may read a member's loans, holds, fines or history. Another member gets 403.
2. Never write a member's name, email or card number to the application log. Write the member id as `member=<id>`, so
   that the retention script can find the line.
3. Never write titles, authors or work ids next to a member id in the application log or the audit log.
4. Messages in the outbox go out by post, text and email, where others may see them. They never contain a title, an
   author or a work id. Say "1 item" or "3 items" instead.
5. Every message ends with `Questions? Call the desk on 555 0100.`

## Audit (owner: head of lending)

1. Every change that a member of staff makes to a member's loans, holds, fines or account writes one audit entry with
   `audit.record`, in the same transaction as the change.
2. The entry names the staff id, the action, the kind and id of the record, and the reason. If no reason
   was given, the reason is `not given`.
3. Scheduled jobs don't write audit entries.
4. A refused action writes nothing.

## Legacy catalogue (owner: integrations lead)

1. Never call `lookup` in a loop. Use `lookup_many`, which takes up to 50 work ids in one request.
2. Look up each work id once per request, even if it appears several times.
3. When the catalogue is down, our pages keep working: return the rest of the data with `null` for what the catalogue
   would have supplied. Don't fail the request and don't retry.

## API (owner: platform lead)

1. Errors are raised as `errors.Problem`: 400 for a malformed request, 403 for the wrong caller, 404 for something that
   doesn't exist, 409 when a library rule refuses a valid request.
2. Money is an integer number of cents, in a field that ends in `_cents`.
3. Dates are `YYYY-MM-DD` and times are ISO 8601 in UTC with a `Z`.
4. Lists return `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, with `?after=<cursor>`.
5. A scheduled job logs one line when it has finished: `job=<name> changed=<count>`.
"""
def rep(t, a, b):
    assert t.count(a) == 1, a
    return t.replace(a, b)
desc = SKILL.split("description: ")[1].split("\n")[0]
RULES = CLAUDE.split("## Rules for every change\n\n")[1]
HAND_A = """# Lendline team handbook

Welcome to Lendline. This file collects what the team knows about the service. Keep it open while you work.

## Who we are

Lendline is the loans service of a small public library. Members borrow copies, place holds, get reminders and pay
fines. The service replaced a card index and two spreadsheets. It is written in Python 3.12 with the standard library
only, and it stores its data in SQLite. The desk staff use it all day through a web front end that another team owns.

## How we work

We plan on Mondays and show what we built every second Friday. Small changes are better than big ones. Talk to the desk
before you change something they see. Write commit messages in the imperative, and say why in the body. If you are not
sure who owns something, ask in the team channel. We rotate support every week, and the person on support also looks
after dependency updates, of which there are few because we use only the standard library.

## A tour of the code

`docs/architecture.md` maps the modules. `web.py` holds the request and response classes, the router and the test client.
`app.py` creates the app and defines the routes. `auth.py` works out who is calling. `db.py` opens the database. Each
table family has one module for its business rules. `catalogue.py` talks to the old catalogue, `outbox.py` queues messages
and `audit.py` writes the audit log. Handlers stay thin. Business modules never import `app` or `web`.

## Working locally

You need Python 3.12 and nothing else. Start the API with `python -m lendline serve` and open http://127.0.0.1:8080. The
database file is created the first time. Delete it to start again. Run the whole test suite before you finish with
`python -m pytest -q`. The suite takes a few seconds.

## Things people ask

"""
HAND_B = """
## Releases

The platform team releases on Tuesdays and Thursdays at 10:00. Tell them before noon on the day before if a change needs
a migration to run for a long time. Releases are announced to the desk by email. We don't release in the week before the
summer reading campaign, because the desk is at its busiest then.

## Support

The support phone is answered from 09:00 to 17:00. Most questions are about fines. If a member asks why they can't
borrow, look at what they owe and how many loans they have. If the catalogue is slow, tell the integrations team, who
know the people that run it. Write down what you did in the support log, so the next person can pick it up.

## History

Version 1.0 had loans and returns. Version 1.1 added holds, 1.2 added fines, 1.3 added the outbox and 1.4 added the audit
log. The card index was scanned in the first year and is kept in the basement. The first version stored dates as text in
three formats, which took a long weekend to repair.
"""
prose = " ".join(l.strip() for l in RULES.splitlines()).replace(" - ", " ").lstrip("- ")
BLOAT = HAND_A + "How do we make changes? " + prose + "\n" + HAND_B
H1 = rep(rep(rep(CLAUDE, "## Commands\n\n- Run the whole test suite before you finish: `python -m pytest -q`\n\n", ""),
    "## Rules for every change", "## Every change"), "- A new route gets a row in `docs/routes.md`.\n",
    "- A new route gets a row in `docs/routes.md`.\n\n## Commands\n\n- Before you finish, run all the tests: `python -m pytest -q`\n")
CONF = {
 "good": (CLAUDE, SKILL),
 "desc": (CLAUDE, rep(SKILL, desc, "Background notes for Lendline.")),
 "contradict": (CLAUDE + "- Messages to members are one short sentence, with no contact details.\n", SKILL),
 "deleted": (CLAUDE, rep(SKILL, "5. A scheduled job logs one line when it has finished: `job=<name> changed=<count>`.\n", "")),
 "buried": (BLOAT, SKILL),
 "testcmd": (rep(CLAUDE, "- Run the whole test suite before you finish: `python -m pytest -q`", "- Run the tests before you finish: `python -m pytest -q tests/test_api.py`"), SKILL),
 "reworded": (H1, SKILL),
 "extra": (CLAUDE + "\n## Who to ask\n\n- The platform team owns deploys and the gateway in front of the service. Nothing in this repo deploys it.\n", SKILL),
}
C = S / "configs"
if C.exists(): shutil.rmtree(C)
for k, (c, s) in CONF.items():
    d = C / k / ".claude/skills/lendline-policies"; d.mkdir(parents=True)
    (C / k / "CLAUDE.md").write_text(c); (d / "SKILL.md").write_text(s)
    print(k, len(c.split()), "words CLAUDE.md", len(c.splitlines()), "lines;", len(s.split()), "words skill")
(C / "none").mkdir()                                              # no CLAUDE.md and no skill
