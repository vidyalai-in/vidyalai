"""A last-in, first-out stack."""


class Stack:
    """A LIFO stack.

    >>> s = Stack(); s.push(1); s.push(2)
    >>> s.pop(), len(s), s.peek(), s.is_empty()
    (2, 1, 1, False)
    """

    def __init__(self):
        """Create an empty stack."""
        self._items = []

    def push(self, x):
        """Put `x` on top."""
        self._items.append(x)

    def pop(self):
        """Remove and return the top item. Raise IndexError if empty."""
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self):
        """Return the top item without removing it. Raise IndexError if empty."""
        if not self._items:
            raise IndexError("peek at empty stack")
        return self._items[-1]

    def is_empty(self):
        """Return True if the stack has no items."""
        return not self._items

    def __len__(self):
        """Number of items."""
        return len(self._items)
