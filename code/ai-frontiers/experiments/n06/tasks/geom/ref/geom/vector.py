"""Vectors as tuples of numbers."""
import math


def add(u, v):
    """Return the element-wise sum of two vectors as a tuple. Raise ValueError
    if their lengths differ.

    >>> add((1, 2), (3, 4))
    (4, 6)
    """
    if len(u) != len(v):
        raise ValueError("length mismatch")
    return tuple(a + b for a, b in zip(u, v))


def dot(u, v):
    """Return the dot product of two vectors. Raise ValueError if their
    lengths differ.

    >>> dot((1, 2, 3), (4, 5, 6))
    32
    """
    if len(u) != len(v):
        raise ValueError("length mismatch")
    return sum(a * b for a, b in zip(u, v))


def norm(v):
    """Return the Euclidean length of `v` as a float.

    >>> norm((3, 4))
    5.0
    """
    return math.sqrt(sum(a * a for a in v))
