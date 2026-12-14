"""Stock levels and reservations."""

from __future__ import annotations

from app.errors import InsufficientStockError, NotFoundError, ValidationError
from app.log import get_logger

log = get_logger(__name__)


class Inventory:
    """Tracks on-hand and reserved units per SKU.

    Available stock is on-hand minus reserved. Reserving units holds them for an open
    cart; committing a reservation ships the units; releasing returns them.
    """

    def __init__(self):
        self._on_hand: dict[str, int] = {}
        self._reserved: dict[str, int] = {}

    def set_stock(self, sku, on_hand):
        """Set the on-hand count for a SKU.

        :param sku: the SKU
        :param on_hand: units physically in stock
        :raises ValidationError: if on_hand is negative
        """
        if on_hand < 0:
            raise ValidationError("on-hand stock cannot be negative")
        self._on_hand[sku] = on_hand
        self._reserved.setdefault(sku, 0)

    def on_hand(self, sku):
        """Units physically in stock.

        :param sku: the SKU
        :returns: int
        """
        self._require(sku)
        return self._on_hand[sku]

    def reserved(self, sku):
        """Units held for open carts."""
        self._require(sku)
        return self._reserved[sku]

    def available(self, sku):
        """Units that can still be reserved.

        :param sku: the SKU
        :returns: on-hand minus reserved
        """
        self._require(sku)
        return self._on_hand[sku] - self._reserved[sku]

    def reserve(self, sku, qty):
        """Hold units for a cart.

        :param sku: the SKU
        :param qty: units to hold, at least 1
        :raises InsufficientStockError: if fewer than qty units are available
        """
        if qty < 1:
            raise ValidationError("reserve at least one unit")
        avail = self.available(sku)
        if qty > avail:
            raise InsufficientStockError(sku, qty, avail)
        self._reserved[sku] += qty
        log.debug("reserved %d of %s", qty, sku)

    def release(self, sku, qty):
        """Return held units to available stock.

        :param sku: the SKU
        :param qty: units to release
        """
        self._require(sku)
        self._reserved[sku] -= qty
        log.debug("released %d of %s", qty, sku)

    def commit(self, sku, qty):
        """Ship reserved units: they leave both reserved and on-hand.

        :param sku: the SKU
        :param qty: units shipped
        """
        self._require(sku)
        if qty > self._reserved[sku]:
            raise ValidationError(
                f"{sku}: cannot commit {qty}, only {self._reserved[sku]} reserved"
            )
        self._reserved[sku] -= qty
        self._on_hand[sku] -= qty
        log.info("committed %d of %s", qty, sku)

    def restock(self, sku, qty):
        """Add delivered units to on-hand stock."""
        if qty < 1:
            raise ValidationError("restock at least one unit")
        self._on_hand[sku] = self._on_hand.get(sku, 0) + qty
        self._reserved.setdefault(sku, 0)

    def skus(self):
        return sorted(self._on_hand)

    def _require(self, sku):
        if sku not in self._on_hand:
            raise NotFoundError("sku", sku)
