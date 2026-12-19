"""Print the tests a change can break, one per line, or just the test folder when it isn't safe to choose.

On main:      pytest --cov --cov-context=test && git rev-parse HEAD > .coverage.commit
On a change:  python3 pick_tests.py origin/main PACKAGE tests > picked.txt
              if [ -s picked.txt ]; then pytest @picked.txt; fi
Under [tool.coverage.run] set `relative_files = true` and `source = ["PACKAGE"]`. @picked.txt needs pytest 8.2 or later.
"""
import ast, io, re, sqlite3, subprocess, sys, tokenize
from pathlib import Path

base, package, tests = sys.argv[1:4]
HARMLESS = re.compile(r"^(docs|examples|\.github)/|^[^/]+\.(md|rst)$|^(LICENSE|\.gitignore)$")    # can't change a test result here


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def source(commit, path):
    return git("show", f"{commit}:{path}") if git("ls-tree", commit, "--", path) else ""


def owners(code):
    """Line number -> the function whose body holds it. All other lines run at import time and aren't listed."""
    lines = {}
    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if child.body[0].lineno > child.lineno:
                    lines.update({n: prefix + child.name for n in range(child.body[0].lineno, child.end_lineno + 1)})
            else:
                walk(child, prefix + child.name + "." if isinstance(child, ast.ClassDef) else prefix)
    walk(ast.parse(code), "")
    return lines


def quiet(code):
    """Lines that hold nothing but a comment or white space. A line inside a long string isn't one of them."""
    tokens = tokenize.generate_tokens(io.StringIO(code).readline)
    return {t.start[0] for t in tokens if t.type in (tokenize.COMMENT, tokenize.NL) and not t.line[:t.start[1]].strip()}


def everything(reason):
    print(f"everything: {reason}", file=sys.stderr)
    print(tests)
    sys.exit()


if not (Path(".coverage").exists() and Path(".coverage.commit").exists()):
    everything("there is no map")
start, mapped = git("merge-base", base, "HEAD").strip(), Path(".coverage.commit").read_text().strip()
db = sqlite3.connect("file:.coverage?mode=ro", uri=True)
changed = git("diff", "--name-only", "--no-renames", start, "HEAD").splitlines()
picked = set()
for path in changed:
    if path.startswith(f"{package}/") and path.endswith(".py"):
        before, after, functions = source(start, path), source("HEAD", path), set()
        try:
            if ast.dump(ast.parse(before)) == ast.dump(ast.parse(after)):
                continue                                               # only comments or layout changed
        except SyntaxError:
            everything(f"{path} can't be read as Python")
        hunks = re.findall(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", git("diff", "-U0", "--no-renames", start, "HEAD", "--", path), re.M)
        for code, side in ((before, 0), (after, 2)):
            owner, skip = owners(code), quiet(code)
            for hunk in hunks:
                for n in range(int(hunk[side]), int(hunk[side]) + int(hunk[side + 1] or 1)):
                    if n not in skip:
                        functions.add(owner.get(n) or everything(f"{path}:{n} runs at import time"))
        owner = owners(source(mapped, path))
        if functions - set(owner.values()):
            everything(f"the map doesn't know {min(functions - set(owner.values()))} in {path}")
        rows = db.execute("SELECT context, numbits FROM line_bits JOIN file ON file.id = file_id JOIN context ON context.id = context_id "
                          "WHERE path = ? AND context != ''", (path,)).fetchall()
        if not rows:
            everything(f"no test is recorded for {path}")
        for context, bits in rows:
            if any(byte >> bit & 1 and owner.get(i * 8 + bit) in functions for i, byte in enumerate(bits) for bit in range(8)):
                picked.add(context.rsplit("|", 1)[0])
    elif not (path.startswith(f"{tests}/") and Path(path).name.startswith("test_") or HARMLESS.search(path)):
        everything(f"{path} changed")
# Test files edited by this change or since the map was made: run them whole.
for path in git("diff", "--name-only", "--no-renames", mapped, "HEAD", "--", tests).splitlines() + changed:
    if path.startswith(f"{tests}/") and Path(path).name.startswith("test_") and Path(path).exists():
        picked = {t for t in picked if not t.startswith(f"{path}::")} | {path}
print("\n".join(sorted(t for t in picked if Path(t.split("::")[0]).exists())), end="\n" if picked else "")
