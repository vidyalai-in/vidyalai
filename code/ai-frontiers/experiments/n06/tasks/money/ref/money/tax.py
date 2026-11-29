"""Sales tax on integer cents."""
from decimal import Decimal, ROUND_HALF_UP


def tax_amount(cents, rate_percent):
    """Return the tax on `cents` at `rate_percent` (a number such as 8.25), in
    whole cents, rounded half up (0.5 cent rounds away from zero). Use the
    rate's decimal value as written (8.25 means exactly 8.25%).

    >>> tax_amount(1000, 8.25), tax_amount(10, 5)
    (83, 1)
    """
    t = Decimal(cents) * Decimal(str(rate_percent)) / Decimal(100)
    return int(t.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def add_tax(cents, rate_percent):
    """Return `cents` plus tax_amount(cents, rate_percent).

    >>> add_tax(1000, 8.25)
    1083
    """
    return cents + tax_amount(cents, rate_percent)
