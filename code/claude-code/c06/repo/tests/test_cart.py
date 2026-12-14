import pytest

from app.cart import Cart
from app.errors import NotFoundError, ValidationError


def test_add_merges_lines(catalog):
    cart = Cart(catalog)
    cart.add("PEN-01", 2)
    cart.add("PEN-01")
    assert len(cart.lines) == 1
    assert cart.lines[0].qty == 3


def test_subtotal(catalog):
    cart = Cart(catalog)
    cart.add("PEN-01", 2)
    cart.add("NB-A5")
    assert cart.subtotal().cents == 2 * 150 + 899


def test_unknown_sku(catalog):
    with pytest.raises(NotFoundError):
        Cart(catalog).add("NOPE")


def test_set_qty_zero_removes(catalog):
    cart = Cart(catalog)
    cart.add("NB-A5", 3)
    cart.set_qty("NB-A5", 0)
    assert cart.is_empty()


def test_bad_qty(catalog):
    with pytest.raises(ValidationError):
        Cart(catalog).add("PEN-01", 0)
