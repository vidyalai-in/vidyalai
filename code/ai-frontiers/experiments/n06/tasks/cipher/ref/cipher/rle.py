"""Run-length encoding."""
import re


def rle_encode(s):
    """Encode runs of equal characters as <count><char>: "aaabcc" becomes
    "3a1b2c". The empty string encodes to "". Raise ValueError if `s`
    contains a decimal digit.

    >>> rle_encode("aaabcc")
    '3a1b2c'
    """
    if any(c.isdigit() for c in s):
        raise ValueError("digits cannot be encoded")
    out, i = [], 0
    while i < len(s):
        j = i
        while j < len(s) and s[j] == s[i]:
            j += 1
        out.append(f"{j - i}{s[i]}")
        i = j
    return "".join(out)


def rle_decode(s):
    """Decode the output of rle_encode; counts may have several digits ("12x").
    Raise ValueError for malformed input such as "a3", "3" or "0a".

    >>> rle_decode("3a1b2c")
    'aaabcc'
    """
    if not re.fullmatch(r"(?:[1-9]\d*\D)*", s):
        raise ValueError(f"malformed: {s!r}")
    return "".join(ch * int(n) for n, ch in re.findall(r"(\d+)(\D)", s))
