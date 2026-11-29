"""Leap years and month lengths (Gregorian calendar)."""


def is_leap(year):
    """Return True if `year` is a Gregorian leap year: divisible by 4, except
    centuries, which must be divisible by 400.

    >>> is_leap(2024), is_leap(1900), is_leap(2000)
    (True, False, True)
    """
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_in_month(year, month):
    """Return the number of days in `month` (1..12) of `year`. Raise ValueError
    for a month outside 1..12.

    >>> days_in_month(2023, 2), days_in_month(2024, 2), days_in_month(2024, 4)
    (28, 29, 30)
    """
    if not 1 <= month <= 12:
        raise ValueError("month must be 1..12")
    if month == 2:
        return 29 if is_leap(year) else 28
    return 30 if month in (4, 6, 9, 11) else 31
