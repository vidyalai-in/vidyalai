"""ISO dates as plain tuples."""
import re


def _valid(y, m, d):
    if not 1 <= m <= 12 or y < 1:
        return False
    dim = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    return 1 <= d <= dim[m - 1]


def parse_date(s):
    """Parse "YYYY-MM-DD" (exactly 4, 2 and 2 digits) into a tuple of ints
    (year, month, day). Raise ValueError if the format is wrong or the date
    does not exist (for example February 29 in a non-leap year).

    >>> parse_date("2024-02-29")
    (2024, 2, 29)
    """
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if not m:
        raise ValueError(f"bad date: {s!r}")
    y, mo, d = map(int, m.groups())
    if not _valid(y, mo, d):
        raise ValueError(f"no such date: {s!r}")
    return (y, mo, d)


def format_date(year, month, day):
    """Format a date as "YYYY-MM-DD", zero-padded (year to 4 digits). Raise
    ValueError if the date does not exist or the year is below 1 or above 9999.

    >>> format_date(987, 3, 5)
    '0987-03-05'
    """
    if not 1 <= year <= 9999 or not _valid(year, month, day):
        raise ValueError("no such date")
    return f"{year:04d}-{month:02d}-{day:02d}"
