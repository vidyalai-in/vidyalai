def bulk(lib, ids, **who):
    return lib.api.post("/returns/bulk", {"copy_ids": ids}, **(who or {"staff": "s1"}))


def results(reply):
    return {i["copy_id"]: i["result"] for i in reply.data["items"]}


def test_F1(lib):
    m = lib.member(); loans = [lib.loan(m, work=w) for w in "abc"]
    r = bulk(lib, [l["copy_id"] for l in loans])
    assert r.status == 200 and list(results(r).items()) == [(l["copy_id"], "returned") for l in loans]
    assert lib.api.get(f"/members/{m}/loans", member=m).data["items"] == []


def test_F2(lib):
    loan = lib.loan(lib.member())
    r = bulk(lib, [999, loan["copy_id"]])
    assert r.status == 200 and results(r) == {999: "unknown_copy", loan["copy_id"]: "returned"}


def test_F3(lib):
    m = lib.member(); loan = lib.loan(m)          # due Monday 26 October
    lib.clock.advance(days=28)                     # Monday 2 November: the last open day was Saturday the 31st
    assert bulk(lib, [loan["copy_id"]]).status == 200
    assert lib.balance(m) == 5 * 25


def test_F4(lib):
    c = lib.loan(lib.member())["copy_id"]
    r = bulk(lib, [c, c])
    assert r.status == 200 and [i["copy_id"] for i in r.data["items"]] == [c]
    assert r.data["items"][0]["result"] == "returned"


def test_F5(lib):
    idle, gone = lib.copy("a"), lib.copy("b")
    lib.db.execute("UPDATE copies SET status = 'missing' WHERE id = ?", (gone,))
    r = bulk(lib, [idle, gone])
    assert r.status == 200 and set(results(r).values()) == {"not_on_loan"}
    assert lib.api.get(f"/copies/{gone}", staff="s1").data["status"] == "available"


def test_F6(lib):
    a, b = lib.member(), lib.member(); loan = lib.loan(a); lib.hold(b)
    assert bulk(lib, [loan["copy_id"]]).status == 200
    assert lib.api.get(f"/members/{b}/holds", member=b).data["items"][0]["status"] == "ready"


def test_F7(lib):
    a, b = lib.member(), lib.member(); one, two = lib.loan(a, work="w1"), lib.loan(a, work="w2"); lib.hold(b, "w1")
    r = bulk(lib, [one["copy_id"], two["copy_id"]])
    assert [i.get("for_hold") for i in r.data["items"]] == [True, False]


def test_F8(lib):
    m = lib.member(); loans = [lib.loan(m, work=w) for w in "ab"]
    bulk(lib, [l["copy_id"] for l in loans])
    rows = lib.rows("SELECT entity_id FROM audit_log WHERE entity = 'loan'")
    assert sorted(r["entity_id"] for r in rows) == sorted(l["id"] for l in loans)


def test_F9(lib):
    c = lib.loan(lib.member())["copy_id"]
    assert bulk(lib, [c] + list(range(1000, 1100))).status == 400
    assert lib.api.get(f"/copies/{c}", staff="s1").data["status"] == "on_loan"
    assert bulk(lib, [c] + list(range(1000, 1099))).status == 200


def test_F10(lib):
    m = lib.member()
    assert bulk(lib, [1], member=m).status == 403
    assert [bulk(lib, x).status for x in (None, "1", ["1"], [1.5])] == [400] * 4
