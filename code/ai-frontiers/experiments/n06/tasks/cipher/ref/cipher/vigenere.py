"""Vigenere cipher."""


def _key(key):
    if not key or not key.isascii() or not key.isalpha():
        raise ValueError("key must be non-empty ASCII letters")
    return [ord(c) - 97 for c in key.lower()]


def _run(text, key, sign):
    ks = _key(key)
    out, i = [], 0
    for ch in text:
        if ch.isascii() and ch.isalpha():
            base = 97 if ch.islower() else 65
            out.append(chr((ord(ch) - base + sign * ks[i % len(ks)]) % 26 + base))
            i += 1
        else:
            out.append(ch)
    return "".join(out)


def vigenere_encode(text, key):
    """Encrypt with the Vigenere cipher. The key is ASCII letters only, case-
    insensitive (a = shift 0, b = 1, ...); raise ValueError if it is empty or
    has any other character. The key advances only on ASCII letters of the
    text; letters keep their case, everything else is unchanged.

    >>> vigenere_encode("attack at dawn", "LEMON")
    'lxfopv ef rnhr'
    """
    return _run(text, key, 1)


def vigenere_decode(text, key):
    """Undo vigenere_encode(text, key).

    >>> vigenere_decode("lxfopv ef rnhr", "lemon")
    'attack at dawn'
    """
    return _run(text, key, -1)
