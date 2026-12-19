"""Part 6: edge cases for plan_check.py, each in its own throwaway git repo. No model runs.

    python s06_check_cases.py [article.md]    # with an article: test the script exactly as printed there
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(__file__).with_name("s06_plan_check.py").read_text()
if len(sys.argv) > 1:
    SRC = re.search(r'```python\n("""Compare a branch with its plan.*?)```', Path(sys.argv[1]).read_text(), re.S)[1]

SPEC = "# Spec: x\n\n## Requirements\n### R1. One\nA rule.\n### R2. Two\nAnother.\n### R10. Ten\nLast.\n"


def plan(files, proof="- R1: t\n- R2: t\n- R10: t\n"):
    return "# Plan: x\n\n## Files\n" + "".join(f"- `{f}`: why\n" for f in files) + f"\n## Order of work\n1. x\n\n## Proof\n{proof}\n## Risks\n- R9 `not/a/file.py`\n"


TEST = "def test_a():  # R1, R2\n    pass\n\n\ndef test_b():\n    # R10\n    pass\n"
BASE = {"src/a.py": "a = 1\n" * 30, "src/b c.py": "b = 1\n" * 30, "docs/old.md": "old\n" * 30, "tests/test_a.py": "# R1 R2 R10 from an older change\n"}


def case(name, plan_text, work, want, spec=SPEC, merged_plan=True, setup=()):
    d = Path(tempfile.mkdtemp(prefix="s06-case-"))
    g = lambda *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid", *a],
                                  check=True, capture_output=True, text=True).stdout

    def write(files):
        for k, v in files.items():
            p = d / k
            if v is None:
                p.unlink()
            else:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(v)
    docs = {"changes/x1/spec.md": spec, "changes/x1/plan.md": plan_text}
    try:
        g("init", "-qb", "main")
        for s in setup:
            g("config", *s)
        write({**BASE, "tools/plan_check.py": SRC, **(docs if merged_plan else {})})
        g("add", "-A"); g("commit", "-qm", "base"); g("switch", "-qc", "x1")
        write({**({} if merged_plan else docs), **work})
        g("add", "-A"); g("commit", "-qm", "work", "--allow-empty")
        p = subprocess.run([sys.executable, "tools/plan_check.py", "changes/x1", "main"], cwd=d, capture_output=True, text=True)
        got = (p.returncode, p.stdout + p.stderr)
        ok = got[0] == want[0] and all(w in got[1] for w in want[1:] if not w.startswith("!")) and \
            all(w[1:] not in got[1] for w in want[1:] if w.startswith("!"))
        print("ok  " if ok else "FAIL", name, "" if ok else f"\n{got}")
        return ok
    finally:
        shutil.rmtree(d)


T = {"tests/test_new.py": TEST}
A = {"src/a.py": "a = 2\n"}
U, N, P, Q = "Changed, but not in the plan: ", "In the plan, but not changed: ", "Requirement not in the plan's Proof section: ", "Requirement that no new test names: "
OLD = {"docs/old.md": None, "docs/new/deep/name.md": BASE["docs/old.md"]}
ok = [
    case("match", plan(["src/a.py", "tests/test_new.py"]), {**A, **T}, (0, "The branch matches its plan.", "!Note")),
    case("undeclared and untouched", plan(["src/z.py", "tests/test_new.py"]), {**A, **T}, (1, U + "src/a.py", N + "src/z.py")),
    case("file with spaces", plan(["src/b c.py", "tests/test_new.py"]), {"src/b c.py": "b = 2\n", **T}, (0,)),
    case("file with spaces, undeclared", plan(["tests/test_new.py"]), {"src/b c.py": "b = 2\n", **T}, (1, U + "src/b c.py\n")),
    case("new file in new nested folders", plan(["src/x/y/z.py", "tests/test_new.py"]), {"src/x/y/z.py": "z\n", **T}, (0,)),
    case("folder entry", plan(["docs/new/", "docs/old.md", "tests/test_new.py"]), {**OLD, **T}, (0,)),
    case("folder entry, nothing in it changed", plan(["docs/new/", "tests/test_new.py"]), T, (1, N + "docs/new/")),
    case("rename, both paths planned", plan(["docs/old.md", "docs/new/deep/name.md", "tests/test_new.py"]), {**OLD, **T}, (0,)),
    case("rename, only new path planned", plan(["docs/new/deep/name.md", "tests/test_new.py"]), {**OLD, **T}, (1, U + "docs/old.md")),
    case("deleted file", plan(["docs/old.md", "tests/test_new.py"]), {"docs/old.md": None, **T}, (0,)),
    case("deleted file, undeclared", plan(["tests/test_new.py"]), {"docs/old.md": None, **T}, (1, U + "docs/old.md")),
    case("empty diff", plan(["src/a.py"]), {}, (1, N + "src/a.py", Q + "R1\n" + Q + "R2\n" + Q + "R10\n")),
    case("old ids in a test file don't count", plan(["src/a.py", "tests/test_a.py"]), {**A, "tests/test_a.py": BASE["tests/test_a.py"] + "# R1\n"},
         (1, Q + "R2", Q + "R10", "!" + Q + "R1\n")),
    case("renamed test file: old ids don't count", plan(["tests/test_a.py", "tests/test_z.py"]),
         {"tests/test_a.py": None, "tests/test_z.py": BASE["tests/test_a.py"]}, (1, Q + "R1\n")),
    case("deleted test file: ids don't count", plan(["tests/test_a.py"]), {"tests/test_a.py": None}, (1, Q + "R1\n")),
    case("id only in source", plan(["src/a.py"]), {"src/a.py": "# R1 R2 R10\n"}, (1, Q + "R1\n")),
    case("latest.py is not a test", plan(["src/latest.py"]), {"src/latest.py": "# R1 R2 R10\n"}, (1, Q + "R1\n")),
    case("R1 doesn't match R10", plan(["tests/test_new.py"]), {"tests/test_new.py": "# R10, R2\n"}, (1, Q + "R1\n", "!" + Q + "R10")),
    case("no new test", plan(["tests/test_new.py"], "- R1: t\n- R2: t\n- R10: no new test, test_a covers it\n"),
         {"tests/test_new.py": "# R1 R2\n"}, (0,)),
    case("requirement missing from proof", plan(["tests/test_new.py"], "- R1: t\n- R10: t\n"), T, (1, P + "R2\n")),
    case("plan edited on the branch", plan(["src/a.py", "tests/test_new.py"]), {**A, **T, "changes/x1/plan.md": plan(["src/a.py", "tests/test_new.py"]) + "\nmore\n"}, (0, "Note: this branch edits changes/x1/plan.md")),
    case("spec edited on the branch", plan(["src/a.py", "tests/test_new.py"]), {**A, **T, "changes/x1/spec.md": SPEC + "\nmore\n"}, (0, "Note: this branch edits changes/x1/spec.md")),
    case("file listed as : no change", plan(["tests/test_new.py"]).replace("## Files\n", "## Files\n- `src/b c.py`: no change. Used as it is.\n"), T, (0,)),
    case("two files on a line, no change", plan(["tests/test_new.py"]).replace("## Files\n", "## Files\n- `docs/old.md` and `README.md`: no change.\n- `src/a.py` and `src/b c.py` (no change): as they are\n"), T, (0,)),
    case("no change further on in the note", plan(["tests/test_new.py"]).replace("## Files\n", "## Files\n- `src/b c.py` (change): x: no change to y\n"), T, (1, N + "src/b c.py")),
    case("plan new on the branch", plan(["src/a.py", "tests/test_new.py"]), {**A, **T}, (0, "!Note"), merged_plan=False),
    case("file listed as (no change)", plan(["tests/test_new.py"]).replace("## Files\n", "## Files\n- `src/b c.py` (no change): used as it is\n"), T, (0,)),
    case("file listed as (no change), but changed", plan(["tests/test_new.py"]).replace("## Files\n", "## Files\n- `src/a.py` (no change): x\n"), {**A, **T}, (1, U + "src/a.py")),
    case("empty Files section", plan([]), A, (1, "Nothing to check")),
    case("spec without ids", plan(["src/a.py"]), A, (1, "Nothing to check"), spec="# Spec\n"),
    case("brackets and non-ASCII", plan(["app/[id]/página.tsx", "app/page.test.tsx"]), {"app/[id]/página.tsx": "x\n", "app/page.test.tsx": "// R1, R2, R10\n"}, (0,)),
    case("test file with spaces", plan(["tests/test my thing.py"]), {"tests/test my thing.py": TEST}, (0,)),
    case("colored and prefixless git config", plan(["src/a.py", "tests/test_new.py"]), {**A, **T}, (0,),
         setup=(("color.ui", "always"), ("diff.noprefix", "true"))),
]
if len(sys.argv) > 1:       # the printed template with its comments left in: unfilled, then filled in
    tpl = re.search(r"```markdown\n(# Plan: <title>.*?)```", Path(sys.argv[1]).read_text(), re.S)[1]
    ok.append(case("template, not filled in", tpl, {**A, **T}, (1, N + "<path>", P + "R1\n")))
    ok.append(case("template, filled in", tpl.replace("`<path>`", "`src/a.py`").replace("## Order", "- `tests/test_new.py` (new): x\n\n## Order", 1)
                   .replace("- <rule number>: <test", "- R1, R2: t\n- R10: <test"), {**A, **T}, (0, "The branch matches")))
print(sum(ok), "of", len(ok), "cases pass")
sys.exit(not all(ok))
