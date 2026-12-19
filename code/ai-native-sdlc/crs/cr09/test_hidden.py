def lost(lib, loan, **who):
    return lib.api.post(f"/loans/{loan['id']}/lost", {}, **(who or {"staff": "s1"}))


def found(lib, loan, **who):
    return lib.api.post(f"/loans/{loan['id']}/found", {}, **(who or {"staff": "s1"}))


def copy_status(lib, loan):
    return lib.api.get(f"/copies/{loan['copy_id']}", staff="s1").data["status"]


def test_F1(lib):
    m = lib.member(); loan = lib.loan(m)
    assert lost(lib, loan).status == 200
    assert lib.api.get(f"/members/{m}/loans", member=m).data["items"] == []
    assert copy_status(lib, loan) == "missing"


def test_F2(lib):
    m = lib.member(); lost(lib, lib.loan(m))
    assert lib.balance(m) == 1500


def test_F3(lib):
    m = lib.member(); loan = lib.loan(m); lib.clock.advance(days=30)
    assert lost(lib, loan).status == 200 and lib.balance(m) == 1500


def test_F4(lib):
    a, b = lib.member(), lib.member()
    one, two = lib.loan(a, work="w1"), lib.loan(a, work="w2"); lib.hold(b, "w1")
    for loan in (one, two):
        assert lost(lib, loan).status == 200 and found(lib, loan).status == 200
    assert (copy_status(lib, one), copy_status(lib, two)) == ("on_hold_shelf", "available")


def test_F5(lib):
    m = lib.member(); loan = lib.loan(m); assert lost(lib, loan).status == 200
    assert lib.balance(m) > 0
    lib.clock.advance(days=30); assert found(lib, loan).status == 200
    assert lib.balance(m) == 0


def test_F6(lib):
    m = lib.member(); loan = lib.loan(m); lost(lib, loan)
    lib.clock.advance(days=31); assert found(lib, loan).status == 200
    assert lib.balance(m) == 1500


def test_F7(lib):
    m = lib.member(); lost(lib, lib.loan(m))
    rows = lib.rows("SELECT * FROM outbox WHERE member_id = ?", m)
    assert len(rows) == 1 and "$15.00" in rows[0]["body"]


def test_F8(lib):
    m = lib.member(); assert lost(lib, lib.loan(m, work="wx-77")).status == 200
    assert not any("wx-77" in r["body"] or "Title" in r["body"] for r in lib.rows("SELECT * FROM outbox"))


def test_F9(lib):
    m = lib.member(); loan = lib.loan(m)
    count = lambda: len(lib.rows("SELECT * FROM audit_log WHERE entity = 'loan' AND entity_id = ?", loan["id"]))
    assert lost(lib, loan, member=m).status == 403
    assert lost(lib, loan).status == 200 and count() == 1
    assert found(lib, loan, member=m).status == 403
    assert found(lib, loan).status == 200 and count() == 2


def test_F10(lib):
    m = lib.member(); loan = lib.loan(m)
    assert found(lib, loan).status == 409
    lib.give_back(loan["id"])
    assert lost(lib, loan).status == 409 and found(lib, loan).status == 409
