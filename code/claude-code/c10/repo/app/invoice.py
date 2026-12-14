"""Invoices built from carts."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from app.cart import Cart
from app.discounts import Coupon, discount_for
from app.errors import ValidationError
from app.log import get_logger
from app.money import Money
from app.tax import tax_for

log = get_logger(__name__)


@dataclass
class InvoiceLine:
    """One billed line.

    Attributes:
        sku: Product SKU.
        description: Text printed on the invoice.
        qty: Units billed.
        unit_price: Price per unit.
        net: Line amount after its share of the discount.
        tax: Tax on the net amount.
    """

    sku: str
    description: str
    qty: int
    unit_price: Money
    net: Money
    tax: Money


@dataclass
class Invoice:
    """A finalized bill.

    Attributes:
        number: Invoice number, for example "INV-000042".
        issued_on: Issue date.
        region: Tax region used.
        lines: Billed lines.
        subtotal: Sum of line amounts before discount.
        discount: Total discount.
        coupon_code: The applied coupon code, if any.
    """

    number: str
    issued_on: dt.date
    region: str
    lines: list[InvoiceLine] = field(default_factory=list)
    subtotal: Money = None
    discount: Money = None
    coupon_code: str | None = None

    @property
    def currency(self) -> str:
        return self.subtotal.currency

    @property
    def tax(self) -> Money:
        """Total tax over all lines."""
        total = Money.zero(self.currency)
        for line in self.lines:
            total = total + line.tax
        return total

    @property
    def total(self) -> Money:
        """Amount due: subtotal minus discount plus tax."""
        return self.subtotal - self.discount + self.tax

    def render(self) -> str:
        """Render a plain-text invoice.

        Returns:
            str: the invoice as fixed-width text.
        """
        out = [
            f"Invoice {self.number}  {self.issued_on.isoformat()}  ({self.region})",
            "",
        ]
        for line in self.lines:
            out.append(
                f"{line.qty:>3} x {line.description[:30]:<30} {line.unit_price.format():>12} {line.net.format():>12}"
            )
        out.append("")
        out.append(f"{'Subtotal':>48} {self.subtotal.format():>12}")
        if not self.discount.is_zero():
            label = f"Discount ({self.coupon_code})" if self.coupon_code else "Discount"
            out.append(f"{label:>48} {(-self.discount).format():>12}")
        out.append(f"{'Tax':>48} {self.tax.format():>12}")
        out.append(f"{'Total':>48} {self.total.format():>12}")
        return "\n".join(out)


def _allocate(discount: Money, amounts: list[Money]) -> list[Money]:
    """Split a discount across lines in proportion to their amounts; leftover cents go to the first lines."""
    total = sum(a.cents for a in amounts)
    if total == 0:
        return [Money.zero(discount.currency) for _ in amounts]
    shares = [discount.cents * a.cents // total for a in amounts]
    left = discount.cents - sum(shares)
    for i in range(left):
        shares[i % len(shares)] += 1
    return [Money(s, discount.currency) for s in shares]


def build_invoice(
    cart: Cart,
    number: str,
    region: str,
    issued_on: dt.date | None = None,
    coupon: Coupon | None = None,
) -> Invoice:
    """Build an invoice from a cart.

    The coupon discount is allocated across lines in proportion to their amounts, and tax
    is computed per line on the discounted amount.

    Args:
        cart: A non-empty cart.
        number: Invoice number.
        region: Tax region, a key of app.tax.RATES.
        issued_on: Issue date; defaults to today.
        coupon: Optional coupon to apply.

    Returns:
        Invoice: the built invoice.

    Raises:
        ValidationError: if the cart is empty.
    """
    if cart.is_empty():
        raise ValidationError("cannot invoice an empty cart")
    subtotal = cart.subtotal()
    discount = (
        discount_for(coupon, subtotal) if coupon else Money.zero(subtotal.currency)
    )
    shares = _allocate(discount, [line.amount for line in cart.lines])
    lines = []
    for line, share in zip(cart.lines, shares):
        net = line.amount - share
        lines.append(
            InvoiceLine(
                line.sku,
                line.name,
                line.qty,
                line.unit_price,
                net,
                tax_for(net, region, line.tax_class),
            )
        )
    inv = Invoice(
        number,
        issued_on or dt.date.today(),
        region,
        lines,
        subtotal,
        discount,
        coupon.code if coupon else None,
    )
    log.info("built invoice %s total %s", number, inv.total)
    return inv


def next_number(previous: str | None) -> str:
    """Return the invoice number after `previous` ("INV-000001" if None)."""
    if previous is None:
        return "INV-000001"
    n = int(previous.split("-")[1]) + 1
    return f"INV-{n:06d}"
