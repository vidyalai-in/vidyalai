"""Mass units."""

GRAMS = {"mg": 0.001, "g": 1.0, "kg": 1000.0, "t": 1_000_000.0, "oz": 28.349523125, "lb": 453.59237}


def convert_mass(value, from_unit, to_unit):
    """Convert a mass between mg, g, kg, t (metric tonne), oz (28.349523125 g)
    and lb (453.59237 g). Return a float. Raise ValueError for an unknown
    unit.

    >>> convert_mass(1, "lb", "oz")
    16.0
    """
    if from_unit not in GRAMS or to_unit not in GRAMS:
        raise ValueError("unknown unit")
    return value * GRAMS[from_unit] / GRAMS[to_unit]
