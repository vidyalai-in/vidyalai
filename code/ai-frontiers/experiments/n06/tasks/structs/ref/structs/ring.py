"""A fixed-size ring buffer."""


class RingBuffer:
    """Keeps the last `capacity` items appended; appending to a full buffer
    drops the oldest item.

    >>> r = RingBuffer(3)
    >>> for x in range(5): r.append(x)
    >>> r.to_list(), len(r), r.is_full()
    ([2, 3, 4], 3, True)
    """

    def __init__(self, capacity):
        """Raise ValueError if capacity < 1."""
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self._items = []

    def append(self, x):
        """Add `x`, dropping the oldest item if the buffer is full."""
        self._items.append(x)
        if len(self._items) > self.capacity:
            self._items.pop(0)

    def to_list(self):
        """Items from oldest to newest, as a new list."""
        return list(self._items)

    def is_full(self):
        """True if the buffer holds `capacity` items."""
        return len(self._items) == self.capacity

    def __len__(self):
        """Number of items held."""
        return len(self._items)
