"""Neighbouring cells."""


def neighbors(grid, r, c, diagonal=False):
    """Return the in-bounds neighbours of cell (r, c) as (row, col) tuples, in
    the order up, down, left, right, then, if `diagonal`, up-left, up-right,
    down-left, down-right.

    >>> neighbors([[0, 0], [0, 0]], 0, 0)
    [(1, 0), (0, 1)]
    """
    steps = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diagonal:
        steps += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    h, w = len(grid), len(grid[0]) if grid else 0
    return [(r + dr, c + dc) for dr, dc in steps if 0 <= r + dr < h and 0 <= c + dc < w]
