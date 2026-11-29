"""Parse money amounts into integer cents."""
import re


def parse_money(s):
    """Parse an amount such as "$1,234.56", "-$5", "12.5" or "0.07" into an
    integer number of cents. An optional "-" comes first, then an optional
    "$", then digits. Commas, if used, must separate groups of exactly three
    digits ("1,234,567"; "12,34" is invalid). At most two decimal places.
    Raise ValueError for anything else.

    >>> parse_money("$1,234.56"), parse_money("-$5"), parse_money("12.5")
    (123456, -500, 1250)
    """
    m = re.fullmatch(r"(-?)\$?(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d{1,2}))?", s)
    if not m:
        raise ValueError(f"bad amount: {s!r}")
    sign, whole, frac = m.groups()
    cents = int(whole.replace(",", "")) * 100 + int((frac or "").ljust(2, "0") or 0)
    return -cents if sign else cents
