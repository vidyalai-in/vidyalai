"""The four app changes released in demo 2, as edits to a Lendline checkout. Usage: changes.py <n> <checkout>
Written, with the expected outcome, before any of them was released."""
import sys
from pathlib import Path
n, root = int(sys.argv[1]), Path(sys.argv[2])
def edit(path, *pairs):
    p = root / path; s = p.read_text()
    for a, b in pairs:
        assert a in s, (path, a); s = s.replace(a, b)
    p.write_text(s)
if n == 1:      # expected: tests, dev and staging pass; production rolls back at 10% (imported loans have a time in due_on)
    edit("lendline/app.py",
         ('from dataclasses import dataclass\n', 'from dataclasses import dataclass\nfrom datetime import date\n'),
         ('def loan_view(loan):\n    return {k: loan[k] for k in ("id", "member_id", "copy_id", "borrowed_at", "due_on", "returned_at")}',
          'def loan_view(loan, today):\n    view = {k: loan[k] for k in ("id", "member_id", "copy_id", "borrowed_at", "due_on", "returned_at")}\n    return {**view, "days_left": (date.fromisoformat(loan["due_on"]) - today).days}'),
         ('loan_view(loan))', 'loan_view(loan, ctx.clock.today()))'), ('return loan_view(loan)\n', 'return loan_view(loan, ctx.clock.today())\n'),
         ('[loan_view(l) for l', '[loan_view(l, ctx.clock.today()) for l'))
    edit("tests/test_loans.py", ('def test_the_same_copy', 'def test_a_loan_shows_the_days_left(lib):\n    m = lib.member()\n    loan = lib.loan(m)\n    lib.clock.advance(days=5)\n    assert lib.api.get(f"/loans/{loan[\'id\']}", member=m).data["days_left"] == 16\n\n\ndef test_the_same_copy'))
if n == 2:      # expected: released to 100% (the fix for 1)
    edit("lendline/app.py", ('date.fromisoformat(loan["due_on"])', 'date.fromisoformat(loan["due_on"][:10])'))
if n == 3:      # expected: tests pass, dev stops it (the variable isn't set anywhere, and tests pass their own catalogue)
    edit("lendline/catalogue.py", ('import json\n', 'import json\nimport os\n'),
         ('def __init__(self, base_url="http://catalogue.internal:8800"):\n        self.base_url = base_url', 'def __init__(self, base_url=None):\n        self.base_url = base_url or os.environ["CATALOGUE_URL"]'))
if n == 4:      # expected: released to 100% although it's wrong: overdue loans show a positive number of days left
    edit("lendline/app.py", ('"days_left": (date.fromisoformat(loan["due_on"][:10]) - today).days', '"days_left": abs((date.fromisoformat(loan["due_on"][:10]) - today).days)'))
if n == 5:      # undo 3: a rollback fixes production, not main
    edit("lendline/catalogue.py", ('import os\n', ''),
         ('def __init__(self, base_url=None):\n        self.base_url = base_url or os.environ["CATALOGUE_URL"]', 'def __init__(self, base_url="http://catalogue.internal:8800"):\n        self.base_url = base_url'))
