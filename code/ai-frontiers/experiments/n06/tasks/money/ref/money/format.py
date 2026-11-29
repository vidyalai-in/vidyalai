"""Format integer cents as money."""


def format_money(cents):
    """Format an integer number of cents as dollars with thousands separators
    and two decimals: 123456 gives "$1,234.56", -5 gives "-$0.05".

    >>> format_money(123456), format_money(-5), format_money(0)
    ('$1,234.56', '-$0.05', '$0.00')
    """
    sign = "-" if cents < 0 else ""
    d, c = divmod(abs(cents), 100)
    return f"{sign}${d:,}.{c:02d}"
