"""Matrices as lists of row lists."""


def transpose(m):
    """Return the transpose of matrix `m` (a list of equal-length row lists) as
    a new list of lists. The transpose of [] is [].

    >>> transpose([[1, 2, 3], [4, 5, 6]])
    [[1, 4], [2, 5], [3, 6]]
    """
    if not m:
        return []
    return [list(col) for col in zip(*m)]


def matmul(a, b):
    """Return the matrix product a x b. Raise ValueError if the number of
    columns of `a` differs from the number of rows of `b`.

    >>> matmul([[1, 2], [3, 4]], [[5], [6]])
    [[17], [39]]
    """
    if not a or not b or len(a[0]) != len(b):
        raise ValueError("shape mismatch")
    return [[sum(x * y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


def identity(n):
    """Return the n x n identity matrix ([] for n == 0). Raise ValueError if n < 0.

    >>> identity(2)
    [[1, 0], [0, 1]]
    """
    if n < 0:
        raise ValueError("negative size")
    return [[1 if i == j else 0 for j in range(n)] for i in range(n)]
