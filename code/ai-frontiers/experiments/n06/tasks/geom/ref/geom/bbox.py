"""Axis-aligned boxes as (x0, y0, x1, y1) with x0 <= x1 and y0 <= y1."""


def bounding_box(points):
    """Return the smallest box (min_x, min_y, max_x, max_y) containing all the
    (x, y) points. Raise ValueError if there are none.

    >>> bounding_box([(1, 5), (-2, 3), (4, 0)])
    (-2, 0, 4, 5)
    """
    if not points:
        raise ValueError("no points")
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs), min(ys), max(xs), max(ys))


def intersect(a, b):
    """Return the intersection of boxes `a` and `b` as a box, or None if they
    do not meet. Boxes that only touch give a box of zero width or height.

    >>> intersect((0, 0, 4, 4), (2, 1, 6, 3))
    (2, 1, 4, 3)
    >>> intersect((0, 0, 1, 1), (2, 2, 3, 3)) is None
    True
    """
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    if x0 > x1 or y0 > y1:
        return None
    return (x0, y0, x1, y1)
