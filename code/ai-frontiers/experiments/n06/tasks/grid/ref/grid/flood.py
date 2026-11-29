"""Connected regions (4-connected: up, down, left, right)."""


def _region(grid, r, c, seen):
    ch = grid[r][c]
    stack, size = [(r, c)], 0
    seen.add((r, c))
    while stack:
        y, x = stack.pop()
        size += 1
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < len(grid) and 0 <= nx < len(grid[0]) and (ny, nx) not in seen and grid[ny][nx] == ch:
                seen.add((ny, nx))
                stack.append((ny, nx))
    return size


def region_size(grid, r, c):
    """Return the number of cells in the 4-connected region of equal
    characters that contains (r, c).

    >>> region_size([list("aab"), list("abb")], 0, 0)
    3
    """
    return _region(grid, r, c, set())


def count_regions(grid, ch):
    """Return how many separate 4-connected regions of character `ch` the
    grid has.

    >>> count_regions([list("a.a"), list("a.a")], "a")
    2
    """
    seen, n = set(), 0
    for r, row in enumerate(grid):
        for c, x in enumerate(row):
            if x == ch and (r, c) not in seen:
                _region(grid, r, c, seen)
                n += 1
    return n
