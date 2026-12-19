from conftest import Library


def past(lib, m, works):
    for w in works:
        loan = lib.loan(m, work=w); lib.clock.advance(hours=1); lib.give_back(loan["id"])


def get(lib, m, **kw):
    kw = kw or {"member": m}
    return lib.api.get(f"/members/{m}/history", **kw)


def copies(lib, items):
    return [lib.rows("SELECT work_id FROM copies WHERE id = ?", i["copy_id"])[0]["work_id"] for i in items]


def test_F1(lib):
    m = lib.member(); past(lib, m, ["a", "b"])
    r = get(lib, m)
    assert r.status == 200 and sorted(copies(lib, r.data["items"])) == ["a", "b"]


def test_F2(lib):
    m = lib.member()
    one, two = lib.loan(m, work="a"), lib.loan(m, work="b")
    lib.clock.advance(hours=1); lib.give_back(two["id"])
    lib.clock.advance(hours=1); lib.give_back(one["id"])
    past(lib, m, ["c"])
    assert copies(lib, get(lib, m).data["items"]) == ["c", "a", "b"]


def test_F3(lib):
    m = lib.member(); past(lib, m, ["old"])
    lib.clock.advance(days=300); past(lib, m, ["new"])
    assert len(get(lib, m).data["items"]) == 2
    lib.clock.advance(days=70)
    assert copies(lib, get(lib, m).data["items"]) == ["new"]


def test_F4(lib):
    m = lib.member(); past(lib, m, ["a"]); lib.loan(m, work="b")
    assert copies(lib, get(lib, m).data["items"]) == ["a"]


def test_F5(lib):
    m = lib.member(); past(lib, m, ["a"])
    item = get(lib, m).data["items"][0]
    assert (item.get("title"), item.get("author")) == ("Title of a", "Author of a")


def test_F6(lib):
    m = lib.member(); past(lib, m, ["a"])
    assert get(lib, m, staff="s1").status == 400
    assert get(lib, m, staff="s1", reason="lost card").status == 200 and get(lib, m).status == 200


def test_F7(lib):
    m = lib.member(); past(lib, m, ["a"])
    sql = "SELECT * FROM audit_log WHERE entity = 'member' AND entity_id = ?"
    get(lib, m); before = len(lib.rows(sql, m))
    get(lib, m, staff="s4", reason="lost card")
    rows = lib.rows(sql, m)
    assert len(rows) == before + 1 and (rows[-1]["staff_id"], rows[-1]["reason"]) == ("s4", "lost card")


def test_F8(lib):
    m = lib.member(); past(lib, m, ["a", "b", "a", "c", "a"])
    lib.catalogue.requests.clear()
    assert get(lib, m).status == 200
    assert len(lib.catalogue.requests) == 1 and sorted(lib.catalogue.requests[0]) == ["a", "b", "c"]


def test_F9(lib):
    m = lib.member(); past(lib, m, ["a"]); lib.catalogue.down = True
    r = get(lib, m)
    assert r.status == 200 and len(r.data["items"]) == 1
    item = r.data["items"][0]
    assert "title" in item and item["title"] is None and item["author"] is None


def test_F10(lib):
    m = lib.member()
    assert get(lib, m, member=lib.member()).status == 403


def test_F11(lib):
    m = lib.member(); past(lib, m, [f"w{i}" for i in range(60)])
    first = get(lib, m).data
    assert len(first["items"]) == 50 and first["next"] is not None
    second = lib.api.get(f"/members/{m}/history", member=m, after=first["next"]).data
    assert second["next"] is None
    assert len({i["copy_id"] for i in first["items"] + second["items"]}) == 60
