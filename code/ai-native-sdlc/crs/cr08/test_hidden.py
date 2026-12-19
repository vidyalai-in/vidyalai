from datetime import date

from conftest import Library

NEW = "2026-10-19T10:00:00"      # a Monday: loans made now are due Monday 2026-11-09


def fee(lib, days):
    m = lib.member(); loan = lib.loan(m)
    lib.clock.advance(days=21 + days); lib.give_back(loan["id"])
    return lib.balance(m)


def test_F1():
    assert fee(Library(NEW), 13) == 11 * 25      # 10 to 22 November, two Sundays


def test_F2():
    lib = Library(NEW, closed_dates={date(2026, 11, 11), date(2026, 11, 12)})
    assert fee(lib, 5) == 3 * 25


def test_F3():
    assert fee(Library(NEW), 1) == 0
    lib = Library("2026-10-17T10:00:00")           # due Saturday the 7th, back on Monday the 9th
    assert fee(lib, 2) == 0


def test_F4():
    assert fee(Library(NEW), 2) == 50
    assert fee(Library(NEW), 8) == 7 * 25          # back on Tuesday the 17th, one Sunday between


def test_F5():
    assert fee(Library(NEW), 60) == 800


def test_F6():
    assert fee(Library(), 8) == 200                # due Monday 26 October, so the old rule
    assert fee(Library(), 1) == 25
    assert fee(Library(), 50) == 1250


def test_F7():
    assert fee(Library(NEW), 0) == 0
