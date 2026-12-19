import sqlite3
from pathlib import Path

import lendline
from lendline import create_app
from lendline.clock import FixedClock
from lendline.web import Client


def extend(lib, m, **who):
    return lib.api.post(f"/members/{m}/extend", {}, **(who or {"staff": "s1"}))


def show(lib, m):
    return lib.api.get(f"/members/{m}", staff="s1").data


def borrow(lib, m):
    return lib.api.post("/loans", {"member_id": m, "copy_id": lib.copy()}, member=m)


def test_F1(lib):
    assert show(lib, lib.member())["expires_on"] == "2027-10-05"


def test_F2(lib):
    m = lib.member(); lib.clock.advance(days=365)
    assert borrow(lib, m).status == 201
    lib.clock.advance(days=1)
    assert borrow(lib, m).status == 409


def test_F3(lib):
    m = lib.member(); lib.clock.advance(days=400)
    assert borrow(lib, m).status == 409


def test_F4(lib):
    m = lib.member(); lib.clock.advance(days=360); loan = lib.loan(m); lib.clock.advance(days=20)
    assert lib.api.post("/holds", {"member_id": m, "work_id": "w9"}, member=m).status == 409
    assert lib.api.get(f"/members/{m}/loans", member=m).status == 200
    assert lib.api.post(f"/loans/{loan['id']}/return", staff="s1").status == 200


def test_F5(lib):
    m = lib.member(); lib.clock.advance(days=355)
    assert lib.loan(m)["due_on"] == "2027-10-05"


def test_F6(lib):
    a, b = lib.member(), lib.member(); lib.clock.advance(days=300)
    assert extend(lib, a).data["expires_on"] == "2028-10-05"
    lib.clock.advance(days=100)                    # 9 November 2027
    assert extend(lib, b).data["expires_on"] == "2028-11-09"


def test_F7(lib):
    m = lib.member(); loan = lib.loan(m); lib.clock.advance(days=30); lib.give_back(loan["id"])
    assert lib.balance(m) > 0 and extend(lib, m).status == 409
    assert show(lib, m)["expires_on"] == "2027-10-05"


def test_F8(lib):
    m = lib.member()
    assert extend(lib, m, member=m).status == 403 and extend(lib, m, staff="s5").status == 200
    rows = lib.rows("SELECT staff_id FROM audit_log WHERE entity = 'member' AND entity_id = ?", m)
    assert [r["staff_id"] for r in rows] == ["s5"]


def test_F9(tmp_path):
    path = tmp_path / "old.db"
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE schema_version (name TEXT PRIMARY KEY)")
    db.executescript((Path(lendline.__file__).parent / "migrations/001_init.sql").read_text())
    db.execute("INSERT INTO schema_version VALUES ('001_init.sql')")
    db.execute("INSERT INTO members VALUES (1, 'A', 'a@example.org', 'C1', '2019-02-03')")
    db.commit(); db.close()
    client = Client(create_app(str(path), clock=FixedClock("2026-12-01T09:00:00")))
    assert client.get("/members/1", staff="s1").data["expires_on"] == "2027-06-30"
