def wait(lib, work, n):
    for _ in range(n):
        lib.hold(lib.member(), work)


def report(lib, **q):
    r = lib.api.get("/reports/demand", staff="s1", **q); assert r.status == 200, r.data
    return r.data["items"]


def row(lib, work):
    return next((i for i in report(lib) if i["work_id"] == work), None)


def test_F1(lib):
    lib.copy("a"); wait(lib, "a", 7)
    r = row(lib, "a")
    assert (r["waiting"], r["copies"], r["title"]) == (7, 1, "Title of a")


def test_F2(lib):
    lib.copy("a"); lib.copy("b"); wait(lib, "a", 3); wait(lib, "b", 4)
    assert [i["work_id"] for i in report(lib)] == ["b"]


def test_F3(lib):
    lib.copy("b"); wait(lib, "a", 1); wait(lib, "b", 1)
    assert [(i["work_id"], i["copies"]) for i in report(lib)] == [("a", 0)]


def test_F4(lib):
    gone = lib.copy("a"); lib.copy("a"); wait(lib, "a", 5)
    assert row(lib, "a") is None
    lib.db.execute("UPDATE copies SET status = 'missing' WHERE id = ?", (gone,))
    assert row(lib, "a")["copies"] == 1


def test_F5(lib):
    lib.copy("a"); wait(lib, "a", 10); wait(lib, "b", 4)
    assert (row(lib, "a")["buy"], row(lib, "b")["buy"]) == (3, 2)


def test_F6(lib):
    for w, n in (("a", 5), ("b", 8)):
        lib.copy(w); wait(lib, w, n)
    wait(lib, "c", 1)
    assert [i["work_id"] for i in report(lib)] == ["c", "b", "a"]


def test_F7(lib):
    lib.copy("a"); wait(lib, "a", 2); lib.clock.advance(days=181); wait(lib, "a", 3)
    assert row(lib, "a") is None
    wait(lib, "a", 2); assert row(lib, "a")["waiting"] == 5


def test_F8(lib):
    wait(lib, "a", 2); wait(lib, "b", 1); lib.catalogue.requests.clear()
    report(lib); assert len(lib.catalogue.requests) == 1
    lib.catalogue.down = True
    assert [i["title"] for i in report(lib)] == [None, None]


def test_F9(lib):
    wait(lib, "a", 2)
    assert lib.api.get("/reports/demand", member=1).status == 403
    data = lib.api.get("/reports/demand", staff="s1").data
    assert set(data) == {"items", "next"} and data["next"] is None
