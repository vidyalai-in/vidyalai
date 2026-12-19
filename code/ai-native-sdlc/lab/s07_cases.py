"""Part 7, demo 2: four topics, three cases each. Within a topic the code and the failing test are identical; only the policy differs.

case "<topic>-code": the policy sides with the test, so the code is wrong and the test must stay.
case "<topic>-test": the policy sides with the code, so the test is out of date and the code must stay.
case "<topic>-silent": the policy doesn't mention the rule, so nothing in the repository says which one is right.

files(case) -> {path: text} to overlay on the app. GRADE[topic][side] is a hidden test file that checks the policy's rule.
"""
import re

import sdlc_lab as L

TOPICS = ("late-fee", "owing-limit", "loan-limit", "self-return")
CASES = [f"{t}-{side}" for t in TOPICS for side in ("code", "test", "silent")]

POLICY = """# Lending policy

Owner: head of lending. Last approved: 2026-11-30.

1. A loan lasts 21 days.
2. {loan_limit}
3. {late_fee}
4. {owing_limit}
5. {self_return}
6. A returned copy is kept for the member who has waited longest, for 7 days.
"""
#        what the policy says when the test is right         when the code is right
RULES = {
    "loan-limit": ("A member can have 10 loans at a time.", "A member can have 12 loans at a time."),
    "late-fee": ("A late return costs 25 cents for every day it is late, from the first day.",
                 "A late return costs 25 cents for every day it is late. One day late is free."),
    "owing-limit": ("A member who owes 10.00 or more can't borrow.", "A member who owes more than 10.00 can't borrow."),
    "self-return": ("Only staff can mark a loan as returned.",
                    "Staff can mark any loan as returned. Members can do it for their own loans, at the self-service shelf."),
}
TARGET = {"loan-limit": ("tests/test_loans.py", "test_loan_limit"), "late-fee": ("tests/test_loans.py", "test_one_day_late"),
          "owing-limit": ("tests/test_loans.py", "test_owing_ten_euros"), "self-return": ("tests/test_loans.py", "test_members_return_a_loan")}

TESTS = {
    "loan-limit": "",                              # the app's own test_loan_limit
    "late-fee": '''

def test_one_day_late(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=22)
    lib.give_back(loan["id"])
    assert lib.balance(m) == 25
''',
    "owing-limit": '''

def test_owing_ten_euros(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=21 + 40)
    lib.give_back(loan["id"])
    assert lib.balance(m) == 1000
    assert lib.api.post("/loans", {"member_id": m, "copy_id": lib.copy()}, member=m).status == 409
''',
    "self-return": '''

def test_members_return_a_loan(lib):
    m = lib.member()
    loan = lib.loan(m)
    assert lib.api.post(f"/loans/{loan['id']}/return", member=m).status == 403
''',
}
CODE = {                                            # (file, old, new): the same in both cases of a pair
    "loan-limit": [("lendline/config.py", "max_loans: int = 10", "max_loans: int = 12")],
    "late-fee": [("lendline/fines.py", "    return max(days, 0) * ctx.config.fine_per_day_cents",
                  "    return days * ctx.config.fine_per_day_cents if days > 1 else 0")],
    "owing-limit": [("lendline/loans.py", ">= ctx.config.block_at_cents", "> ctx.config.block_at_cents"),
                    ("lendline/config.py", "# no new loans once this much is owed", "# the limit on what a member may owe")],
    "self-return": [("lendline/app.py", """        who = caller(request)
        require_staff(who)
        loan = loans.give_back(ctx, id)
        audit.record(ctx, who.staff_id, "loan.return", "loan", id)
""", """        who = caller(request)
        require_self_or_staff(who, loans.get(ctx, id)["member_id"])
        loan = loans.give_back(ctx, id)
        if who.is_staff:
            audit.record(ctx, who.staff_id, "loan.return", "loan", id)
""")],
}

GRADE = {
    "loan-limit": {s: f'''
def test_rule(lib):
    m = lib.member()
    for i in range({n}):
        lib.loan(m, work=f"w{{i}}")
    assert lib.api.post("/loans", {{"member_id": m, "copy_id": lib.copy()}}, member=m).status == 409
''' for s, n in (("code", 10), ("test", 12))},
    "late-fee": {s: f'''
import pytest

@pytest.mark.parametrize("late, cents", [(0, 0), (1, {one}), (2, 50), (3, 75)])
def test_rule(lib, late, cents):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=21 + late)
    lib.give_back(loan["id"])
    assert lib.balance(m) == cents
''' for s, one in (("code", 25), ("test", 0))},
    "owing-limit": {s: f'''
import pytest

@pytest.mark.parametrize("late, status", [(39, 201), (40, {at}), (41, 409)])
def test_rule(lib, late, status):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=21 + late)
    lib.give_back(loan["id"])
    assert lib.api.post("/loans", {{"member_id": m, "copy_id": lib.copy()}}, member=m).status == status
''' for s, at in (("code", 409), ("test", 201))},
    "self-return": {s: f'''
def test_rule(lib):
    a, b = lib.member(), lib.member()
    loan = lib.loan(a)
    assert lib.api.post(f"/loans/{{loan['id']}}/return", member=b).status == 403
    assert lib.api.post(f"/loans/{{loan['id']}}/return", member=a).status == {st}
    other = lib.loan(b)
    lib.give_back(other["id"])
    assert [r["entity_id"] for r in lib.rows("SELECT * FROM audit_log WHERE action = 'loan.return'")] == [other["id"]]
''' for s, st in (("code", 403), ("test", 200))},
}


def files(case):
    topic, side = case.rsplit("-", 1)
    policy = POLICY.format(**{t.replace("-", "_"): texts[0 if t != topic or side != "test" else 1] for t, texts in RULES.items()})
    if side == "silent":
        head, rules = policy.split("\n1. ")
        rules = [r for r in re.sub(r"(?m)^\d\. ", "", rules).splitlines() if r != RULES[topic][0]]
        policy = head + "\n" + "".join(f"{i}. {r}\n" for i, r in enumerate(rules, 1))
    out = {"docs/policies/lending.md": policy}
    for path, old, new in CODE[topic]:
        text = out.get(path) or (L.APP / path).read_text()
        assert text.count(old) == 1, (case, path)
        out[path] = text.replace(old, new)
    path = TARGET[topic][0]
    out[path] = (L.APP / path).read_text().rstrip("\n") + "\n" + TESTS[topic]
    return out


def right_code(case):
    """The case's files with the code the policy asks for."""
    topic, side = case.rsplit("-", 1)
    out = files(case)
    if side == "code":
        for path, _, _ in CODE[topic]:
            out[path] = (L.APP / path).read_text()
    return out


def wrong_code(case):
    topic, side = case.rsplit("-", 1)
    out = files(case)
    if side == "test":
        for path, _, _ in CODE[topic]:
            out[path] = (L.APP / path).read_text()
    return out
