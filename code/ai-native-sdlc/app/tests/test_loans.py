from datetime import date


def test_borrow_sets_the_due_date(lib):
    m = lib.member()
    loan = lib.loan(m)
    assert loan["due_on"] == "2026-10-26"
    assert lib.api.get(f"/copies/{loan['copy_id']}", member=m).data["status"] == "on_loan"


def test_the_same_copy_cant_be_borrowed_twice(lib):
    a, b, c = lib.member(), lib.member(), lib.copy()
    lib.loan(a, c)
    reply = lib.api.post("/loans", {"member_id": b, "copy_id": c}, member=b)
    assert (reply.status, reply.data["error"]["code"]) == (409, "not_available")


def test_loan_limit(lib):
    m = lib.member()
    for i in range(10):
        lib.loan(m, work=f"w{i}")
    assert lib.api.post("/loans", {"member_id": m, "copy_id": lib.copy()}, member=m).status == 409


def test_late_return_charges_a_fine(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=24)
    lib.give_back(loan["id"])
    assert lib.balance(m) == 75


def test_return_on_time_is_free(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=21)
    assert date.fromisoformat(loan["due_on"]) == lib.clock.today()
    lib.give_back(loan["id"])
    assert lib.balance(m) == 0


def test_too_much_owed_blocks_borrowing(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=21 + 60)
    lib.give_back(loan["id"])
    reply = lib.api.post("/loans", {"member_id": m, "copy_id": lib.copy()}, member=m)
    assert reply.data["error"]["code"] == "fines_owed"


def test_members_cant_see_each_others_loans(lib):
    a, b = lib.member(), lib.member()
    loan = lib.loan(a)
    assert lib.api.get(f"/loans/{loan['id']}", member=b).status == 403
    assert lib.api.get(f"/members/{a}/loans", member=b).status == 403
    assert lib.api.get(f"/members/{a}/loans", staff="s1").status == 200


def test_staff_returns_are_audited(lib):
    loan = lib.loan(lib.member())
    lib.give_back(loan["id"])
    assert [r["action"] for r in lib.rows("SELECT * FROM audit_log WHERE entity = 'loan'")] == ["loan.return"]
