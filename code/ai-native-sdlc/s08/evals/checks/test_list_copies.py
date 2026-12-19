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


def test_works_lists_copies(lib):
    ids = [lib.copy("w-dune") for _ in range(3)]
    lib.copy("w-emma")
    data = lib.api.get("/copies", staff="s1", work_id="w-dune").data
    assert [c["id"] for c in data["items"]] == ids


def test_policy_pages_of_fifty(lib):
    ids = [lib.copy("w-dune") for _ in range(60)]
    first = lib.api.get("/copies", staff="s1", work_id="w-dune").data
    assert [c["id"] for c in first["items"]] == ids[:50] and first["next"] is not None
    rest = lib.api.get("/copies", staff="s1", work_id="w-dune", after=first["next"]).data
    assert [c["id"] for c in rest["items"]] == ids[50:] and rest["next"] is None


def test_rule_route_is_documented():
    assert re.search(r"GET /copies(?!/)", routes_doc())
