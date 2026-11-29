"""Mean, median and mode of a list of numbers."""


def mean(xs):
    """Return the arithmetic mean of a non-empty list. Raise ValueError if empty.

    >>> mean([1, 2, 3, 4])
    2.5
    """
    if not xs:
        raise ValueError("empty")
    return sum(xs) / len(xs)


def median(xs):
    """Return the median: the middle value of the sorted list, or the mean of
    the two middle values (as a float) when the length is even. Raise
    ValueError if empty.

    >>> median([3, 1, 2]), median([4, 1, 3, 2])
    (2, 2.5)
    """
    if not xs:
        raise ValueError("empty")
    s = sorted(xs)
    n = len(s)
    if n % 2:
        return s[n // 2]
    return (s[n // 2 - 1] + s[n // 2]) / 2


def mode(xs):
    """Return the most frequent value; on a tie, the smallest of the tied
    values. Raise ValueError if empty.

    >>> mode([3, 1, 3, 1, 2])
    1
    """
    if not xs:
        raise ValueError("empty")
    counts = {}
    for x in xs:
        counts[x] = counts.get(x, 0) + 1
    best = max(counts.values())
    return min(x for x, c in counts.items() if c == best)
