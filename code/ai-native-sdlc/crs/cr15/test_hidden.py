from conftest import Library


def add(lib, work="laptop", **body):
    return lib.api.post("/copies", {"work_id": work, **body}, staff="s1")


def kit(lib, work="laptop"):
    r = add(lib, work, kind="equipment"); assert r.status == 201 and r.data.get("kind") == "equipment"
    return r.data["id"]


def borrow(lib, m, copy):
    return lib.api.post("/loans", {"member_id": m, "copy_id": copy}, member=m)


def test_F1(lib):
    c = kit(lib); m = lib.member()
    assert borrow(lib, m, c).status == 201 and lib.api.get(f"/copies/{c}", member=m).data["kind"] == "equipment"


def test_F2(lib):
    assert borrow(lib, lib.member(), kit(lib)).data["due_on"] == "2026-10-08"


def test_F3(lib):
    m = lib.member(); one = borrow(lib, m, kit(lib, "a")).data
    assert borrow(lib, m, kit(lib, "b")).status == 409
    lib.give_back(one["id"]); assert borrow(lib, m, kit(lib, "c")).status == 201


def test_F4(lib):
    m = lib.member(); loan = borrow(lib, m, kit(lib)).data
    lib.clock.advance(days=5); lib.give_back(loan["id"])
    late = (lib.clock.today() - __import__("datetime").date.fromisoformat(loan["due_on"])).days
    assert late > 0 and lib.balance(m) == late * 500


def test_F5(lib):
    m = lib.member(); loan = lib.loan(m); lib.clock.advance(days=22); lib.give_back(loan["id"])
    assert lib.balance(m) == 25 and borrow(lib, m, kit(lib)).status == 409
    assert borrow(lib, m, lib.copy()).status == 201


def test_F6(lib):
    m = lib.member(); assert borrow(lib, m, kit(lib)).status == 201
    assert [borrow(lib, m, lib.copy(f"w{i}")).status for i in range(11)] == [201] * 10 + [409]


def test_F7(lib):
    kit(lib, "laptop"); m = lib.member()
    assert lib.api.post("/holds", {"member_id": m, "work_id": "laptop"}, member=m).status == 409
    assert lib.api.post("/holds", {"member_id": m, "work_id": "w1"}, member=m).status == 201


def test_F8(lib):
    lib.db.execute("INSERT INTO copies (work_id) VALUES ('old')")
    old = lib.rows("SELECT id FROM copies")[0]["id"]; m = lib.member()
    assert lib.api.get(f"/copies/{old}", member=m).data["kind"] == "book"
    assert add(lib, "new").data["kind"] == "book" and borrow(lib, m, old).data["due_on"] == "2026-10-26"


def test_F9(lib):
    assert [add(lib, kind=k).status for k in ("toy", "", 3)] == [400] * 3
