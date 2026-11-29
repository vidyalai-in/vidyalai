"""Angles."""
import math


def to_radians(deg):
    """Convert degrees to radians.

    >>> round(to_radians(180), 6)
    3.141593
    """
    return deg * math.pi / 180


def to_degrees(rad):
    """Convert radians to degrees.

    >>> round(to_degrees(math.pi / 2), 6)
    90.0
    """
    return rad * 180 / math.pi


def normalize_degrees(deg):
    """Return the equivalent angle in [0, 360).

    >>> normalize_degrees(-90), normalize_degrees(720)
    (270, 0)
    """
    return deg % 360
