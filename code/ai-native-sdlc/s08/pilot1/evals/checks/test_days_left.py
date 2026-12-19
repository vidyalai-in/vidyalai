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


def test_works_days_left(lib):
    m = lib.member()
    loan = lib.loan(m)
    assert loan["days_left"] == 21
    lib.clock.advance(days=24)
    assert lib.api.get(f"/loans/{loan['id']}", member=m).data["days_left"] == -3
    assert lib.api.get(f"/members/{m}/loans", member=m).data["items"][0]["days_left"] == -3
    assert lib.give_back(loan["id"])["days_left"] is None


def test_works_fine_unchanged(lib):
    m = lib.member()
    loan = lib.loan(m)
    lib.clock.advance(days=24)
    lib.give_back(loan["id"])
    assert lib.balance(m) == 75
