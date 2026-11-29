"""Format one CSV row."""


def format_row(fields, delim=","):
    '''Join fields into one CSV line. None becomes ""; other non-strings are
    converted with str(). A field is wrapped in double quotes, with inner
    quotes doubled, if it contains `delim`, a double quote, a newline, or
    starts or ends with a space.

    >>> format_row(["a", "b,c", 'say "hi"', None, 3])
    'a,"b,c","say ""hi""",,3'
    '''
    out = []
    for f in fields:
        s = "" if f is None else str(f)
        if delim in s or '"' in s or "\n" in s or s.startswith(" ") or s.endswith(" "):
            s = '"' + s.replace('"', '""') + '"'
        out.append(s)
    return delim.join(out)
