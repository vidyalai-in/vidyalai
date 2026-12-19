def test_returned_copy_goes_to_the_first_hold(lib):
    a, b, c = lib.member(), lib.member(), lib.member()
    loan = lib.loan(a)
    first, second = lib.hold(b), lib.hold(c)
    lib.give_back(loan["id"])
    assert lib.api.get(f"/members/{b}/holds", member=b).data["items"][0]["status"] == "ready"
    assert lib.api.get(f"/members/{c}/holds", member=c).data["items"][0]["status"] == "waiting"
    assert [r["member_id"] for r in lib.rows("SELECT * FROM outbox")] == [b]


def test_a_kept_copy_is_only_for_the_member_who_asked(lib):
    a, b, c = lib.member(), lib.member(), lib.member()
    loan = lib.loan(a)
    lib.hold(b)
    lib.give_back(loan["id"])
    assert lib.api.post("/loans", {"member_id": c, "copy_id": loan["copy_id"]}, member=c).status == 409
    lib.loan(b, loan["copy_id"])
    assert lib.api.get(f"/members/{b}/holds", member=b).data["items"] == []


def test_cancelling_a_ready_hold_passes_the_copy_on(lib):
    a, b, c = lib.member(), lib.member(), lib.member()
    loan = lib.loan(a)
    first, _ = lib.hold(b), lib.hold(c)
    lib.give_back(loan["id"])
    assert lib.api.delete(f"/holds/{first['id']}", member=b).data["status"] == "cancelled"
    assert lib.api.get(f"/members/{c}/holds", member=c).data["items"][0]["status"] == "ready"


def test_one_hold_per_work(lib):
    m = lib.member()
    lib.hold(m)
    assert lib.api.post("/holds", {"member_id": m, "work_id": "w1"}, member=m).status == 409
