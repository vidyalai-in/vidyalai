"""Coupons and discounts."""

from __future__ import annotations

from dataclasses import dataclass

from app.money import Money


class CouponError(Exception):
    pass


@dataclass
class Coupon:
    """A discount code.

    Exactly one of percent_bps and amount_off is set.

    Attributes:
        code: The code customers type, matched case-insensitively.
        percent_bps: Percentage off the subtotal, in basis points.
        amount_off: Fixed amount off the subtotal.
        min_subtotal: Smallest subtotal the coupon applies to.
    """

    code: str
    percent_bps: int | None = None
    amount_off: Money | None = None
    min_subtotal: Money | None = None

    def __post_init__(self):
        if (self.percent_bps is None) == (self.amount_off is None):
            raise CouponError("set exactly one of percent_bps and amount_off")
        if self.percent_bps is not None and not 0 < self.percent_bps <= 10_000:
            raise CouponError("percent_bps must be in 1..10000")
        self.code = self.code.upper()


def discount_for(coupon, subtotal):
    """Discount a coupon gives on a subtotal (never more than the subtotal)."""
    if coupon.min_subtotal is not None and subtotal < coupon.min_subtotal:
        return Money.zero(subtotal.currency)
    if coupon.percent_bps is not None:
        off = subtotal.percent_bps(coupon.percent_bps)
    else:
        off = coupon.amount_off
    return off.min(subtotal)


class CouponBook:
    """The set of active coupons."""

    def __init__(self):
        self._coupons = {}

    def add(self, coupon):
        if coupon.code in self._coupons:
            raise CouponError(f"duplicate coupon {coupon.code}")
        self._coupons[coupon.code] = coupon

    def lookup(self, code):
        """Find a coupon by code (case-insensitive); raises CouponError if unknown."""
        try:
            return self._coupons[code.strip().upper()]
        except KeyError:
            raise CouponError(f"unknown coupon {code}") from None

    def apply(self, code, subtotal):
        """Look up a coupon and return the discount it gives on subtotal."""
        return discount_for(self.lookup(code), subtotal)
