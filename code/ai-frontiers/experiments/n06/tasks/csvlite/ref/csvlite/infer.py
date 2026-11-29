"""Guess the type of CSV values."""
import re


def infer(value):
    """Convert one CSV string to a Python value: "" gives None; an integer
    (optional sign, digits only) gives int; a decimal or exponent number
    ("1.5", "-2.", ".5", "1e3") gives float; "true" or "false" in any case
    gives bool; anything else is returned unchanged.

    >>> infer(""), infer("-42"), infer("1e3"), infer("TRUE"), infer("n/a")
    (None, -42, 1000.0, True, 'n/a')
    """
    if value == "":
        return None
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    if re.fullmatch(r"[+-]?(\d+\.\d*|\.\d+|\d+)([eE][+-]?\d+)?", value):
        return float(value)
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    return value


def infer_row(fields):
    """Apply infer to every field and return a new list.

    >>> infer_row(["1", "x", ""])
    [1, 'x', None]
    """
    return [infer(f) for f in fields]
