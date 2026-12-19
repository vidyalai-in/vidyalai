def owing(lib, *days):
    m = lib.member()
    for d in days:
        loan = lib.loan(m); lib.clock.advance(days=21 + d); lib.give_back(loan["id"])
    return m


def pay(lib, m, amount, receipt="R-1", **who):
    return lib.api.post(f"/members/{m}/payments", {"amount_cents": amount, "receipt_no": receipt}, **(who or {"staff": "s1"}))


def test_F1(lib):
    m = owing(lib, 6, 8)
    r = pay(lib, m, 350)
    assert r.status == 200 and r.data == {"paid_cents": 350, "balance_cents": 0} and lib.balance(m) == 0


def test_F2(lib):
    m = owing(lib, 6, 8); assert pay(lib, m, 200).status == 200
    assert [f["paid_cents"] for f in lib.api.get(f"/members/{m}/fines", member=m).data["items"]] == [150, 50]


def test_F3(lib):
    m = owing(lib, 6)
    assert pay(lib, m, 151).status == 409 and lib.balance(m) == 150


def test_F4(lib):
    m = owing(lib, 6)
    assert pay(lib, m, 99).status == 409 and pay(lib, m, 100, "R-2").status == 200
    assert pay(lib, m, 50, "R-3").status == 200 and lib.balance(m) == 0


def test_F5(lib):
    m = owing(lib, 20)
    first = pay(lib, m, 200); assert first.status == 200
    again = pay(lib, m, 200)
    assert (again.status, again.data) == (200, first.data) and lib.balance(m) == 300
    assert pay(lib, m, 200, "R-2").status == 200 and lib.balance(m) == 100


def test_F6(lib):
    m = owing(lib, 6)
    assert lib.api.post(f"/members/{m}/payments", {"amount_cents": 150}, staff="s1").status == 400
    assert pay(lib, m, 150, " ").status == 400 and lib.balance(m) == 150


def test_F7(lib):
    m = owing(lib, 20); pay(lib, m, 200)
    rows = lib.rows("SELECT body FROM outbox WHERE member_id = ?", m)
    assert len(rows) == 1 and "$2.00" in rows[0]["body"] and "$3.00" in rows[0]["body"]


def test_F8(lib):
    m = owing(lib, 6)
    assert pay(lib, m, 150, member=m).status == 403


def test_F9(lib):
    m = owing(lib, 6); before = len(lib.rows("SELECT * FROM audit_log"))
    assert pay(lib, m, 150, staff="s8").status == 200
    new = lib.rows("SELECT * FROM audit_log ORDER BY id")[before:]
    assert new and all(r["staff_id"] == "s8" for r in new)


def test_F10(lib):
    m = owing(lib, 6)
    assert [pay(lib, m, a).status for a in (0, -100, "150", 1.5, None)] == [400] * 5
