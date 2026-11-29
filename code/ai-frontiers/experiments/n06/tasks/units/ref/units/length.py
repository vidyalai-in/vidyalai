"""Length units."""

METERS = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0, "in": 0.0254, "ft": 0.3048,
          "yd": 0.9144, "mi": 1609.344}


def convert_length(value, from_unit, to_unit):
    """Convert a length between mm, cm, m, km, in, ft, yd and mi (1 in is
    exactly 0.0254 m, 1 ft = 12 in, 1 yd = 3 ft, 1 mi = 5280 ft). Return a
    float. Raise ValueError for an unknown unit.

    >>> convert_length(1, "mi", "km")
    1.609344
    >>> convert_length(30, "cm", "in")
    11.811023622047244
    """
    if from_unit not in METERS or to_unit not in METERS:
        raise ValueError("unknown unit")
    return value * METERS[from_unit] / METERS[to_unit]
