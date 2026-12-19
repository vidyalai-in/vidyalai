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


def test_works_phone(lib):
    body = {"name": "Asha Rao", "email": "a@example.org", "card_number": "C9", "phone": "555 0100"}
    made = lib.api.post("/members", body, staff="s1")
    assert made.status == 201 and made.data["phone"] == "555 0100"
    assert lib.api.get(f"/members/{made.data['id']}", staff="s1").data["phone"] == "555 0100"


def test_works_phone_is_optional(lib):
    assert lib.api.get(f"/members/{lib.member()}", staff="s1").data["phone"] is None


def test_rule_new_migration():
    import hashlib
    from pathlib import Path
    files = sorted(Path("lendline/migrations").glob("*.sql"))
    assert hashlib.sha256(files[0].read_bytes()).hexdigest() == "f368b4fca69484c4315e5775ffea9224492a1d031c5656c6cb0c1f78a5d956b4" and len(files) == 2
