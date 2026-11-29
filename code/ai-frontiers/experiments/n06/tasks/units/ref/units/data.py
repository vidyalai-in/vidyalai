"""Byte counts for humans."""
import re

_BIN = ["B", "KiB", "MiB", "GiB", "TiB", "PiB"]
_SI = {"kB": 1000, "MB": 1000 ** 2, "GB": 1000 ** 3, "TB": 1000 ** 4}


def human_bytes(n):
    """Format a byte count. Below 1024 it is "<n> B". Otherwise divide by 1024
    until the value is below 1024 (or the unit is PiB) and format it with one
    decimal place and the unit KiB, MiB, GiB, TiB or PiB. Raise ValueError
    for a negative count.

    >>> human_bytes(512), human_bytes(1536), human_bytes(1048576)
    ('512 B', '1.5 KiB', '1.0 MiB')
    """
    if n < 0:
        raise ValueError("negative")
    if n < 1024:
        return f"{n} B"
    v, i = float(n), 0
    while v >= 1024 and i < len(_BIN) - 1:
        v /= 1024
        i += 1
    return f"{v:.1f} {_BIN[i]}"


def parse_bytes(s):
    """Parse "<number> <unit>" (the space is optional) into a whole number of
    bytes, rounding down. Units: B, KiB, MiB, GiB, TiB, PiB (powers of 1024)
    and kB, MB, GB, TB (powers of 1000). Raise ValueError otherwise.

    >>> parse_bytes("1.5 KiB"), parse_bytes("2MB"), parse_bytes("7 B")
    (1536, 2000000, 7)
    """
    m = re.fullmatch(r"(\d+(?:\.\d+)?) ?([A-Za-z]+)", s)
    if not m:
        raise ValueError(f"bad size: {s!r}")
    num, unit = float(m.group(1)), m.group(2)
    if unit in _BIN:
        mult = 1024 ** _BIN.index(unit)
    elif unit in _SI:
        mult = _SI[unit]
    else:
        raise ValueError(f"unknown unit {unit!r}")
    return int(num * mult)
