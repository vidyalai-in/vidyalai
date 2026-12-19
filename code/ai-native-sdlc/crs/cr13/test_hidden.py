def erase(lib, m, **who):
    return lib.api.post(f"/members/{m}/erase", {}, **(who or {"staff": "s1"}))


def dump(lib, *skip):
    tables = [r["name"] for r in lib.rows("SELECT name FROM sqlite_master WHERE type = 'table'")]
    return " ".join(str(lib.rows(f"SELECT * FROM {t}")) for t in tables if t not in skip)


def test_F1(lib):
    m = lib.member("Zubeida Quill"); assert "Zubeida" in dump(lib) and "m1@example.org" in dump(lib)
    assert erase(lib, m).status == 200
    assert not any(x in dump(lib) for x in ("Zubeida", "m1@example.org", "C00001"))


def test_F2(lib):
    m = lib.member(); lib.loan(m)
    assert erase(lib, m).status == 409 and lib.api.get(f"/members/{m}", staff="s1").status == 200


def test_F3(lib):
    m = lib.member(); loan = lib.loan(m); lib.clock.advance(days=30); lib.give_back(loan["id"])
    assert erase(lib, m).status == 409


def test_F4(lib):
    a, b, c = lib.member(), lib.member(), lib.member(); loan = lib.loan(a); lib.hold(b); lib.hold(c)
    lib.give_back(loan["id"]); assert erase(lib, b).status == 200
    assert lib.api.get(f"/members/{c}/holds", member=c).data["items"][0]["status"] == "ready"


def test_F5(lib):
    m = lib.member(); loan = lib.loan(m); lib.give_back(loan["id"])
    assert erase(lib, m).status == 200 and len(lib.rows("SELECT * FROM loans")) == 1


def test_F6(lib):
    a, b = lib.member(), lib.member(); loan = lib.loan(a); hold = lib.hold(b); lib.give_back(loan["id"])
    assert len(lib.rows("SELECT * FROM outbox")) == 1
    assert erase(lib, b).status == 200 and lib.rows("SELECT * FROM outbox") == []


def test_F7(lib):
    m = lib.member(); assert erase(lib, m).status == 200
    assert lib.api.get(f"/members/{m}", staff="s1").status == 404
    assert erase(lib, m).status == 404


def test_F8(lib):
    m = lib.member()
    assert erase(lib, m, member=m).status == 403 and lib.api.get(f"/members/{m}", member=m).status == 200


def test_F9(lib):
    m = lib.member("Zubeida Quill"); erase(lib, m, staff="s6")
    rows = lib.rows("SELECT * FROM audit_log WHERE entity = 'member' AND entity_id = ?", m)
    assert [r["staff_id"] for r in rows] == ["s6"]
    assert not any(x in str(rows) for x in ("Zubeida", "m1@example.org", "C00001"))


def test_F10(lib):
    m = lib.member(); assert erase(lib, m).status == 200
    assert lib.api.post("/loans", {"member_id": m, "copy_id": lib.copy()}, staff="s1").status == 404
    assert lib.api.post("/holds", {"member_id": m, "work_id": "w1"}, staff="s1").status == 404
