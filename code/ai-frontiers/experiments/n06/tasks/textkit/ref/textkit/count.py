"""Word counts."""
import re


def word_counts(text):
    """Count words in `text`, case-insensitively.

    A word is a maximal run of ASCII letters, digits and apostrophes, lower-
    cased, with leading and trailing apostrophes stripped; empty results are
    dropped. Return a dict {word: count}.

    >>> word_counts("It's a dog. A DOG!")
    {"it's": 1, 'a': 2, 'dog': 2}
    """
    out = {}
    for w in re.findall(r"[A-Za-z0-9']+", text):
        w = w.lower().strip("'")
        if w:
            out[w] = out.get(w, 0) + 1
    return out


def top_words(text, n):
    """Return the `n` most frequent words as (word, count) tuples, sorted by
    count descending, then word ascending. Words are as in word_counts.

    >>> top_words("b a b c a b", 2)
    [('b', 3), ('a', 2)]
    """
    return sorted(word_counts(text).items(), key=lambda kv: (-kv[1], kv[0]))[:n]
