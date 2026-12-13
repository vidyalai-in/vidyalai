"""Show how a pre-built task's fail-to-pass tests fail on the buggy base (hidden tests restored).
Usage: python3 fail_detail.py TASK_ID [--gold]   (--gold: apply the real fix first; everything should pass)
Runs in a temp copy; never touches the task dir or the repos."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from tasklib import HARD, TASKS, PY, PY_EXTRA, A08_REPOS, pythonpath

tid = sys.argv[1]
t = json.loads((TASKS / tid / "task.json").read_text())
d = Path(tempfile.mkdtemp(dir=HARD / "tmp"))
try:
    bdir = TASKS / tid / "base"
    shutil.copytree(bdir if bdir.exists() else bdir.with_name("base.hold"), d, dirs_exist_ok=True)
    for f in (TASKS / tid / "hidden").rglob("*"):
        if f.is_file():
            shutil.copy2(f, d / f.relative_to(TASKS / tid / "hidden"))
    if "--gold" in sys.argv:
        c = next(json.loads(l) for l in (HARD / "candidates" / f"{t['repo']}.jsonl").read_text().splitlines()
                 if json.loads(l)["commit"] == t["commit_fix"])
        subprocess.run(["git", "apply", "-"], cwd=d, input=c["diff"], text=True, check=True)
    py = PY if t["repo"] in A08_REPOS else PY_EXTRA
    p = subprocess.run(["unshare", "-rn", py, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", "-o", "addopts=",
                        "-W", "ignore", "--timeout=60", *t["f2p"]], cwd=d, capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin", "PYTHONPATH": pythonpath(t, d), "HOME": str(d)})
    print(p.stdout[-12000:])
finally:
    shutil.rmtree(d, ignore_errors=True)
