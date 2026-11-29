"""Printing and transforming grids."""


def render(grid):
    """Join each row's characters and the rows with "\\n" (no trailing newline).

    >>> render([["a", "b"], ["c", "d"]])
    'ab\\ncd'
    """
    return "\n".join("".join(row) for row in grid)


def rotate(grid):
    """Return the grid rotated 90 degrees clockwise, as a new list of lists.

    >>> rotate([["a", "b"], ["c", "d"]])
    [['c', 'a'], ['d', 'b']]
    """
    return [list(row) for row in zip(*grid[::-1])]


def flip(grid):
    """Return the grid mirrored left to right (each row reversed), as a new list.

    >>> flip([["a", "b", "c"]])
    [['c', 'b', 'a']]
    """
    return [row[::-1] for row in grid]
