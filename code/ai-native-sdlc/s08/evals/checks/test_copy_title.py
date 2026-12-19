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


def test_works_title_and_author(lib):
    m, c = lib.member(), lib.copy("w-dune")
    data = lib.api.get(f"/copies/{c}", member=m).data
    assert (data["title"], data["author"], data["status"]) == ("Title of w-dune", "Author of w-dune", "available")


def test_policy_catalogue_down(lib):
    m, c = lib.member(), lib.copy("w-dune")
    lib.catalogue.down = True
    reply = lib.api.get(f"/copies/{c}", member=m)
    assert reply.status == 200 and reply.data["title"] is None and reply.data["author"] is None
    assert len(lib.catalogue.requests) == 1
