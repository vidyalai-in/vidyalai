"""A least-recently-used cache."""
from collections import OrderedDict


class LRUCache:
    """A dict-like cache that holds at most `capacity` keys and evicts the
    least recently used key when a new key would exceed it. Both get (of a
    present key) and put count as a use.

    >>> c = LRUCache(2); c.put("a", 1); c.put("b", 2); c.get("a")
    1
    >>> c.put("c", 3); c.get("b") is None, c.keys()
    (True, ['a', 'c'])
    """

    def __init__(self, capacity):
        """Raise ValueError if capacity < 1."""
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self._d = OrderedDict()

    def get(self, key, default=None):
        """Return the value for `key` (marking it most recently used), or
        `default` if absent."""
        if key not in self._d:
            return default
        self._d.move_to_end(key)
        return self._d[key]

    def put(self, key, value):
        """Set `key` to `value`, marking it most recently used; evict the least
        recently used key if over capacity."""
        self._d[key] = value
        self._d.move_to_end(key)
        if len(self._d) > self.capacity:
            self._d.popitem(last=False)

    def keys(self):
        """Return the keys as a list, least recently used first."""
        return list(self._d)

    def __len__(self):
        """Number of keys held."""
        return len(self._d)
