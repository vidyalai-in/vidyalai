"""The Luhn checksum used on card numbers."""


def luhn_valid(number):
    """Return True if the string `number` passes the Luhn check. Spaces are
    ignored; any other non-digit character makes it invalid, and so do fewer
    than 2 digits.

    >>> luhn_valid("4539 3195 0343 6467"), luhn_valid("8273 1232 7352 0569")
    (True, False)
    """
    s = number.replace(" ", "")
    if len(s) < 2 or not s.isdigit() or not s.isascii():
        return False
    total = 0
    for i, ch in enumerate(reversed(s)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def luhn_check_digit(partial):
    """Return the digit (as a one-character string) that, appended to the
    digit string `partial`, makes it pass the Luhn check. Raise ValueError if
    `partial` is empty or not all digits.

    >>> luhn_check_digit("7992739871")
    '3'
    """
    if not partial or not partial.isdigit() or not partial.isascii():
        raise ValueError("digits only")
    for d in "0123456789":
        if luhn_valid(partial + d):
            return d
