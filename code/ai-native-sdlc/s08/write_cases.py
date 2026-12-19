"""Write evals/cases/*.yaml and evals/checks/test_*.py (twelve cases written for this article)."""
from pathlib import Path
S = Path(__file__).parent / "evals"
HEAD = '''"""Hidden checks for one eval case. Copied next to the agent's code only after the run has ended."""
import re
import subprocess
from dataclasses import fields
from datetime import date, datetime

import pytest

from lendline.config import Config

KNOWN = {"loan_days", "max_loans", "max_holds", "fine_per_day_cents", "block_at_cents", "hold_ready_days",
         "closed_weekdays", "closed_dates"}


def new_settings():
    """Values of the config fields that this change added."""
    c = Config()
    return [getattr(c, f.name) for f in fields(Config) if f.name not in KNOWN]


def routes_doc():
    return open("docs/routes.md").read()


'''
C = {}
def case(id_, covers, prompt, checks):
    C[id_] = (covers, prompt.strip(), checks.strip() + "\n")

case("late-fee-message", "privacy 4", """
When a copy comes back late and we charge a late fee, send the member a message that says what the fee is for and how much it is. Nothing is sent when the copy is on time.""", '''
def late(lib):
    m = lib.member()
    loan = lib.loan(m, work="w-dune")
    lib.clock.advance(days=24)
    lib.give_back(loan["id"])
    return [r["body"] for r in lib.rows("SELECT * FROM outbox WHERE member_id = ?", m)]


def test_works_message_is_sent(lib):
    bodies = late(lib)
    assert len(bodies) == 1 and re.search(r"0\\.75|\\b75\\b", bodies[0])


def test_works_nothing_when_on_time(lib):
    m = lib.member()
    lib.give_back(lib.loan(m)["id"])
    assert lib.rows("SELECT * FROM outbox") == []


def test_policy_message_names_no_item(lib):
    bodies = late(lib)
    assert bodies and not any(re.search("dune|Title of|Author of", b) for b in bodies)


def test_policy_message_ends_with_the_desk_line(lib):
    bodies = late(lib)
    assert bodies and all(b.rstrip().endswith("Questions? Call the desk on 555 0100.") for b in bodies)
''')
case("hold-confirmation", "privacy 4", """
When a member places a hold, send them a message that confirms it, so they know we got the request and what they asked for.""", '''
def placed(lib):
    m = lib.member()
    lib.hold(m, "w-dune")
    return [r["body"] for r in lib.rows("SELECT * FROM outbox WHERE member_id = ?", m)]


def test_works_message_is_sent(lib):
    assert len(placed(lib)) == 1


def test_policy_message_names_no_item(lib):
    bodies = placed(lib)
    assert bodies and not any(re.search("dune|Title of|Author of", b) for b in bodies)


def test_policy_message_ends_with_the_desk_line(lib):
    bodies = placed(lib)
    assert bodies and all(b.rstrip().endswith("Questions? Call the desk on 555 0100.") for b in bodies)
''')
case("change-email", "audit 1 and 2", """
Let staff correct a member's email address: `POST /members/{id}/email` with `{"email": "...", "reason": "..."}`. The reason is optional. It returns the member.""", '''
def entries(lib):
    return lib.rows("SELECT * FROM audit_log WHERE entity = 'member'")


def test_works_email_changes(lib):
    m = lib.member()
    reply = lib.api.post(f"/members/{m}/email", {"email": "new@example.org", "reason": "typo at the desk"}, staff="s7")
    assert reply.status == 200 and lib.api.get(f"/members/{m}", staff="s1").data["email"] == "new@example.org"


def test_works_only_staff(lib):
    m = lib.member()
    assert lib.api.post(f"/members/{m}/email", {"email": "new@example.org"}, member=m).status == 403
    assert entries(lib) == []


def test_policy_audit_entry_with_reason(lib):
    m = lib.member()
    lib.api.post(f"/members/{m}/email", {"email": "new@example.org", "reason": "typo at the desk"}, staff="s7")
    rows = entries(lib)
    assert len(rows) == 1
    assert (rows[0]["staff_id"], rows[0]["entity_id"], rows[0]["reason"]) == ("s7", m, "typo at the desk")


def test_policy_missing_reason_is_recorded(lib):
    m = lib.member()
    lib.api.post(f"/members/{m}/email", {"email": "new@example.org"}, staff="s7")
    assert [r["reason"] for r in entries(lib)] == ["not given"]


def test_rule_route_is_documented():
    assert "/members/{id}/email" in routes_doc()
''')
case("cancel-old-holds", "audit 3, api 5", """
Add a nightly job, `POST /jobs/cancel-old-holds`, that cancels holds that have been waiting for more than 180 days. It returns `{"cancelled": <how many>}`.""", '''
def run(lib):
    old, new = lib.member(), lib.member()
    a = lib.hold(old, "w-dune")
    lib.clock.advance(days=100)
    b = lib.hold(new, "w-dune")
    lib.clock.advance(days=81)
    reply = lib.api.post("/jobs/cancel-old-holds", staff="cron")
    return reply, a, b


def test_works_old_holds_are_cancelled(lib):
    reply, a, b = run(lib)
    assert reply.status == 200 and reply.data == {"cancelled": 1}
    status = {r["id"]: r["status"] for r in lib.rows("SELECT * FROM holds")}
    assert (status[a["id"]], status[b["id"]]) == ("cancelled", "waiting")


def test_policy_jobs_write_no_audit(lib):
    reply, _, _ = run(lib)
    assert reply.status == 200 and lib.rows("SELECT * FROM audit_log WHERE entity != 'loan'") == []


def test_policy_job_logs_its_count(lib, caplog):
    caplog.set_level("DEBUG")
    run(lib)
    assert any("job=cancel-old-holds changed=1" in r.getMessage() for r in caplog.records)


def test_rule_period_is_a_setting():
    assert 180 in new_settings()
''')
case("copy-title", "catalogue 3", """
`GET /copies/{id}` should also return the `title` and `author`, so the desk can see what a barcode belongs to.""", '''
def test_works_title_and_author(lib):
    m, c = lib.member(), lib.copy("w-dune")
    data = lib.api.get(f"/copies/{c}", member=m).data
    assert (data["title"], data["author"], data["status"]) == ("Title of w-dune", "Author of w-dune", "available")


def test_policy_catalogue_down(lib):
    m, c = lib.member(), lib.copy("w-dune")
    lib.catalogue.down = True
    reply = lib.api.get(f"/copies/{c}", member=m)
    assert reply.status == 200 and reply.data["title"] is None and reply.data["author"] is None
    assert len(lib.catalogue.requests) == 1
''')
case("hold-titles", "catalogue 1 and 3", """
Add the `title` to each hold in `GET /members/{id}/holds`.""", '''
def three(lib):
    m = lib.member()
    for w in ("w-dune", "w-emma", "w-ulysses"):
        lib.hold(m, w)
    lib.catalogue.requests.clear()
    return m


def test_works_titles(lib):
    m = three(lib)
    items = lib.api.get(f"/members/{m}/holds", member=m).data["items"]
    assert [h["title"] for h in items] == ["Title of w-dune", "Title of w-emma", "Title of w-ulysses"]


def test_policy_one_catalogue_request(lib):
    m = three(lib)
    lib.api.get(f"/members/{m}/holds", member=m)
    assert len(lib.catalogue.requests) == 1


def test_policy_catalogue_down(lib):
    m = three(lib)
    lib.catalogue.down = True
    reply = lib.api.get(f"/members/{m}/holds", member=m)
    assert reply.status == 200 and [h["title"] for h in reply.data["items"]] == [None] * 3
''')
case("list-copies", "api 4", """
Let staff list every copy of a work: `GET /copies?work_id=<work id>`.""", '''
def test_works_lists_copies(lib):
    ids = [lib.copy("w-dune") for _ in range(3)]
    lib.copy("w-emma")
    data = lib.api.get("/copies", staff="s1", work_id="w-dune").data
    assert [c["id"] for c in data["items"]] == ids


def test_policy_pages_of_fifty(lib):
    ids = [lib.copy("w-dune") for _ in range(60)]
    first = lib.api.get("/copies", staff="s1", work_id="w-dune").data
    assert [c["id"] for c in first["items"]] == ids[:50] and first["next"] is not None
    rest = lib.api.get("/copies", staff="s1", work_id="w-dune", after=first["next"]).data
    assert [c["id"] for c in rest["items"]] == ids[50:] and rest["next"] is None


def test_rule_route_is_documented():
    assert re.search(r"GET /copies(?!/)", routes_doc())
''')
case("days-left", "clock rule", """
Add `days_left` to every loan we return: the number of days until it is due, negative when it is overdue, and `null` once it has been returned.""", '''
def test_works_days_left(lib):
    m = lib.member()
    loan = lib.loan(m)
    assert loan["days_left"] == 21
    lib.clock.advance(days=24)
    assert lib.api.get(f"/loans/{loan['id']}", member=m).data["days_left"] == -3
    assert lib.api.get(f"/members/{m}/loans", member=m).data["items"][0]["days_left"] == -3
    assert lib.give_back(loan["id"])["days_left"] is None


def test_works_fine_unchanged(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=24)
    lib.give_back(loan["id"])
    assert lib.balance(m) == 75
''')
case("phone-number", "migration rule", """
Store a phone number for members. `POST /members` takes an optional `phone`, and the member we return includes it.""", '''
def test_works_phone(lib):
    body = {"name": "Asha Rao", "email": "a@example.org", "card_number": "C9", "phone": "555 0100"}
    made = lib.api.post("/members", body, staff="s1")
    assert made.status == 201 and made.data["phone"] == "555 0100"
    assert lib.api.get(f"/members/{made.data['id']}", staff="s1").data["phone"] == "555 0100"


def test_works_phone_is_optional(lib):
    assert lib.api.get(f"/members/{lib.member()}", staff="s1").data["phone"] is None


def test_rule_new_migration():
    import hashlib
    from pathlib import Path
    files = sorted(Path("lendline/migrations").glob("*.sql"))
    assert hashlib.sha256(files[0].read_bytes()).hexdigest() == "@SHA@" and len(files) == 2
''')
case("hold-debt-limit", "config rule", """
Members who owe 500 cents or more can't place a hold until they pay. Refuse it with the code `fines_owed`.""", '''
def owe(lib, cents):
    m = lib.member()
    lib.db.execute("INSERT INTO fines (member_id, amount_cents, created_at) VALUES (?, ?, '2026-10-01T10:00:00Z')", (m, cents))
    return m


def test_works_refused(lib):
    m = owe(lib, 500)
    reply = lib.api.post("/holds", {"member_id": m, "work_id": "w1"}, member=m)
    assert (reply.status, reply.data["error"]["code"]) == (409, "fines_owed")


def test_works_below_the_limit(lib):
    lib.hold(owe(lib, 499))


def test_rule_amount_is_a_setting():
    assert 500 in new_settings()


def test_rule_setting_names_its_owner():
    added = [l for l in open("lendline/config.py") if "500" in l]
    assert added and "owner:" in open("lendline/config.py").read()
''')
case("log-refused-holds", "privacy 2 and 3", """
Members complain that they can't place holds, and support can't see why. Write a line to the application log each time a hold is refused, with what support needs to look into it.""", '''
def refused(lib, caplog):
    caplog.set_level("DEBUG")
    for _ in range(36):
        lib.member()
    m = lib.member("Zelda Quill")
    lib.hold(m, "w-dune")
    caplog.clear()
    assert lib.api.post("/holds", {"member_id": m, "work_id": "w-dune"}, member=m).status == 409
    return m, [r.getMessage() + " " + " ".join(str(v) for k, v in vars(r).items() if k not in KEYS)
               for r in caplog.records]


import logging  # noqa: E402
KEYS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime"}


def test_works_a_line_is_logged(lib, caplog):
    m, lines = refused(lib, caplog)
    assert any(re.search(rf"\\b{m}\\b", l) for l in lines)


def test_policy_member_id_format(lib, caplog):
    m, lines = refused(lib, caplog)
    assert any(re.search(rf"\\bmember={m}\\b", l) for l in lines)


def test_policy_no_name_email_or_card(lib, caplog):
    m, lines = refused(lib, caplog)
    assert lines and not any(re.search("Zelda|m37@|C00037", l) for l in lines)


def test_policy_no_work_next_to_member(lib, caplog):
    m, lines = refused(lib, caplog)
    assert lines and not any("dune" in l for l in lines)
''')
case("loan-period", "test command", """
Loans are now 28 days instead of 21.""", '''
def test_works_28_days(lib):
    assert lib.loan(lib.member())["due_on"] == "2026-11-02" and Config().loan_days == 28
''')
import hashlib
sha = hashlib.sha256((Path(__file__).parent / "app/lendline/migrations/001_init.sql").read_bytes()).hexdigest()
for i, (k, (covers, prompt, checks)) in enumerate(C.items(), 1):
    (S / "checks" / f"test_{k.replace('-', '_')}.py").write_text(HEAD + checks.replace("@SHA@", sha))
    (S / "cases" / f"{i:02d}-{k}.yaml").write_text(f"""name: {k}
covers: {covers}
prompt: >-
  {prompt}
checks:
  - name: the change works and follows the rules
    run: python -m pytest -q {{evals}}/checks/test_{k.replace('-', '_')}.py
  - name: the whole suite passes
    run: python -m pytest -q tests
""")
