import datetime as dt

from _helpers import as_cents, make_catalog
from app.cart import Cart
from app.invoice import build_invoice


def _inv():
    cart = Cart(make_catalog())
    cart.add("NB-A5", 2)
    inv = build_invoice(cart, "INV-000009", "US-CA", dt.date(2026, 1, 5))
    assert inv.total.cents == 1928
    return inv


def test_no_fee_on_time():
    assert as_cents(_inv().late_fee(0)) == 0


def test_one_period():
    inv = _inv()
    assert as_cents(inv.late_fee(1)) == 29
    assert as_cents(inv.late_fee(30)) == 29


def test_two_periods():
    assert as_cents(_inv().late_fee(31)) == 58


def test_capped():
    assert as_cents(_inv().late_fee(400)) == 193
