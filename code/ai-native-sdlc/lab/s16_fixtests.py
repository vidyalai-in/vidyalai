"""Part 16, added after the first results: did the fix rounds repair something real? No model involved.

For every fix round, the tests of the final branch run on the final code and again on the code as it was before the review. A test that
passes after and fails before shows behavior that the review changed.      python s16_fixtests.py -> s16/fixtests.json
"""
import json
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import s16_loop as X
import sdlc_lab as L


def apply(name, d):
    """The app's own folders after a saved patch. changes/ is left out, because the base app doesn't have it."""
    import subprocess
    shutil.copytree(L.APP, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    subprocess.run(["git", "init", "-q"], cwd=d, check=True)
    subprocess.run(["git", "apply", "--whitespace=nowarn", "--exclude=changes/*", "--exclude=*.pyc", "-"], cwd=d, check=True, text=True, input=(X.OUT / "patches" / name).read_text())
    shutil.rmtree(d / ".git")


def one(f):
    before = {"intent-review": "intent", "full": "full-build"}[f["arm"]]
    tail = f"{f['task']}-{f['model']}-r{f['rep']}.diff"
    top = Path(tempfile.mkdtemp(prefix="s16-fix-"))
    try:
        apply(f"{before}-{tail}", top / "before"); apply(f"{f['arm']}-{tail}", top / "after")
        same = all((top / "before" / p.relative_to(top / "after")).exists() and (top / "before" / p.relative_to(top / "after")).read_bytes() == p.read_bytes()
                   for p in (top / "after/lendline").rglob("*") if p.is_file())
        after, _ = L.pytest_boxed(top / "after", ["tests"])
        shutil.rmtree(top / "after/lendline"); shutil.copytree(top / "before/lendline", top / "after/lendline")
        old, _ = L.pytest_boxed(top / "after", ["tests"])
        own, _ = L.pytest_boxed(top / "before", ["tests"])
        return dict(arm=f["arm"], task=f["task"], rep=f["rep"], model=f["model"], code_changed=not same, new_tests=len(set(after) - set(own)),
                    fail_before=sorted(k.split("::")[-1] for k, ok in after.items() if ok and not old.get(k, False)),
                    missing_before=sorted(k for k in after if k not in old), red_after=sorted(k for k, ok in after.items() if not ok))
    finally:
        shutil.rmtree(top)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(one, X.rows("fixes.jsonl")))
    (X.OUT / "fixtests.json").write_text(json.dumps(out, indent=1))
    for r in out:
        print(r)
