"""Part 6: run the shell step of the article's workflow in a local clone laid out the way GitHub checks out a pull request.

    python s06_ci_check.py article.md    # script and workflow exactly as printed. The workflow itself is not run on GitHub.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ART = Path(sys.argv[1]).read_text()
SCRIPT = re.search(r'```python\n("""Compare a branch with its plan.*?)```', ART, re.S)[1]
STEP = textwrap.dedent(re.search(r"        run: \|\n(.*?)```", ART, re.S)[1])
SPEC = "# Spec\n### R1. One\nA rule.\n"
PLAN = "# Plan\n\n## Files\n- `a.py`: x\n- `tests/test_a.py`: y\n\n## Proof\n- R1: t\n"


def go(name, branch, work, code, text, merged_plan):
    top = Path(tempfile.mkdtemp(prefix="s06-ci-"))
    g = lambda d, *a: subprocess.run(["git", "-C", str(d), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid", *a],
                                     check=True, capture_output=True, text=True).stdout.strip()
    try:
        src, co = top / "src", top / "checkout"
        src.mkdir()
        put = lambda files: [((src / k).parent.mkdir(parents=True, exist_ok=True), (src / k).write_text(v)) for k, v in files.items()]
        docs = {"changes/cr01/plan.md": PLAN, "changes/cr01/spec.md": SPEC}
        g(src, "init", "-qb", "main")
        put({"tools/plan_check.py": SCRIPT, "a.py": "1\n", "b.py": "1\n", **(docs if merged_plan else {})})
        g(src, "add", "-A"); g(src, "commit", "-qm", "base"); g(src, "switch", "-qc", branch)
        put({**({} if merged_plan else docs), **work})
        g(src, "add", "-A"); g(src, "commit", "-qm", "work"); g(src, "switch", "-q", "main")
        put({"other.py": "main moved on\n"}); g(src, "add", "-A"); g(src, "commit", "-qm", "later on main")
        g(top, "clone", "-q", str(src), str(co))                                   # fetch-depth: 0 gives every branch
        g(co, "checkout", "-q", "--detach", "origin/main"); g(co, "merge", "-q", "--no-ff", "-m", "merge", f"origin/{branch}")
        p = subprocess.run(["bash", "-e", "-c", STEP], cwd=co, capture_output=True, text=True,
                           env={**os.environ, "CHANGE": branch, "BASE": "main"})
        ok = p.returncode == code and text in p.stdout
        print("ok  " if ok else "FAIL", name, "" if ok else (p.returncode, p.stdout, p.stderr))
        return ok
    finally:
        shutil.rmtree(top)


GOOD = {"a.py": "2\n", "tests/test_a.py": "# R1\n"}
r = [go("match, plan merged earlier", "cr01", GOOD, 0, "The branch matches its plan.", True),
     go("match, plan on the branch", "cr01", GOOD, 0, "The branch matches its plan.", False),
     go("drift", "cr01", {**GOOD, "b.py": "2\n"}, 1, "Changed, but not in the plan: b.py", True),
     go("branch without a plan", "fix-typo", {"b.py": "2\n"}, 0, "nothing to compare", True),
     go("branch name with shell characters", "x-$(id);y", {"b.py": "2\n"}, 0, "changes/x-$(id);y/plan.md", True)]
sys.exit(not all(r))
