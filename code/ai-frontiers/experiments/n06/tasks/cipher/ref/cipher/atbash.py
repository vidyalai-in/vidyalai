"""Atbash cipher."""


def atbash(text):
    """Map each ASCII letter to its mirror in the alphabet (a <-> z, b <-> y,
    ...), keeping its case; other characters are unchanged.

    >>> atbash("Hello!")
    'Svool!'
    """
    out = []
    for ch in text:
        if "a" <= ch <= "z":
            out.append(chr(219 - ord(ch)))
        elif "A" <= ch <= "Z":
            out.append(chr(155 - ord(ch)))
        else:
            out.append(ch)
    return "".join(out)
