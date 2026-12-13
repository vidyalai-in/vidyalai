import logging

from app.inventory import Inventory


def test_reorder_warning_logged(caplog):
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="shopbill")
    inv = Inventory()
    inv.set_stock("PEN-01", 10)
    inv.set_reorder_level("PEN-01", 5)
    inv.reserve("PEN-01", 4)
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]
    inv.reserve("PEN-01", 2)
    warn = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert warn and "PEN-01" in warn[-1].getMessage() and "4" in warn[-1].getMessage()
    assert inv.available("PEN-01") == 4


def test_default_level_zero_no_warning(caplog):
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="shopbill")
    inv = Inventory()
    inv.set_stock("NB-A5", 3)
    inv.reserve("NB-A5", 3)
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]
