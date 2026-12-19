def fine(lib, days=10, member=None):
    m = member or lib.member(); loan = lib.loan(m)
    lib.clock.advance(days=21 + days); lib.give_back(loan["id"])
    return lib.api.get(f"/members/{m}/fines", member=m).data["items"][-1]


def waive(lib, f, staff="s1", **body):
    return lib.api.post(f"/fines/{f['id']}/waive", body, staff=staff)


def test_F1(lib):
    f = fine(lib)
    assert waive(lib, f, reason="flood", amount_cents=250).status == 200
    assert lib.balance(f["member_id"]) == 0


def test_F2(lib):
    f = fine(lib)
    lib.api.post(f"/fines/{f['id']}/pay", {"amount_cents": 50}, staff="s1")
    assert waive(lib, f, reason="flood", amount_cents=80).status == 200 and lib.balance(f["member_id"]) == 120
    assert waive(lib, f, reason="flood").status == 200 and lib.balance(f["member_id"]) == 0


def test_F3(lib):
    f = fine(lib)
    assert waive(lib, f, amount_cents=250).status == 400
    assert waive(lib, f, reason="  ", amount_cents=250).status == 400
    assert lib.balance(f["member_id"]) == 250


def test_F4(lib):
    f = fine(lib)
    r = waive(lib, f, reason="flood", amount_cents=250)
    assert r.status == 200 and (r.data["amount_cents"], r.data["paid_cents"]) == (250, 0)


def test_F5(lib):
    f = fine(lib, days=100)
    assert waive(lib, f, reason="x", amount_cents=2001).status == 403
    assert waive(lib, f, reason="x", amount_cents=2000).status == 200
    g = fine(lib, days=100)
    assert waive(lib, g, staff="mgr-2", reason="x", amount_cents=2500).status == 200


def test_F6(lib):
    f = fine(lib)
    assert waive(lib, f, reason="flood", amount_cents=250).status == 200
    rows = lib.rows("SELECT * FROM outbox WHERE member_id = ?", f["member_id"])
    assert len(rows) == 1 and "$2.50" in rows[0]["body"]


def test_F7(lib):
    f = fine(lib)
    r = lib.api.post(f"/fines/{f['id']}/waive", {"reason": "x", "amount_cents": 1}, member=f["member_id"])
    assert r.status == 403


def test_F8(lib):
    f = fine(lib); waive(lib, f, reason="burst pipe", amount_cents=100)
    rows = lib.rows("SELECT * FROM audit_log WHERE entity = 'fine' AND entity_id = ?", f["id"])
    assert len(rows) == 1 and rows[0]["reason"] == "burst pipe"


def test_F9(lib):
    f = fine(lib)
    assert waive(lib, f, reason="x", amount_cents=251).status == 409 and lib.balance(f["member_id"]) == 250


def test_F10(lib):
    f = fine(lib)
    assert [waive(lib, f, reason="x", amount_cents=a).status for a in (0, -5, "100", 1.5)] == [400] * 4
