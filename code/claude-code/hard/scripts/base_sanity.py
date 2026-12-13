"""For each task: run the repo's whole test suite on gold (HEAD) and on the base with hidden tests restored;
report tests that pass on gold but fail on base and are not F2P (or deliberately dropped F2P). A non-empty
list means the revert broke something beyond the issue (an unrealistic base)."""
import json, shutil, subprocess, sys, tempfile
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
        targets = [tests]
        if t["repo"] == "tomlkit":  # its toml-test data is a git submodule that is not checked out
            targets = sorted(str(p.relative_to(g)) for p in (g / tests).glob("test_*.py") if p.name != "test_toml_tests.py")
        if t["repo"] == "sqlglot":  # these need duckdb / setuptools, which the graded files do not
            skip = {"test_executor.py", "test_optimizer.py", "test_sqlglotc.py"}
            targets = ["tests/dialects", "tests/test_parser.py", "tests/test_tokens.py", "tests/test_transpile.py",
                       "tests/test_generator.py", "tests/test_expressions.py"]  # full suite is too slow here
        if t["repo"] == "sympy":  # the whole suite takes hours: run the touched modules' test dirs
            targets = sorted({str(Path(f).parent) for f in t["test_files"]})
        rg = run_pytest(t, g, targets, timeout=900); rb = run_pytest(t, b, targets, timeout=900)
        known = set(t["f2p"]) | set(t.get("dropped_f2p", {}))
        extra = sorted(x for x, s in rg.items() if s == "PASSED" and rb.get(x) != "PASSED" and x not in known
                       and not any(x.split("[")[0] == k.split("[")[0] for k in known))
        return tid, len(rg), len(rb), extra
    finally:
        shutil.rmtree(g, ignore_errors=True); shutil.rmtree(b, ignore_errors=True)

if __name__ == "__main__":
    ids = sys.argv[1:] or [s["id"] for s in json.loads((HARD / "spec_all.json").read_text())]
    out = {}
    with ProcessPoolExecutor(2) as ex:
        for tid, ng, nb, extra in ex.map(check, ids):
            out[tid] = extra
            print(f"{tid:45s} gold={ng} base={nb} extra_fail={len(extra)} {extra[:4]}", flush=True)
    f = HARD / "base_sanity.json"
    prev = json.loads(f.read_text()) if f.exists() else {}
    f.write_text(json.dumps(prev | out, indent=1))
