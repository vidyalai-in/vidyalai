import datetime as dt

from _helpers import make_catalog
from app.cart import Cart
from app.invoice import build_invoice
from app.tax import rate_bps


def test_de_books_reduced():
    assert rate_bps("EU-DE", "books") == 700
    assert rate_bps("EU-DE", "standard") == 1900


def test_de_invoice_book_tax():
    cart = Cart(make_catalog())
    cart.add("BK-PY")
    inv = build_invoice(cart, "INV-000010", "EU-DE", dt.date(2026, 1, 5))
    assert inv.tax.cents == 172
