"""Shopping carts."""

from __future__ import annotations

from dataclasses import dataclass

from app.catalog import Catalog
from app.errors import ValidationError
from app.money import Money


@dataclass
class LineItem:
    """One product line in a cart.

    Attributes:
        sku: Product SKU.
        name: Product name at the time it was added.
        unit_price: Price per unit at the time it was added.
        qty: Number of units, at least 1.
        tax_class: The product's tax class.
    """

    sku: str
    name: str
    unit_price: Money
    qty: int
    tax_class: str = "standard"

    @property
    def amount(self) -> Money:
        """Line total before discounts and tax."""
        return self.unit_price * self.qty


class Cart:
    """A customer's cart: an ordered set of line items in one currency."""

    def __init__(self, catalog: Catalog, currency: str | None = None):
        self.catalog = catalog
        self.currency = currency or catalog.currency
        self._lines: dict[str, LineItem] = {}

    def add(self, sku: str, qty: int = 1) -> LineItem:
        """Add units of a product, merging with an existing line.

        Args:
            sku: Product SKU.
            qty: Units to add.

        Returns:
            LineItem: the updated line.

        Raises:
            ValidationError: if qty is not positive.
            NotFoundError: if the SKU is not in the catalog.
        """
        if qty < 1:
            raise ValidationError("quantity must be at least 1")
        product = self.catalog.get(sku)
        line = self._lines.get(sku)
        if line is None:
            line = LineItem(sku, product.name, product.price, 0, product.tax_class)
            self._lines[sku] = line
        line.qty += qty
        return line

    def set_qty(self, sku: str, qty: int) -> None:
        """Set a line's quantity; zero removes the line.

        Args:
            sku: Product SKU already in the cart.
            qty: New quantity.
        """
        if qty < 0:
            raise ValidationError("quantity cannot be negative")
        if sku not in self._lines:
            raise ValidationError(f"{sku} is not in the cart")
        if qty == 0:
            del self._lines[sku]
        else:
            self._lines[sku].qty = qty

    def remove(self, sku: str) -> None:
        """Remove a line if present."""
        self._lines.pop(sku, None)

    @property
    def lines(self) -> list[LineItem]:
        """Line items in the order they were first added."""
        return list(self._lines.values())

    def item_count(self) -> int:
        """Total units across all lines."""
        return sum(line.qty for line in self._lines.values())

    def subtotal(self) -> Money:
        """Sum of line amounts before discounts and tax.

        Returns:
            Money: the subtotal (zero for an empty cart).
        """
        total = Money.zero(self.currency)
        for line in self._lines.values():
            total = total + line.amount
        return total

    def is_empty(self) -> bool:
        return not self._lines
