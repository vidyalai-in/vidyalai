"""Split an amount of cents."""


def split_even(cents, n):
    """Split non-negative `cents` into `n` integer parts that sum to `cents`
    and differ by at most 1, larger parts first. Raise ValueError if n < 1 or
    cents < 0.

    >>> split_even(100, 3)
    [34, 33, 33]
    """
    if n < 1 or cents < 0:
        raise ValueError("bad arguments")
    q, r = divmod(cents, n)
    return [q + 1] * r + [q] * (n - r)


def split_by_weights(cents, weights):
    """Split non-negative `cents` in proportion to `weights` (non-negative
    numbers, not all zero) with the largest-remainder method: give each part
    the floor of its exact share, then hand the leftover cents one each to
    the parts with the largest fractional remainders, ties going to the
    earlier part. Raise ValueError for empty or negative weights, all-zero
    weights or negative cents.

    >>> split_by_weights(100, [1, 1, 1])
    [34, 33, 33]
    >>> split_by_weights(10, [3, 1])
    [8, 2]
    """
    from fractions import Fraction
    if cents < 0 or not weights or any(w < 0 for w in weights) or sum(weights) == 0:
        raise ValueError("bad arguments")
    total = sum(Fraction(w) for w in weights)
    exact = [Fraction(cents) * Fraction(w) / total for w in weights]
    parts = [int(e) for e in exact]
    left = cents - sum(parts)
    order = sorted(range(len(weights)), key=lambda i: (-(exact[i] - parts[i]), i))
    for i in order[:left]:
        parts[i] += 1
    return parts
