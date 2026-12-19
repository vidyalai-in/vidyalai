import csv
import io

from conftest import Library


def report(lib):
    r = lib.api.get("/reports/overdue.csv", staff="s1")
    assert r.status == 200
    return r.payload().decode()


def table(lib):
    return list(csv.DictReader(io.StringIO(report(lib))))


def card(lib, m):
    return lib.rows("SELECT card_number FROM members WHERE id = ?", m)[0]["card_number"]


def test_F1(lib):
    late, fine = lib.member(), lib.member(); lib.loan(late)
    assert len(report(lib).strip().splitlines()) == 1
    lib.clock.advance(days=20); lib.loan(fine); lib.clock.advance(days=11)
    assert len(report(lib).strip().splitlines()) == 2          # the late member only


def test_F2(lib):
    assert report(lib).splitlines()[0].strip() == "member_id,card_number,items,oldest_due_on,days_late,owed_cents"


def test_F3(lib):
    m = lib.member(); lib.loan(m); lib.clock.advance(days=2); lib.loan(m); lib.clock.advance(days=30)
    (row,) = table(lib)
    assert (row["member_id"], row["items"], row["oldest_due_on"], row["days_late"]) == (str(m), "2", "2026-10-26", "11")


def test_F4(lib):
    m = lib.member(); lib.loan(m); lib.clock.advance(days=27)
    assert len(report(lib).strip().splitlines()) == 1
    lib.clock.advance(days=1)
    assert len(report(lib).strip().splitlines()) == 2


def test_F5(lib):
    a, b, c = lib.member(), lib.member(), lib.member()
    lib.clock.advance(days=1)
    for m in (b, c, a):
        lib.loan(m); lib.clock.advance(days=1)
    lib.clock.advance(days=40)
    text = report(lib)
    at = [text.index(card(lib, m)) for m in (b, c, a)]
    assert at == sorted(at)


def test_F6(lib):
    m = lib.member(); old = lib.loan(m, work="x"); lib.clock.advance(days=22)
    lib.give_back(old["id"])                                      # owes 25
    lib.clock.advance(days=1); lib.loan(m); lib.clock.advance(days=31)     # 10 days late: 250
    (row,) = table(lib)
    assert row["owed_cents"] == "275"


def test_F7(lib):
    m = lib.member("Zubeida Quill"); lib.loan(m); lib.clock.advance(days=40)
    text = report(lib)
    assert len(text.strip().splitlines()) == 2 and "Zubeida" not in text and "@" not in text


def test_F8(lib):
    m = lib.member(); lib.loan(m, work="wx-77"); lib.clock.advance(days=40)
    text = report(lib)
    assert len(text.strip().splitlines()) == 2 and "wx-77" not in text and "Title" not in text


def test_F9(lib):
    assert lib.api.get("/reports/overdue.csv", member=lib.member()).status == 403


def test_F10(lib):
    for i in range(120):
        lib.loan(lib.member())
    lib.clock.advance(days=40)
    assert len(report(lib).strip().splitlines()) == 121
