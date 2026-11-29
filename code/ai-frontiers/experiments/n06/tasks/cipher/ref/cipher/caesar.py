"""Caesar shift cipher."""


def _shift(ch, k):
    if "a" <= ch <= "z":
        return chr((ord(ch) - 97 + k) % 26 + 97)
    if "A" <= ch <= "Z":
        return chr((ord(ch) - 65 + k) % 26 + 65)
    return ch


def caesar(text, shift):
    """Shift every ASCII letter forward by `shift` places in the alphabet,
    wrapping around and keeping its case; any other character is unchanged.
    `shift` may be any integer, including negative or above 26.

    >>> caesar("Hello, World!", 3)
    'Khoor, Zruog!'
    """
    return "".join(_shift(c, shift) for c in text)


def uncaesar(text, shift):
    """Undo caesar(text, shift).

    >>> uncaesar("Khoor, Zruog!", 3)
    'Hello, World!'
    """
    return caesar(text, -shift)
