"""URL slugs."""
import re


def slugify(text, sep="-"):
    """Return a URL slug for `text`.

    Lowercase the text, replace every run of characters that are not ASCII
    letters or digits with a single `sep`, and strip `sep` from both ends.
    Return "" if nothing is left.

    >>> slugify("Hello, World!")
    'hello-world'
    >>> slugify("  Déjà vu 2  ", sep="_")
    'd_j_vu_2'
    """
    s = re.sub(r"[^a-z0-9]+", sep, text.lower())
    return s.strip(sep)


def unslug(slug, sep="-"):
    """Turn a slug back into words: split on `sep`, drop empty parts, capitalize
    each part (first character upper case, the rest lower case) and join with
    single spaces.

    >>> unslug("hello-world")
    'Hello World'
    >>> unslug("__a__B_", sep="_")
    'A B'
    """
    return " ".join(p[:1].upper() + p[1:].lower() for p in slug.split(sep) if p)
