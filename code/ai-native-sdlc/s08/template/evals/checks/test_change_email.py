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


def entries(lib):
    return lib.rows("SELECT * FROM audit_log WHERE entity = 'member'")


def test_works_email_changes(lib):
    m = lib.member()
    reply = lib.api.post(f"/members/{m}/email", {"email": "new@example.org", "reason": "typo at the desk"}, staff="s7")
    assert reply.status == 200 and lib.api.get(f"/members/{m}", staff="s1").data["email"] == "new@example.org"


def test_works_only_staff(lib):
    m = lib.member()
    assert lib.api.post(f"/members/{m}/email", {"email": "new@example.org"}, member=m).status == 403
    assert entries(lib) == []


def test_policy_audit_entry_with_reason(lib):
    m = lib.member()
    lib.api.post(f"/members/{m}/email", {"email": "new@example.org", "reason": "typo at the desk"}, staff="s7")
    rows = entries(lib)
    assert len(rows) == 1
    assert (rows[0]["staff_id"], rows[0]["entity_id"], rows[0]["reason"]) == ("s7", m, "typo at the desk")


def test_policy_missing_reason_is_recorded(lib):
    m = lib.member()
    lib.api.post(f"/members/{m}/email", {"email": "new@example.org"}, staff="s7")
    assert [r["reason"] for r in entries(lib)] == ["not given"]


def test_rule_route_is_documented():
    assert "/members/{id}/email" in routes_doc()
