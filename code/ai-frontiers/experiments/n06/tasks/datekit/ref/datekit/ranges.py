"""Half-open integer intervals (start, end), meaning start <= x < end."""


def overlaps(a, b):
    """Return True if intervals `a` and `b` share at least one point. An empty
    interval (start == end) overlaps nothing.

    >>> overlaps((1, 5), (4, 8)), overlaps((1, 5), (5, 8))
    (True, False)
    """
    (s1, e1), (s2, e2) = a, b
    if s1 >= e1 or s2 >= e2:
        return False
    return s1 < e2 and s2 < e1


def merge(intervals):
    """Merge overlapping or touching intervals ((1, 3) and (3, 5) become
    (1, 5)), drop empty ones, and return a sorted list of tuples.

    >>> merge([(5, 8), (1, 3), (2, 4), (8, 9)])
    [(1, 4), (5, 9)]
    """
    out = []
    for s, e in sorted((s, e) for s, e in intervals if s < e):
        if out and s <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out
