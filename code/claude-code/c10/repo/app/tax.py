"""Sales tax and VAT rates, in basis points (1% = 100 bps)."""

from __future__ import annotations

from app.errors import NotFoundError
from app.money import Money

# region -> tax class -> rate in bps
RATES: dict[str, dict[str, int]] = {
    "US-CA": {"standard": 725, "reduced": 725, "books": 725, "exempt": 0},
    "US-OR": {"standard": 0, "reduced": 0, "books": 0, "exempt": 0},
    "US-NY": {"standard": 400, "reduced": 400, "books": 400, "exempt": 0},
    "EU-DE": {"standard": 1900, "reduced": 700, "books": 1900, "exempt": 0},
    "EU-FR": {"standard": 2000, "reduced": 550, "books": 550, "exempt": 0},
    "UK": {"standard": 2000, "reduced": 500, "books": 0, "exempt": 0},
}


def rate_bps(region: str, tax_class: str) -> int:
    """Return the tax rate for a region and tax class.

    Args:
        region: A key of RATES, for example "EU-DE".
        tax_class: A product tax class, for example "books".

    Returns:
        int: the rate in basis points.

    Raises:
        NotFoundError: if the region or the tax class is unknown.
    """
    if region not in RATES:
        raise NotFoundError("tax region", region)
    table = RATES[region]
    if tax_class not in table:
        raise NotFoundError("tax class", tax_class)
    return table[tax_class]


def tax_for(amount: Money, region: str, tax_class: str) -> Money:
    """Tax due on a net amount.

    Args:
        amount: Net amount (before tax).
        region: Tax region.
        tax_class: Product tax class.

    Returns:
        Money: the tax, rounded half to even to the cent.
    """
    return amount.percent_bps(rate_bps(region, tax_class))


def regions() -> list[str]:
    """Return the supported tax regions, sorted."""
    return sorted(RATES)
