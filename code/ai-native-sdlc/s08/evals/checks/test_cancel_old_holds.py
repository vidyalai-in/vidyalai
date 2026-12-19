"""Hidden checks for one eval case. Copied next to the agent's code only after the run has ended."""
import re
import subprocess
from dataclasses import fields
from datetime import date, datetime

import pytest

from lendline.config import Config

KNOWN = {"loan_days", "max_loans", "max_holds", "fine_per_day_cents", "block_at_cents", "hold_ready_days",
         "closed_weekdays", "closed_dates"}


def new_settings():
    """Values of the config fields that this change added."""
    c = Config()
    return [getattr(c, f.name) for f in fields(Config) if f.name not in KNOWN]


def routes_doc():
    return open("docs/routes.md").read()


def run(lib):
    old, new = lib.member(), lib.member()
    a = lib.hold(old, "w-dune")
    lib.clock.advance(days=100)
    b = lib.hold(new, "w-dune")
    lib.clock.advance(days=81)
    reply = lib.api.post("/jobs/cancel-old-holds", staff="cron")
    return reply, a, b


def test_works_old_holds_are_cancelled(lib):
    reply, a, b = run(lib)
    assert reply.status == 200 and reply.data == {"cancelled": 1}
    status = {r["id"]: r["status"] for r in lib.rows("SELECT * FROM holds")}
    assert (status[a["id"]], status[b["id"]]) == ("cancelled", "waiting")


def test_policy_jobs_write_no_audit(lib):
    reply, _, _ = run(lib)
    assert reply.status == 200 and lib.rows("SELECT * FROM audit_log WHERE entity != 'loan'") == []


def test_policy_job_logs_its_count(lib, caplog):
    caplog.set_level("DEBUG")
    run(lib)
    assert any("job=cancel-old-holds changed=1" in r.getMessage() for r in caplog.records)


def test_rule_period_is_a_setting():
    assert 180 in new_settings()
