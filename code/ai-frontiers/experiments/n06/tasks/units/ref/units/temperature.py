"""Temperature units."""


def convert_temp(value, from_unit, to_unit):
    """Convert a temperature between "C", "F" and "K". Return a float. Raise
    ValueError for an unknown unit or a temperature below absolute zero.

    >>> convert_temp(100, "C", "F")
    212.0
    >>> convert_temp(0, "K", "C")
    -273.15
    """
    to_k = {"C": lambda v: v + 273.15, "F": lambda v: (v - 32) * 5 / 9 + 273.15, "K": lambda v: v}
    from_k = {"C": lambda k: k - 273.15, "F": lambda k: (k - 273.15) * 9 / 5 + 32, "K": lambda k: k}
    if from_unit not in to_k or to_unit not in from_k:
        raise ValueError("unknown unit")
    k = to_k[from_unit](value)
    if k < 0:
        raise ValueError("below absolute zero")
    return float(from_k[to_unit](k))
