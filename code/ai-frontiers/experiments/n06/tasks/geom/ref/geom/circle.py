"""Circles."""
import math


def circle_area(r):
    """Return the area of a circle of radius `r` (math.pi * r * r). Raise
    ValueError for a negative radius.

    >>> round(circle_area(2), 4)
    12.5664
    """
    if r < 0:
        raise ValueError("negative radius")
    return math.pi * r * r


def contains(center, r, point):
    """Return True if `point` lies inside the circle or on its boundary.

    >>> contains((0, 0), 5, (3, 4)), contains((0, 0), 5, (4, 4))
    (True, False)
    """
    return math.dist(center, point) <= r
