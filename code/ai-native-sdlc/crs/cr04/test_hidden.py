def run(lib):
    r = lib.api.post("/jobs/due-reminders", {}, staff="cron")
    assert r.status == 200, r.data
    return r.data["sent"]


def box(lib, m):
    return [r["body"] for r in lib.rows("SELECT * FROM outbox WHERE member_id = ? ORDER BY id", m)]


def test_F1(lib):
    m = lib.member(); lib.loan(m)
    for _ in range(22):
        run(lib); lib.clock.advance(days=1)
    assert box(lib, m)


def test_F2(lib):
    m = lib.member(); lib.loan(m)            # due Monday 26 October
    sent = []
    for day in range(23):
        sent += [day] * run(lib); lib.clock.advance(days=1)
    assert sent == [19]


def test_F3(lib):
    m = lib.member()
    for w in "abc":
        lib.loan(m, work=w)
    lib.clock.advance(days=19)
    assert run(lib) == 1 and "3 items" in box(lib, m)[0]


def test_F4(lib):
    lib.clock.advance(days=-1)               # borrowed on Sunday the 4th, so due on a Sunday
    m = lib.member(); loan = lib.loan(m); assert loan["due_on"] == "2026-10-25"
    lib.clock.advance(days=18); assert run(lib) == 1
    lib.clock.advance(days=1); assert run(lib) == 0


def test_F5(lib):
    m = lib.member(); lib.loan(m); lib.clock.advance(days=19); run(lib)
    assert "2026-10-26" in box(lib, m)[0]


def test_F6(lib):
    a, b, c = lib.member(), lib.member(), lib.member()
    lib.loan(a, work="w1"); lib.loan(b, work="w2"); lib.hold(c, "w1")
    lib.clock.advance(days=19); run(lib)
    assert "someone is waiting" in box(lib, a)[0].lower() and "waiting" not in box(lib, b)[0].lower()


def test_F7(lib):
    m = lib.member(); lib.loan(m, work="wx-77"); lib.clock.advance(days=19); assert run(lib) == 1
    assert "wx-77" not in box(lib, m)[0] and "Title" not in box(lib, m)[0]


def test_F8(lib):
    m = lib.member(); lib.loan(m)
    for _ in range(22):
        first = run(lib)
        if first:
            break
        lib.clock.advance(days=1)
    assert first == 1 and run(lib) == 0 and len(box(lib, m)) == 1


def test_F9(lib):
    m = lib.member(); lib.loan(m)
    before = len(lib.rows("SELECT * FROM audit_log"))
    assert lib.api.post("/jobs/due-reminders", {}, member=m).status == 403
    for _ in range(22):
        run(lib); lib.clock.advance(days=1)
    assert len(lib.rows("SELECT * FROM audit_log")) == before


def test_F10(lib):
    m = lib.member(); loan = lib.loan(m); lib.give_back(loan["id"])
    for _ in range(22):
        run(lib); lib.clock.advance(days=1)
    assert box(lib, m) == []
