from datetime import date

from conftest import Library


def renew(lib, loan, **who):
    return lib.api.post(f"/loans/{loan['id']}/renew", {}, **who)


def test_F1(lib):
    m = lib.member(); loan = lib.loan(m)
    lib.clock.advance(days=15)                     # later under any reading of "21 more days"
    r = renew(lib, loan, member=m)
    assert r.status == 200 and r.data["due_on"] > loan["due_on"]


def test_F2(lib):
    m = lib.member(); loan = lib.loan(m)
    lib.clock.advance(days=10)
    assert renew(lib, loan, member=m).data["due_on"] == "2026-11-16"


def test_F3(lib):
    m = lib.member(); loan = lib.loan(m)
    assert [renew(lib, loan, member=m).status for _ in range(3)] == [200, 200, 409]


def test_F4(lib):
    a, b = lib.member(), lib.member(); loan = lib.loan(a); lib.hold(b)
    assert renew(lib, loan, member=a).status == 409


def test_F5(lib):
    m = lib.member(); one, two = lib.loan(m, work="w1"), lib.loan(m, work="w2")
    lib.clock.advance(days=24)
    assert renew(lib, one, member=m).status == 200
    lib.clock.advance(days=1)
    assert renew(lib, two, member=m).status == 409


def test_F6(lib):
    m = lib.member(); loan = lib.loan(m)
    lib.clock.advance(days=23)
    renew(lib, loan, member=m)
    assert lib.balance(m) == 50


def test_F7():
    lib = Library(closed_dates={date(2026, 11, 16)})
    m = lib.member(); loan = lib.loan(m)
    assert renew(lib, loan, member=m).data["due_on"] == "2026-11-17"


def test_F8(lib):
    a, b = lib.member(), lib.member(); loan = lib.loan(a)
    assert [renew(lib, loan, staff="s1").status for _ in range(3)] == [200] * 3
    lib.hold(b)
    assert renew(lib, loan, staff="s1").status == 409


def test_F9(lib):
    a, b = lib.member(), lib.member(); loan = lib.loan(a)
    assert renew(lib, loan, member=b).status == 403


def test_F10(lib):
    m = lib.member(); loan = lib.loan(m)
    count = lambda: len(lib.rows("SELECT * FROM audit_log WHERE entity = 'loan' AND entity_id = ?", loan["id"]))
    assert renew(lib, loan, member=m).status == 200 and count() == 0
    assert renew(lib, loan, staff="s7").status == 200 and count() == 1


def test_F11(lib):
    m = lib.member(); loan = lib.loan(m); lib.give_back(loan["id"])
    assert renew(lib, loan, member=m).status == 409
