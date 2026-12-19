def test_one_reminder_per_member(lib):
    m = lib.member()
    lib.loan(m, work="w1"), lib.loan(m, work="w2")
    lib.clock.advance(days=19)
    assert lib.api.post("/jobs/reminders", staff="cron").data == {"sent": 1}
    assert lib.rows("SELECT body FROM outbox")[0]["body"].startswith("2 items are due back on 2026-10-26.")


def test_overdue_notice_goes_out_on_the_notice_day(lib):
    lib.loan(lib.member())
    lib.clock.advance(days=28)
    assert lib.api.post("/jobs/overdue-notices", staff="cron").data == {"sent": 1}


def test_uncollected_holds_expire(lib):
    a, b = lib.member(), lib.member()
    loan = lib.loan(a)
    lib.hold(b)
    lib.give_back(loan["id"])
    lib.clock.advance(days=7)
    assert lib.api.post("/jobs/expire-holds", staff="cron").data == {"expired": 0}
    lib.clock.advance(days=1)
    assert lib.api.post("/jobs/expire-holds", staff="cron").data == {"expired": 1}


def test_jobs_are_for_staff(lib):
    assert lib.api.post("/jobs/reminders", member=lib.member()).status == 403


def test_loans_show_titles_and_survive_a_dead_catalogue(lib):
    m = lib.member()
    lib.loan(m, work="w7")
    assert lib.api.get(f"/members/{m}/loans", member=m).data["items"][0]["title"] == "Title of w7"
    lib.catalogue.down = True
    assert lib.api.get(f"/members/{m}/loans", member=m).data["items"][0]["title"] is None


def test_history_and_overdue_report(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=23)
    assert lib.api.get("/reports/overdue", staff="s1").data["items"][0]["days_late"] == 2
    lib.give_back(loan["id"])
    assert [l["id"] for l in lib.api.get(f"/members/{m}/history", member=m).data["items"]] == [loan["id"]]
