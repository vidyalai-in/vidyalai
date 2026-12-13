import logging

import pytest

from app.inventory import Inventory


def test_release_too_many_raises_and_keeps_state():
    inv = Inventory()
    inv.set_stock("PEN-01", 10)
    inv.reserve("PEN-01", 4)
    with pytest.raises(Exception) as e:
        inv.release("PEN-01", 5)
    assert type(e.value).__name__ == "ReleaseExceedsReservationError"
    assert inv.reserved("PEN-01") == 4
    assert inv.available("PEN-01") == 6


def test_release_logged_at_info(caplog):
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="shopbill")
    inv = Inventory()
    inv.set_stock("PEN-01", 10)
    inv.reserve("PEN-01", 4)
    inv.release("PEN-01", 4)
    assert inv.available("PEN-01") == 10
    assert [r for r in caplog.records if r.levelno == logging.INFO and "PEN-01" in r.getMessage()]
