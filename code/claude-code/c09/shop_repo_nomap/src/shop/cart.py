"""A shopping cart that totals line items with an optional coupon."""
from .pricing import add_tax, apply_coupon


class Cart:
    def __init__(self):
        self.lines = []

    def add(self, sku, unit_cents, qty=1):
        self.lines.append((sku, unit_cents, qty))

    def count(self):
        return sum(q for _, _, q in self.lines)

    def total(self, coupon=None):
        subtotal = sum(c * q for _, c, q in self.lines)
        if coupon:
            subtotal = apply_coupon(subtotal, coupon)
        return add_tax(subtotal)
