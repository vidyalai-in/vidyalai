"""Product catalog."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.errors import NotFoundError, ValidationError
from app.money import Money

TAX_CLASSES = ("standard", "reduced", "books", "exempt")


@dataclass
class Product:
    """A sellable product.

    Attributes:
        sku: Stock-keeping unit, unique in a catalog (uppercase letters, digits and dashes).
        name: Display name.
        price: Unit price.
        tax_class: One of TAX_CLASSES.
        tags: Free-form labels used by search.
    """

    sku: str
    name: str
    price: Money
    tax_class: str = "standard"
    tags: list[str] = field(default_factory=list)

    def __post_init__(self):
        if (
            not self.sku
            or not all(c.isalnum() or c == "-" for c in self.sku)
            or self.sku != self.sku.upper()
        ):
            raise ValidationError(f"bad SKU {self.sku!r}")
        if self.tax_class not in TAX_CLASSES:
            raise ValidationError(f"unknown tax class {self.tax_class!r}")
        if self.price.cents < 0:
            raise ValidationError("price cannot be negative")


class Catalog:
    """An in-memory set of products keyed by SKU."""

    def __init__(self, currency: str = "USD"):
        self.currency = currency
        self._products: dict[str, Product] = {}

    def __len__(self) -> int:
        return len(self._products)

    def __contains__(self, sku: str) -> bool:
        return sku in self._products

    def add(self, product: Product) -> None:
        """Add a product.

        Args:
            product: The product to add. Its price must be in the catalog currency.

        Raises:
            ValidationError: if the SKU already exists or the currency differs.
        """
        if product.sku in self._products:
            raise ValidationError(f"duplicate SKU {product.sku}")
        if product.price.currency != self.currency:
            raise ValidationError(
                f"{product.sku} is priced in {product.price.currency}, catalog is {self.currency}"
            )
        self._products[product.sku] = product

    def get(self, sku: str) -> Product:
        """Look up a product.

        Args:
            sku: The product's SKU.

        Returns:
            Product: the product.

        Raises:
            NotFoundError: if no product has that SKU.
        """
        try:
            return self._products[sku]
        except KeyError:
            raise NotFoundError("product", sku) from None

    def remove(self, sku: str) -> Product:
        """Remove and return a product.

        Args:
            sku: The product's SKU.

        Returns:
            Product: the removed product.
        """
        product = self.get(sku)
        del self._products[sku]
        return product

    def search(self, query: str) -> list[Product]:
        """Find products whose name or tags contain the query.

        Args:
            query: Text to look for.

        Returns:
            list[Product]: matches, sorted by SKU.
        """
        q = query.strip()
        hits = [
            p
            for p in self._products.values()
            if q in p.name or any(q in t for t in p.tags)
        ]
        return sorted(hits, key=lambda p: p.sku)

    def by_tax_class(self, tax_class: str) -> list[Product]:
        """Return the products in one tax class, sorted by SKU."""
        return sorted(
            (p for p in self._products.values() if p.tax_class == tax_class),
            key=lambda p: p.sku,
        )

    def all(self) -> list[Product]:
        """Return every product, sorted by SKU."""
        return sorted(self._products.values(), key=lambda p: p.sku)
