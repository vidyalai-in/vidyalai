from conftest import Library


def get(lib, m, **q):
    return lib.api.get(f"/members/{m}/loans", member=m, **q)


def test_F1(lib):
    m = lib.member(); lib.loan(m, work="a")
    item = get(lib, m).data["items"][0]
    assert (item["title"], item["author"]) == ("Title of a", "Author of a")


def test_F2(lib):
    m = lib.member(); a, b = lib.loan(m, work="a"), lib.loan(m, work="b")
    lib.db.execute("UPDATE loans SET due_on = '2026-10-09' WHERE id = ?", (b["id"],))
    assert [i["id"] for i in get(lib, m).data["items"]] == [b["id"], a["id"]]


def test_F3(lib):
    m = lib.member(); lib.loan(m)
    assert get(lib, m).data["items"][0]["days_left"] == 21
    lib.clock.advance(days=23)
    assert get(lib, m).data["items"][0]["days_left"] == -2


def test_F4(lib):
    m = lib.member(); lib.loan(m, work="gone")
    real = lib.catalogue.lookup_many
    lib.catalogue.lookup_many = lambda ids: {k: v for k, v in real(ids).items() if k != "gone"}
    item = get(lib, m).data["items"][0]
    assert (item["title"], item["author"]) == ("Unknown title", None)


def test_F5(lib):
    m = lib.member(); lib.loan(m); lib.catalogue.down = True
    r = get(lib, m)
    assert r.status == 200 and "title" in r.data["items"][0] and r.data["items"][0]["title"] is None


def test_F6(lib):
    m = lib.member()
    for w in "abaca":
        lib.loan(m, work=w)
    lib.catalogue.requests.clear(); assert get(lib, m).status == 200
    assert [sorted(r) for r in lib.catalogue.requests] == [["a", "b", "c"]]


def test_F7():
    lib = Library(max_loans=200); m = lib.member()
    ids = [lib.loan(m, work=f"w{i}")["id"] for i in range(120)]
    for n, i in enumerate(ids):
        lib.db.execute("UPDATE loans SET due_on = ? WHERE id = ?", (f"2026-11-{1 + (n * 7) % 28:02d}", i))
    seen, q, lib.catalogue.requests = [], {}, []
    for _ in range(5):
        r = get(lib, m, **q); assert r.status == 200 and len(r.data["items"]) <= 50
        assert all(i.get("title") for i in r.data["items"])
        seen += [i["id"] for i in r.data["items"]]
        if r.data["next"] is None:
            break
        q = {"after": r.data["next"]}
    assert sorted(seen) == sorted(ids)


def test_F8(lib):
    m = lib.member(); loan = lib.loan(m)
    item = get(lib, m).data["items"][0]
    assert all(item[k] == loan[k] for k in ("id", "member_id", "copy_id", "borrowed_at", "due_on", "returned_at"))


def test_F9(lib):
    m = lib.member(); loan = lib.loan(m, work="a")
    r = lib.api.get(f"/loans/{loan['id']}", member=m).data
    assert (r.get("title"), r.get("author")) == ("Title of a", "Author of a")
