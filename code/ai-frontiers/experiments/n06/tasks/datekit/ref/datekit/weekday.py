"""Days of the week."""
import datetime

NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def weekday(year, month, day):
    """Return the English name of the weekday of a Gregorian date.

    >>> weekday(2026, 11, 13)
    'Friday'
    """
    return NAMES[datetime.date(year, month, day).weekday()]


def next_weekday(year, month, day, name):
    """Return (year, month, day) of the first date strictly after the given
    date that falls on weekday `name` ("Monday".."Sunday", exact spelling).
    Raise ValueError for any other name.

    >>> next_weekday(2026, 11, 13, "Monday")
    (2026, 11, 16)
    >>> next_weekday(2026, 11, 13, "Friday")
    (2026, 11, 20)
    """
    if name not in NAMES:
        raise ValueError(f"unknown weekday {name!r}")
    d = datetime.date(year, month, day)
    delta = (NAMES.index(name) - d.weekday()) % 7 or 7
    n = d + datetime.timedelta(days=delta)
    return (n.year, n.month, n.day)
