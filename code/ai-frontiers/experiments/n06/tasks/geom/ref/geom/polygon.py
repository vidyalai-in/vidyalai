"""Simple polygons given as lists of (x, y) vertices in order."""
import math


def area(points):
    """Return the polygon's area (shoelace formula, absolute value) as a
    float; fewer than 3 points give 0.0.

    >>> area([(0, 0), (4, 0), (4, 3)])
    6.0
    """
    if len(points) < 3:
        return 0.0
    s = 0
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2.0


def perimeter(points):
    """Return the length of the closed path through the points and back to the
    first one, as a float (0.0 for 0 or 1 points; two points give twice
    their distance).

    >>> perimeter([(0, 0), (3, 0), (3, 4)])
    12.0
    """
    if len(points) < 2:
        return 0.0
    return float(sum(math.dist(a, b) for a, b in zip(points, points[1:] + points[:1])))
