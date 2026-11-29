"""A multiset (bag) of hashable items."""


class MultiSet:
    """A collection that counts repeated items.

    >>> m = MultiSet(); m.add("x", 3); m.add("y")
    >>> m.count("x"), len(m), m.most_common(1)
    (3, 4, [('x', 3)])
    """

    def __init__(self):
        """Create an empty multiset."""
        self._c = {}

    def add(self, x, n=1):
        """Add `n` copies of `x` (n >= 1; raise ValueError otherwise)."""
        if n < 1:
            raise ValueError("n must be >= 1")
        self._c[x] = self._c.get(x, 0) + n

    def remove(self, x, n=1):
        """Remove `n` copies of `x`. Raise KeyError if fewer than `n` are present
        (and then remove nothing)."""
        if self._c.get(x, 0) < n:
            raise KeyError(x)
        self._c[x] -= n
        if self._c[x] == 0:
            del self._c[x]

    def count(self, x):
        """Number of copies of `x` (0 if absent)."""
        return self._c.get(x, 0)

    def most_common(self, k):
        """The `k` items with the highest counts as (item, count) tuples, by
        count descending, then item ascending."""
        return sorted(self._c.items(), key=lambda kv: (-kv[1], kv[0]))[:k]

    def __len__(self):
        """Total number of copies of all items."""
        return sum(self._c.values())
