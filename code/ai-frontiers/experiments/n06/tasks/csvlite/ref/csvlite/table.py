"""Rows with a header."""


def to_dicts(rows):
    """Treat rows[0] as the header and return one dict per remaining row,
    mapping header names to values. [] gives []. Raise ValueError if a row's
    length differs from the header's.

    >>> to_dicts([["a", "b"], [1, 2], [3, 4]])
    [{'a': 1, 'b': 2}, {'a': 3, 'b': 4}]
    """
    if not rows:
        return []
    head = rows[0]
    out = []
    for r in rows[1:]:
        if len(r) != len(head):
            raise ValueError("row length differs from header")
        out.append(dict(zip(head, r)))
    return out


def column(rows, name):
    """Return the values of column `name` (rows[0] is the header) as a list,
    header excluded. Raise KeyError if there is no such column.

    >>> column([["a", "b"], [1, 2], [3, 4]], "b")
    [2, 4]
    """
    if not rows or name not in rows[0]:
        raise KeyError(name)
    i = rows[0].index(name)
    return [r[i] for r in rows[1:]]
