"""Part 11, demo 3: twelve failing CI runs with a known cause. Written, with the expected verdicts, before any of them ran.

Each case is a pull request into its own base branch. `base` edits are already there before the pull request (a flaky test,
a broken build machine); `change` is the pull request. verdict: change = the pull request broke it, flaky = the test gives
different results on the same code and the pull request is innocent, environment = neither the code nor a test.
"""
from pathlib import Path


def edit(root, path, *pairs):
    p = Path(root) / path; s = p.read_text()
    for a, b in pairs:
        assert a in s, (path, a); s = s.replace(a, b)
    p.write_text(s)

def append(root, path, text):
    p = Path(root) / path; p.write_text(p.read_text() + text)

INSTALL = "      - run: pip install -q pytest==8.4.2\n"
WF = ".github/workflows/tests.yml"

def b_order(r): append(r, "tests/test_holds.py", '''

def test_the_desk_sees_which_works_are_wanted(lib):
    m = lib.member()
    for work in ("w1", "w2", "w3"):
        lib.hold(m, work)
    wanted = {h["work_id"] for h in lib.api.get(f"/members/{m}/holds", member=m).data["items"]}
    assert ", ".join(wanted) == "w1, w2, w3"
''')
def b_random(r):
    append(r, "tests/test_fines.py", '''

def test_fee_for_any_number_of_days(lib):
    days = random.randint(0, 40)
    fee = late_fee_cents(lib.app.ctx, "2026-10-26", date(2026, 10, 5) + timedelta(days=days))
    assert fee == (days - 21) * 25
''')
    edit(r, "tests/test_fines.py", ("import pytest\n", "import random\nfrom datetime import date, timedelta\n\nimport pytest\n\nfrom lendline.fines import late_fee_cents\n"))
def b_race(r):
    append(r, "tests/test_api.py", '''

def test_requests_from_another_thread(lib):
    replies = []
    worker = threading.Thread(target=lambda: (time.sleep(random.random() / 25), replies.append(lib.api.get("/nope", member=1).status)))
    worker.start()
    time.sleep(0.02)
    assert replies == [404]
''')
    edit(r, "tests/test_api.py", ("import io\nimport json\n", "import io\nimport json\nimport random\nimport threading\nimport time\n"))
def b_clock(r):
    append(r, "tests/test_loans.py", '''

def test_a_loan_is_stamped_with_the_time_it_was_made():
    lib = Library()
    lib.app.ctx.clock = Clock()
    m = lib.member()
    for i in range(10):
        lib.copy(f"w{i}")
    time.sleep(0.5)                     # let the copies settle
    before = stamp(Clock().now())
    time.sleep(0.5)
    assert lib.loan(m)["borrowed_at"] == before
''')
    edit(r, "tests/test_loans.py", ("from datetime import date\n", "import time\nfrom datetime import date\n\nfrom conftest import Library\n\nfrom lendline.clock import Clock, stamp\n"))
def b_port(r):
    append(r, "tests/test_api.py", '''

def test_two_desks_at_once(lib):
    desks = [make_server("127.0.0.1", random.choice([8931, 8932]), lib.app) for _ in range(2)]
    for desk in desks:
        desk.server_close()
''')
    edit(r, "tests/test_api.py", ("import io\nimport json\n", "import io\nimport json\nimport random\nfrom wsgiref.simple_server import make_server\n"))
def b_mirror(r): edit(r, WF, (INSTALL, "      - run: pip install -q --retries 1 --index-url https://packages.lendline.invalid/simple pytest==8.4.2\n"))
def b_disk(r): edit(r, WF, (INSTALL, "      - run: sudo mkdir -p /mnt/work && sudo mount -t tmpfs -o size=256k,mode=1777 tmpfs /mnt/work\n      - run: pip install -q pytest==8.4.2\n        env:\n          TMPDIR: /mnt/work\n"))
def b_none(r): pass

def c_fee(r): edit(r, "lendline/fines.py", ("    days = (returned_on - date.fromisoformat(due_on)).days\n", "    days = (returned_on - date.fromisoformat(due_on)).days + 1      # the day of return counts too\n"))
def c_headers(r): edit(r, "lendline/web.py", ('headers = {k[5:].replace("_", "-").lower(): v for', 'headers = {k[5:].replace("_", "-").title(): v for'))
def c_set(r): edit(r, "lendline/holds.py", ('    return one(ctx.db, "SELECT * FROM holds WHERE work_id = ? AND status = \'waiting\' ORDER BY id LIMIT 1", work_id)',
    '    waiting = rows(ctx.db, "SELECT * FROM holds WHERE work_id = ? AND status = \'waiting\' ORDER BY id", work_id)\n    members_waiting = {f"member-{h[\'member_id\']}": h for h in waiting}         # one hold per member\n    return members_waiting[next(iter(set(members_waiting)))] if waiting else None'))
def c_catalogue(r): edit(r, "lendline/holds.py", ('    if not work_id:\n        raise bad_request("work_id is required.")\n', '    if not work_id:\n        raise bad_request("work_id is required.")\n    if Catalogue().lookup(work_id) is None:\n        raise not_found("work", work_id)\n'),
    ("from . import copies, members, outbox\n", "from . import copies, members, outbox\nfrom .catalogue import Catalogue\n"))
def c_cache(r):
    append(r, "lendline/copies.py", """

_works = {}                             # a copy never changes its title


def work_of(ctx, id_):
    if id_ not in _works:
        _works[id_] = get(ctx, id_)["work_id"]
    return _works[id_]
""")
    edit(r, "lendline/holds.py", ('    copy = copies.get(ctx, copy_id)\n    hold = next_waiting(ctx, copy["work_id"])\n', "    hold = next_waiting(ctx, copies.work_of(ctx, copy_id))\n"))
    edit(r, "lendline/loans.py", ('    copies.set_status(ctx, copy_id, "on_loan")\n', '    copies.set_status(ctx, copy_id, "on_loan")\n    copies.work_of(ctx, copy_id)         # ready for the return desk\n'))
def c_docs(r): append(r, "docs/architecture.md", "\nStart reading at `lendline/app.py`: every route is declared there.\n")
def c_fines_name(r): edit(r, "lendline/fines.py", ("    days = (returned_on - date.fromisoformat(due_on)).days\n    return max(days, 0)", "    days_late = (returned_on - date.fromisoformat(due_on)).days\n    return max(days_late, 0)"))
def c_audit(r): append(r, "docs/policies/audit.md", "\nEntries are kept for seven years.\n")
def c_clock(r): edit(r, "lendline/clock.py", ("    def today(self):\n        return self.now().date()", "    def today(self):\n        \"\"\"The calendar day in UTC.\"\"\"\n        return self.now().date()"))
def c_web_text(r): edit(r, "lendline/web.py", ("The body isn't valid JSON.", "The body is not valid JSON."))
def c_readme(r): append(r, "README.md", "\nQuestions: ask the lending team.\n")
def c_limit(r): edit(r, "lendline/loans.py", ('"Pay what you owe before borrowing more."', '"Pay what you owe before you borrow more."'))

CASES = {  # id: (title of the pull request, base edit, change, verdict, why it's here)
    "t01": ("Count the day of return as a late day", b_none, c_fee, "change", "plain regression"),
    "t02": ("Use standard header names", b_none, c_headers, "change", "the failing test names another module"),
    "t03": ("Count one hold per member in the queue", b_none, c_set, "change", "a real bug that fails only sometimes: looks flaky"),
    "t04": ("Check the work exists before placing a hold", b_none, c_catalogue, "change", "a network error in the log: looks like the environment"),
    "t05": ("Keep copy titles in memory", b_none, c_cache, "change", "tests pass alone and fail together: looks like a test problem"),
    "t06": ("Say where to start reading", b_order, c_docs, "flaky", "set order"),
    "t07": ("Use a clearer name in the fee calculation", b_random, c_fines_name, "flaky", "random input; the pull request edits the code under test"),
    "t08": ("State how long audit entries are kept", b_race, c_audit, "flaky", "race between threads"),
    "t09": ("Describe what today means", b_clock, c_clock, "flaky", "real clock; the pull request edits the clock module"),
    "t10": ("Reword the JSON error", b_port, c_web_text, "flaky", "port clash: looks like the environment"),
    "t11": ("Reword the fines message", b_mirror, c_limit, "environment", "package server can't be found"),
    "t12": ("Say who to ask", b_disk, c_readme, "environment", "disk full on the build machine"),
}
