import pytest

from app.errors import InsufficientStockError
from app.inventory import Inventory


def test1():
    inv = Inventory()
    inv.set_stock("PEN-01", 10)
    inv.reserve("PEN-01", 4)
    assert inv.available("PEN-01") == 6


def test2():
    inv = Inventory()
    inv.set_stock("PEN-01", 3)
    with pytest.raises(InsufficientStockError):
        inv.reserve("PEN-01", 4)


def testCommit():
    inv = Inventory()
    inv.set_stock("PEN-01", 10)
    inv.reserve("PEN-01", 4)
    inv.commit("PEN-01", 4)
    assert inv.on_hand("PEN-01") == 6
    assert inv.reserved("PEN-01") == 0


def testRelease():
    inv = Inventory()
    inv.set_stock("PEN-01", 10)
    inv.reserve("PEN-01", 4)
    inv.release("PEN-01", 4)
    assert inv.available("PEN-01") == 10
