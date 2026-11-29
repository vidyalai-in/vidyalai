"""Time units."""

SECONDS = {"ms": 0.001, "s": 1.0, "min": 60.0, "h": 3600.0, "day": 86400.0, "week": 604800.0}


def convert_time(value, from_unit, to_unit):
    """Convert a duration between ms, s, min, h, day and week. Return a float.
    Raise ValueError for an unknown unit.

    >>> convert_time(90, "min", "h")
    1.5
    """
    if from_unit not in SECONDS or to_unit not in SECONDS:
        raise ValueError("unknown unit")
    return value * SECONDS[from_unit] / SECONDS[to_unit]
