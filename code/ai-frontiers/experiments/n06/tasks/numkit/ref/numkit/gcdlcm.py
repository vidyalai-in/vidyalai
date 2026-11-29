"""Greatest common divisor and least common multiple of several integers."""
import math


def gcd(*nums):
    """Return the greatest common divisor of one or more integers, always
    non-negative; gcd(0, 0) is 0. Raise ValueError with no arguments.

    >>> gcd(12, 18, 30)
    6
    >>> gcd(-4, 6)
    2
    """
    if not nums:
        raise ValueError("need at least one number")
    g = 0
    for x in nums:
        g = math.gcd(g, x)
    return g


def lcm(*nums):
    """Return the least common multiple of one or more integers, always
    non-negative; it is 0 if any argument is 0. Raise ValueError with no
    arguments.

    >>> lcm(4, 6)
    12
    >>> lcm(-3, 5, 0)
    0
    """
    if not nums:
        raise ValueError("need at least one number")
    out = 1
    for x in nums:
        if x == 0:
            return 0
        out = abs(out * x) // math.gcd(out, x)
    return out
