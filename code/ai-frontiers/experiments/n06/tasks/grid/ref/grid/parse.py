"""Character grids: lists of rows, each a list of one-character strings."""


def parse_grid(text):
    """Split `text` into lines on "\\n", drop trailing empty lines, and turn each
    line into a list of characters. Raise ValueError if nothing is left or
    the rows have different lengths.

    >>> parse_grid("ab\\ncd\\n")
    [['a', 'b'], ['c', 'd']]
    """
    lines = text.split("\n")
    while lines and lines[-1] == "":
        lines.pop()
    if not lines:
        raise ValueError("empty grid")
    if len({len(l) for l in lines}) != 1:
        raise ValueError("ragged grid")
    return [list(l) for l in lines]


def find(grid, ch):
    """Return the (row, col) positions holding `ch`, in row-major order.

    >>> find([["a", "b"], ["b", "a"]], "b")
    [(0, 1), (1, 0)]
    """
    return [(r, c) for r, row in enumerate(grid) for c, x in enumerate(row) if x == ch]
