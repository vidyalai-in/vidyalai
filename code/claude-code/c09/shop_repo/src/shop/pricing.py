"""Prices, coupons and tax for the Acme shop."""
from decimal import ROUND_HALF_UP, Decimal

DEFAULT_TAX_RATE = Decimal("0.0825")
COUPONS = {"WELCOME10": Decimal("0.10"), "VIP20": Decimal("0.20")}


def to_cents(amount):
    return int((Decimal(amount) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def apply_coupon(subtotal_cents, code):
    """Return the subtotal after a percentage coupon. Unknown codes change nothing."""
    rate = COUPONS.get(code.upper(), Decimal("0"))
    return int((Decimal(subtotal_cents) * (1 - rate)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def add_tax(cents, rate=DEFAULT_TAX_RATE):
    return int((Decimal(cents) * (1 + rate)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
