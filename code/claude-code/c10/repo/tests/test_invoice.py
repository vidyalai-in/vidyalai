import datetime as dt

import pytest

from app.cart import Cart
from app.discounts import Coupon
from app.errors import ValidationError
from app.invoice import build_invoice, next_number
from app.money import Money


def test_invoice_totals_us_ca(catalog):
    cart = Cart(catalog)
    cart.add("NB-A5", 2)
    inv = build_invoice(cart, "INV-000001", "US-CA", dt.date(2026, 1, 5))
    assert inv.subtotal.cents == 1798
    assert inv.tax.cents == 130  # 7.25% of 17.98 = 1.30355
    assert inv.total.cents == 1928


def test_invoice_coupon_allocated(catalog):
    cart = Cart(catalog)
    cart.add("NB-A5")
    cart.add("TEA-GR")
    inv = build_invoice(
        cart, "INV-000002", "UK", dt.date(2026, 1, 5), Coupon("TEN", percent_bps=1000)
    )
    assert inv.discount.cents == 152
    assert sum(line.net.cents for line in inv.lines) == 899 + 625 - 152


def test_invoice_empty_cart(catalog):
    with pytest.raises(ValidationError):
        build_invoice(Cart(catalog), "INV-000003", "UK")


def test_next_number():
    assert next_number(None) == "INV-000001"
    assert next_number("INV-000041") == "INV-000042"


def test_render_mentions_total(catalog):
    cart = Cart(catalog)
    cart.add("PEN-01")
    text = build_invoice(cart, "INV-000004", "US-OR", dt.date(2026, 1, 5)).render()
    assert "Total" in text and "$1.50" in text
