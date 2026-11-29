"""Running balances."""


def _delta(kind, cents):
    if cents < 0:
        raise ValueError("negative amount")
    if kind == "credit":
        return cents
    if kind == "debit":
        return -cents
    raise ValueError(f"unknown kind {kind!r}")


def balance(transactions):
    """Return the final balance of a list of (kind, cents) transactions
    starting from 0: "credit" adds, "debit" subtracts. Raise ValueError for
    any other kind or a negative amount.

    >>> balance([("credit", 500), ("debit", 120)])
    380
    """
    return sum(_delta(k, c) for k, c in transactions)


def running_balance(transactions):
    """Return the balance after each transaction, as a list.

    >>> running_balance([("credit", 500), ("debit", 120), ("debit", 400)])
    [500, 380, -20]
    """
    out, b = [], 0
    for k, c in transactions:
        b += _delta(k, c)
        out.append(b)
    return out
