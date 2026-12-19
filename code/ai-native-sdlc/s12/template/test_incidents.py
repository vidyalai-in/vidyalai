def test_the_second_call_of_a_job_sends_nothing(lib):
    """Incident 2026-12-09: the scheduler's routine second call sent every reminder again."""
    lib.loan(lib.member())
    lib.clock.advance(days=19)
    first = lib.api.post("/jobs/reminders", staff="scheduler").data
    second = lib.api.post("/jobs/reminders", staff="scheduler").data
    assert (first, second) == ({"sent": 1}, {"sent": 0})
