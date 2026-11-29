"""Integers in bases 2 to 36."""

_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def to_base(n, b):
    """Write the integer `n` in base `b` (2..36) using digits 0-9 then lower-case
    a-z, with a leading "-" for negative numbers; 0 is "0". Raise ValueError
    for a base outside 2..36.

    >>> to_base(255, 16), to_base(-5, 2), to_base(0, 7)
    ('ff', '-101', '0')
    """
    if not 2 <= b <= 36:
        raise ValueError("base must be 2..36")
    if n == 0:
        return "0"
    neg, n = n < 0, abs(n)
    out = []
    while n:
        n, r = divmod(n, b)
        out.append(_DIGITS[r])
    return ("-" if neg else "") + "".join(reversed(out))


def from_base(s, b):
    """Parse a string written in base `b` (2..36), case-insensitive, with an
    optional leading "-". Raise ValueError for an invalid base, an empty
    string or a digit not valid in that base.

    >>> from_base("FF", 16), from_base("-101", 2)
    (255, -5)
    """
    if not 2 <= b <= 36:
        raise ValueError("base must be 2..36")
    neg = s.startswith("-")
    body = s[1:] if neg else s
    if not body:
        raise ValueError("empty")
    v = 0
    for ch in body.lower():
        d = _DIGITS.find(ch)
        if d < 0 or d >= b:
            raise ValueError(f"bad digit {ch!r}")
        v = v * b + d
    return -v if neg else v
