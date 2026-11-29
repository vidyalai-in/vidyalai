"""Filter and sort lists of dicts."""


def where(dicts, **conds):
    """Return the dicts in which every keyword condition key == value holds
    (a missing key does not match), in their original order.

    >>> where([{"a": 1, "b": 2}, {"a": 1, "b": 3}], a=1, b=3)
    [{'a': 1, 'b': 3}]
    """
    return [d for d in dicts if all(k in d and d[k] == v for k, v in conds.items())]


def sort_by(dicts, key, reverse=False):
    """Return a new list sorted by d[key] (stable). Dicts without `key` go
    last, in their original order, whatever `reverse` is.

    >>> sort_by([{"n": 2}, {}, {"n": 1}], "n")
    [{'n': 1}, {'n': 2}, {}]
    """
    have = [d for d in dicts if key in d]
    rest = [d for d in dicts if key not in d]
    return sorted(have, key=lambda d: d[key], reverse=reverse) + rest
