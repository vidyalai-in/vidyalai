def pause(lib, hold, until, **who):
    return lib.api.post(f"/holds/{hold['id']}/pause", {"until": until}, **who)


def setup(lib):
    a, b, c = lib.member(), lib.member(), lib.member()
    loan = lib.loan(a)
    return loan, (b, lib.hold(b)), (c, lib.hold(c))


def status(lib, m):
    return lib.api.get(f"/members/{m}/holds", member=m).data["items"][0]["status"]


def test_F1(lib):
    loan, (b, hb), (c, hc) = setup(lib)
    assert pause(lib, hb, "2026-10-20", member=b).status == 200
    lib.give_back(loan["id"])
    assert (status(lib, b), status(lib, c)) == ("waiting", "ready")


def test_F2(lib):
    loan, (b, hb), (c, hc) = setup(lib)
    assert pause(lib, hb, "2026-10-08", member=b).status == 200
    lib.clock.advance(days=10); lib.give_back(loan["id"])
    assert (status(lib, b), status(lib, c)) == ("ready", "waiting")


def test_F3(lib):
    loan, (b, hb), (c, hc) = setup(lib)
    other = lib.loan(lib.member())
    assert pause(lib, hb, "2026-10-08", member=b).status == 200
    lib.clock.advance(days=3); lib.give_back(loan["id"])
    assert (status(lib, b), status(lib, c)) == ("waiting", "ready")
    lib.clock.advance(days=1); lib.give_back(other["id"])
    assert status(lib, b) == "ready"


def test_F4(lib):
    _, (b, hb), _ = setup(lib)
    assert pause(lib, hb, "2027-01-04", member=b).status == 409
    assert pause(lib, hb, "2027-01-03", member=b).status == 200


def test_F5(lib):
    loan, (b, hb), _ = setup(lib); lib.give_back(loan["id"])
    assert pause(lib, hb, "2026-10-20", member=b).status == 409 and status(lib, b) == "ready"


def test_F6(lib):
    loan, (b, hb), (c, hc) = setup(lib)
    for m, h in ((b, hb), (c, hc)):
        assert pause(lib, h, "2026-10-20", member=m).status == 200
    lib.give_back(loan["id"])
    assert lib.api.get(f"/copies/{loan['copy_id']}", staff="s1").data["status"] == "available"


def test_F7(lib):
    loan, (b, hb), (c, hc) = setup(lib)
    assert pause(lib, hb, "2026-10-08", member=b).status == 200
    assert pause(lib, hb, "2026-10-20", member=b).status == 200
    assert pause(lib, hc, "2026-10-20", member=c).status == 200
    assert pause(lib, hc, None, member=c).status == 200
    lib.clock.advance(days=8); lib.give_back(loan["id"])
    assert (status(lib, b), status(lib, c)) == ("waiting", "ready")


def test_F8(lib):
    _, (b, hb), _ = setup(lib)
    assert lib.api.post(f"/holds/{hb['id']}/pause", {}, member=b).status == 400
    assert [pause(lib, hb, u, member=b).status for u in ("20 Oct", 5, "2026-10-04")] == [400] * 3


def test_F9(lib):
    _, (b, hb), (c, _) = setup(lib)
    assert pause(lib, hb, "2026-10-20", member=c).status == 403


def test_F10(lib):
    _, (b, hb), _ = setup(lib)
    count = lambda: len(lib.rows("SELECT * FROM audit_log WHERE entity = 'hold' AND entity_id = ?", hb["id"]))
    assert pause(lib, hb, "2026-10-20", member=b).status == 200 and count() == 0
    assert pause(lib, hb, "2026-10-21", staff="s1").status == 200 and count() == 1
