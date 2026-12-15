"""Count lines of code: non-blank lines that aren't only comments (Python: docstrings count as comments).

Java: // and /* */ comments are removed (string literals respected), then non-blank lines counted.
Python: lines holding at least one token other than COMMENT, NL, NEWLINE, INDENT, DEDENT and docstrings
(a string that is a whole statement at the start of a module, class or function body).
Usage: python loc.py FILE_OR_DIR ...
"""
import ast
import io
import sys
import tokenize
from pathlib import Path


def java_loc(text):
    out, i, n, in_block, in_str = [], 0, len(text), False, None
    buf = []
    while i < n:
        ch = text[i]
        if in_block:
            if text.startswith("*/", i):
                in_block, i = False, i + 2
                continue
            if ch == "\n":
                buf.append("\n")
            i += 1
            continue
        if in_str:
            buf.append(ch)
            if ch == "\\":
                buf.append(text[i + 1] if i + 1 < n else "")
                i += 2
                continue
            if text.startswith('"""', i) and in_str == '"""':
                buf.append('""')
                in_str, i = None, i + 3
                continue
            if ch == in_str and in_str != '"""':
                in_str = None
            i += 1
            continue
        if text.startswith("/*", i):
            in_block, i = True, i + 2
            continue
        if text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        if text.startswith('"""', i):
            buf.append('"""')
            in_str, i = '"""', i + 3
            continue
        if ch in "\"'":
            in_str = ch
        buf.append(ch)
        i += 1
    return sum(1 for line in "".join(buf).splitlines() if line.strip())


def py_loc(text):
    doc_lines = set()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            b = node.body[0]
            if isinstance(b, ast.Expr) and isinstance(b.value, ast.Constant) and isinstance(b.value.value, str):
                doc_lines.update(range(b.lineno, b.end_lineno + 1))
    lines = set()
    skip = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER}
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type in skip:
            continue
        for ln in range(tok.start[0], tok.end[0] + 1):
            if ln not in doc_lines:
                lines.add(ln)
    return len(lines)


def count(path):
    p = Path(path)
    files = [p] if p.is_file() else sorted(p.rglob("*.java")) + sorted(p.rglob("*.py"))
    total = 0
    for f in files:
        if "_bundled" in f.parts or "__pycache__" in f.parts:
            continue
        t = f.read_text(errors="replace")
        total += java_loc(t) if f.suffix == ".java" else py_loc(t)
    return total, len(files)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        n, k = count(a)
        print(f"{n:7d} lines in {k:4d} files  {a}")
