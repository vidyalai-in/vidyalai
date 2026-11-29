"""Parse one CSV line."""


def parse_line(line, delim=","):
    '''Split one CSV line into fields.

    Fields are separated by `delim`. A field that starts with a double quote
    is quoted: inside it, `delim` is literal and "" stands for one quote
    character; the closing quote must be followed by `delim` or the end of
    the line. Whitespace is kept as it is. An empty line gives [""]. Raise
    ValueError for an unterminated quote or text after a closing quote.

    >>> parse_line('a,"b,c",d')
    ['a', 'b,c', 'd']
    >>> parse_line('"say ""hi""";x', delim=";")
    ['say "hi"', 'x']
    '''
    fields, i, n = [], 0, len(line)
    while True:
        if i < n and line[i] == '"':
            i += 1
            buf = []
            while True:
                if i >= n:
                    raise ValueError("unterminated quote")
                if line[i] == '"':
                    if i + 1 < n and line[i + 1] == '"':
                        buf.append('"')
                        i += 2
                        continue
                    i += 1
                    break
                buf.append(line[i])
                i += 1
            fields.append("".join(buf))
            if i < n and line[i] != delim:
                raise ValueError("text after closing quote")
        else:
            j = line.find(delim, i)
            if j < 0:
                j = n
            fields.append(line[i:j])
            i = j
        if i >= n:
            return fields
        i += 1
        if i == n:
            fields.append("")
            return fields
