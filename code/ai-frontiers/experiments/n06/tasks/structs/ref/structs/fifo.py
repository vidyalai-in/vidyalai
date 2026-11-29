"""A first-in, first-out queue."""
from collections import deque


class Queue:
    """A FIFO queue.

    >>> q = Queue(); q.enqueue("a"); q.enqueue("b")
    >>> q.dequeue(), len(q), q.peek()
    ('a', 1, 'b')
    """

    def __init__(self):
        """Create an empty queue."""
        self._d = deque()

    def enqueue(self, x):
        """Add `x` at the back."""
        self._d.append(x)

    def dequeue(self):
        """Remove and return the front item. Raise IndexError if empty."""
        if not self._d:
            raise IndexError("dequeue from empty queue")
        return self._d.popleft()

    def peek(self):
        """Return the front item without removing it. Raise IndexError if empty."""
        if not self._d:
            raise IndexError("peek at empty queue")
        return self._d[0]

    def __len__(self):
        """Number of items."""
        return len(self._d)
