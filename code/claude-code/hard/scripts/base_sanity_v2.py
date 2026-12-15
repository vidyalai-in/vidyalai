"""base_sanity.py's check for the v2 tasks, with per-repo targets, writing base_sanity_v2.json
(the v1 base_sanity.json is left as is). Targets: sympy = test dirs of the touched modules (as v1);
astroid = the task's test files + tests/brain (full suite too slow); others = every tests/**/test_*.py file
that collects on gold."""
import json, shutil, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from tasklib import HARD, TASKS, run_pytest
from harvest import CFG, fresh_copy

def check(tid):
    t = json.loads((TASKS / tid / "task.json").read_text())
    tests = CFG[t["repo"]][1]
    g = Path(tempfile.mkdtemp(dir=HARD / "tmp")); b = Path(tempfile.mkdtemp(dir=HARD / "tmp"))
    try:
        fresh_copy(HARD / "repos" / t["repo"], g)
        shutil.copytree(TASKS / tid / "base", b, dirs_exist_ok=True)
        shutil.copytree(TASKS / tid / "hidden", b, dirs_exist_ok=True)
        if t["repo"] == "sympy":
            targets = sorted({str(Path(f).parent) for f in t["test_files"]})
        elif t["repo"] == "astroid":
            targets = sorted(set(t["test_files"]) | {"tests/brain"})
        else:
            targets = sorted(str(p.relative_to(g)) for p in (g / tests).rglob("test_*.py"))
            if t["repo"] == "packaging":  # the full suite timed out (tags/manylinux tests); the marker/requirement area
                targets = [f for f in targets if f.split("/")[-1] in ("test_markers.py", "test_requirements.py",
                           "test_specifiers.py", "test_version.py", "test_metadata.py", "test_dependency_groups.py")]
            if t["repo"] == "markdown":
                targets = [tests]
        targets = ["--continue-on-collection-errors", *targets]  # one uncollectable file (missing dep) must not stop the run
        rg = run_pytest(t, g, targets, timeout=1500); rb = run_pytest(t, b, targets, timeout=1500)
        known = set(t["f2p"]) | set(t.get("dropped_f2p", {}))
        extra = sorted(x for x, s in rg.items() if s == "PASSED" and rb.get(x) != "PASSED" and x not in known
                       and not any(x.split("[")[0] == k.split("[")[0] for k in known))
        return tid, len(rg), len(rb), extra
    finally:
        shutil.rmtree(g, ignore_errors=True); shutil.rmtree(b, ignore_errors=True)

if __name__ == "__main__":
    out = {}
    f = HARD / "base_sanity_v2.json"
    with ProcessPoolExecutor(2) as ex:
        for tid, ng, nb, extra in ex.map(check, sys.argv[1:]):
            out[tid] = dict(gold=ng, base=nb, extra_fail=extra)
            print(f"{tid:45s} gold={ng} base={nb} extra_fail={len(extra)} {extra[:4]}", flush=True)
            prev = json.loads(f.read_text()) if f.exists() else {}
            f.write_text(json.dumps(prev | out, indent=1))
