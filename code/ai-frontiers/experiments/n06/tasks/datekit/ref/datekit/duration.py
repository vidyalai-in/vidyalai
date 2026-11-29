"""Durations such as "1h30m"."""
import re

_UNITS = [("d", 86400), ("h", 3600), ("m", 60), ("s", 1)]


def parse_duration(s):
    """Parse a duration made of components <integer><unit> with units d, h, m
    and s, each used at most once and in that order (d before h before m
    before s), with no spaces. Return total seconds. Raise ValueError for an
    empty string, unknown units, repeated or out-of-order units.

    >>> parse_duration("1h30m")
    5400
    >>> parse_duration("2d5s")
    172805
    """
    m = re.fullmatch(r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", s)
    if not s or not m:
        raise ValueError(f"bad duration: {s!r}")
    return sum(int(g) * mult for g, (_, mult) in zip(m.groups(), _UNITS) if g is not None)


def format_duration(seconds):
    """Format whole seconds as components from largest to smallest unit
    (d, h, m, s), leaving out zero components; 0 gives "0s". Raise
    ValueError for a negative number.

    >>> format_duration(5400)
    '1h30m'
    >>> format_duration(90061)
    '1d1h1m1s'
    """
    if seconds < 0:
        raise ValueError("negative duration")
    if seconds == 0:
        return "0s"
    out = []
    for u, mult in _UNITS:
        q, seconds = divmod(seconds, mult)
        if q:
            out.append(f"{q}{u}")
    return "".join(out)
