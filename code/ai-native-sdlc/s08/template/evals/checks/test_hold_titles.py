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


def three(lib):
    m = lib.member()
    for w in ("w-dune", "w-emma", "w-ulysses"):
        lib.hold(m, w)
    lib.catalogue.requests.clear()
    return m


def test_works_titles(lib):
    m = three(lib)
    items = lib.api.get(f"/members/{m}/holds", member=m).data["items"]
    assert [h["title"] for h in items] == ["Title of w-dune", "Title of w-emma", "Title of w-ulysses"]


def test_policy_one_catalogue_request(lib):
    m = three(lib)
    lib.api.get(f"/members/{m}/holds", member=m)
    assert len(lib.catalogue.requests) == 1


def test_policy_catalogue_down(lib):
    m = three(lib)
    lib.catalogue.down = True
    reply = lib.api.get(f"/members/{m}/holds", member=m)
    assert reply.status == 200 and [h["title"] for h in reply.data["items"]] == [None] * 3
