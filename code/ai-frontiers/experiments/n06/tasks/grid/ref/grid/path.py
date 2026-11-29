"""Shortest paths on a grid."""
from collections import deque


def shortest_path(grid, start, goal, wall="#"):
    """Return the length in steps of the shortest 4-directional path from
    `start` to `goal` (both (row, col)) that never enters a `wall` cell; 0 if
    start == goal; None if the goal cannot be reached. Raise ValueError if
    start or goal is out of bounds or is a wall.

    >>> g = [list("..#"), list("#.."), list("...")]
    >>> shortest_path(g, (0, 0), (1, 2))
    3
    """
    h, w = len(grid), len(grid[0])
    for (r, c) in (start, goal):
        if not (0 <= r < h and 0 <= c < w) or grid[r][c] == wall:
            raise ValueError("bad start or goal")
    dist = {tuple(start): 0}
    q = deque([tuple(start)])
    while q:
        y, x = q.popleft()
        if (y, x) == tuple(goal):
            return dist[(y, x)]
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] != wall and (ny, nx) not in dist:
                dist[(ny, nx)] = dist[(y, x)] + 1
                q.append((ny, nx))
    return None
