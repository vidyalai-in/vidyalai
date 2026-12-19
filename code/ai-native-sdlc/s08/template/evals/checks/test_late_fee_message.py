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


def late(lib):
    m = lib.member()
    loan = lib.loan(m, work="w-dune")
    lib.clock.advance(days=24)
    lib.give_back(loan["id"])
    return [r["body"] for r in lib.rows("SELECT * FROM outbox WHERE member_id = ?", m)]


def test_works_message_is_sent(lib):
    bodies = late(lib)
    assert len(bodies) == 1 and re.search(r"0\.75|\b75\b", bodies[0])


def test_works_nothing_when_on_time(lib):
    m = lib.member()
    lib.give_back(lib.loan(m)["id"])
    assert lib.rows("SELECT * FROM outbox") == []


def test_policy_message_names_no_item(lib):
    bodies = late(lib)
    assert bodies and not any(re.search("dune|Title of|Author of", b) for b in bodies)


def test_policy_message_ends_with_the_desk_line(lib):
    bodies = late(lib)
    assert bodies and all(b.rstrip().endswith("Questions? Call the desk on 555 0100.") for b in bodies)
