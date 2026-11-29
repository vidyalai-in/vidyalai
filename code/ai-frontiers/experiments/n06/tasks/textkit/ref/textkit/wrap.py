"""Greedy word wrapping."""


def wrap(text, width):
    """Wrap `text` into lines of at most `width` characters.

    Split the text on whitespace into words, then fill lines greedily: a word
    goes on the current line (joined by one space) if the line stays within
    `width`, otherwise it starts a new line. A word longer than `width` sits
    alone on its own line, unbroken. Return the list of lines ([] for text with
    no words). Raise ValueError if width < 1.

    >>> wrap("the quick brown fox", 10)
    ['the quick', 'brown fox']
    >>> wrap("a verylongword b", 4)
    ['a', 'verylongword', 'b']
    """
    if width < 1:
        raise ValueError("width must be >= 1")
    lines, cur = [], ""
    for w in text.split():
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
