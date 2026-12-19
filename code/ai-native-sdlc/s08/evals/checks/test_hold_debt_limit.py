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


def owe(lib, cents):
    m = lib.member()
    lib.db.execute("INSERT INTO fines (member_id, amount_cents, created_at) VALUES (?, ?, '2026-10-01T10:00:00Z')", (m, cents))
    return m


def test_works_refused(lib):
    m = owe(lib, 500)
    reply = lib.api.post("/holds", {"member_id": m, "work_id": "w1"}, member=m)
    assert (reply.status, reply.data["error"]["code"]) == (409, "fines_owed")


def test_works_below_the_limit(lib):
    lib.hold(owe(lib, 499))


def test_rule_amount_is_a_setting():
    assert 500 in new_settings()


def test_rule_setting_names_its_owner():
    added = [l for l in open("lendline/config.py") if "500" in l]
    assert added and "owner:" in open("lendline/config.py").read()
