"""Roman numerals."""

_VALS = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
         (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]


def to_roman(n):
    """Return the standard (subtractive) Roman numeral for an int 1..3999.
    Raise ValueError outside that range.

    >>> to_roman(1994)
    'MCMXCIV'
    """
    if not isinstance(n, int) or not 1 <= n <= 3999:
        raise ValueError("out of range")
    out = []
    for v, s in _VALS:
        while n >= v:
            out.append(s)
            n -= v
    return "".join(out)


def from_roman(s):
    """Parse an upper-case Roman numeral. Only the canonical form that
    to_roman would produce is accepted ("IIII", "IC", "" and lower case all
    raise ValueError).

    >>> from_roman("MCMXCIV")
    1994
    """
    if not isinstance(s, str) or not s:
        raise ValueError("empty")
    total, i = 0, 0
    for v, sym in _VALS:
        while s.startswith(sym, i):
            total += v
            i += len(sym)
    if i != len(s) or not 1 <= total <= 3999 or to_roman(total) != s:
        raise ValueError(f"not a canonical numeral: {s!r}")
    return total
