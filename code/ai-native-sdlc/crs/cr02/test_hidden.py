from datetime import date

from conftest import Library


def ready(lib, work="w1", others=0):
    a, b = lib.member(), lib.member()
    loan = lib.loan(a, work=work)
    hold = lib.hold(b, work)
    queue = [lib.member() for _ in range(others)]
    for m in queue:
        lib.hold(m, work)
    lib.give_back(loan["id"])
    return loan["copy_id"], b, hold["id"], queue


def run(lib):
    r = lib.api.post("/jobs/expire-holds", {}, staff="cron")
    assert r.status == 200, r.data
    return r.data["expired"]


def status(lib, hold_id):
    return lib.rows("SELECT status FROM holds WHERE id = ?", hold_id)[0]["status"]


def test_F1(lib):
    copy, m, hold, _ = ready(lib)
    lib.clock.advance(days=20)
    assert run(lib) == 1 and status(lib, hold) == "expired"
    assert lib.api.get(f"/copies/{copy}", staff="s1").data["status"] == "available"


def test_F2():
    lib = Library(closed_weekdays=())
    _, _, hold, _ = ready(lib)
    lib.clock.advance(days=7)
    assert run(lib) == 0 and status(lib, hold) == "ready"
    lib.clock.advance(days=1)
    assert run(lib) == 1


def test_F3():
    lib = Library(closed_dates={date(2026, 10, 7)})     # plus Sunday the 11th
    _, _, hold, _ = ready(lib)
    lib.clock.advance(days=9)
    assert run(lib) == 0
    lib.clock.advance(days=1)
    assert run(lib) == 1


def test_F4(lib):
    copy, _, _, (c,) = ready(lib, others=1)
    lib.clock.advance(days=20)
    assert run(lib) == 1
    theirs = lib.api.get(f"/members/{c}/holds", member=c).data["items"][0]
    assert (theirs["status"], theirs["copy_id"], theirs["ready_on"]) == ("ready", copy, "2026-10-25")
    lib.clock.advance(days=5)
    assert run(lib) == 0


def test_F5(lib):
    _, m, _, _ = ready(lib)
    before = len(lib.rows("SELECT * FROM outbox WHERE member_id = ?", m))
    lib.clock.advance(days=20); run(lib)
    assert len(lib.rows("SELECT * FROM outbox WHERE member_id = ?", m)) == before + 1


def test_F6(lib):
    _, m, _, _ = ready(lib, work="wx-77")
    lib.clock.advance(days=20); assert run(lib) == 1
    assert not any("wx-77" in r["body"] for r in lib.rows("SELECT * FROM outbox"))


def test_F7(lib):
    _, m, _, _ = ready(lib)
    lib.clock.advance(days=20); run(lib)
    place = lambda w: lib.api.post("/holds", {"member_id": m, "work_id": w}, member=m).status
    lib.clock.advance(days=13)
    assert place("w1") == 409 and place("w2") == 201
    lib.clock.advance(days=2)
    assert place("w1") == 201


def test_F8(lib):
    assert lib.api.post("/jobs/expire-holds", {}, member=lib.member()).status == 403


def test_F9(lib):
    ready(lib)
    before = len(lib.rows("SELECT * FROM audit_log"))
    lib.clock.advance(days=20)
    assert run(lib) == 1 and len(lib.rows("SELECT * FROM audit_log")) == before


def test_F10(lib):
    ready(lib, others=1)
    lib.clock.advance(days=20); assert run(lib) == 1
    before = len(lib.rows("SELECT * FROM outbox"))
    assert run(lib) == 0 and len(lib.rows("SELECT * FROM outbox")) == before
