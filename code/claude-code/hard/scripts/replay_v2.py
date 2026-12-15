"""Replay a calibration run: apply the agent's saved diff to a fresh base, restore hidden tests, and show
which graded tests fail and how. Usage: python3 replay.py <session_id prefix or transcript stem>"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from tasklib import HARD, TASKS, PY, PY_EXTRA, A08_REPOS, pythonpath

key = sys.argv[1]
recs = [json.loads(l) for l in (HARD / "calibration_v2.jsonl").read_text().splitlines()]
r = next(r for r in recs if (r.get("session_id") or "").startswith(key) or key in (r.get("transcript") or ""))
t = json.loads((TASKS / r["task"] / "task.json").read_text())
print("task", r["task"], "model", r["model"], "rep", r["rep"], "grade", r["grade"], "transcript", r["transcript"])
d = Path(tempfile.mkdtemp(dir=HARD / "tmp"))
try:
    bdir = TASKS / t["id"] / "base"
    shutil.copytree(bdir if bdir.exists() else bdir.with_name("base.hold"), d, dirs_exist_ok=True)
    ap = subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=d, input=r.get("agent_diff", ""), text=True, capture_output=True)
    if ap.returncode:
        print("APPLY FAILED", ap.stderr[:500])
    for f in (TASKS / t["id"] / "hidden").rglob("*"):
        if f.is_file():
            shutil.copy2(f, d / f.relative_to(TASKS / t["id"] / "hidden"))
    py = PY if t["repo"] in A08_REPOS else PY_EXTRA
    from tasklib import run_pytest
    res = run_pytest(t, d, t["test_files"])
    bad = [x for x in t["f2p"] + t["p2p"] if res.get(x) != "PASSED"]
    print("failing graded tests:", len(bad), bad[:15])
    if bad:
        p = subprocess.run(["unshare", "-rn", py, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", "-o", "addopts=",
                            "-W", "ignore", "--timeout=60", *bad[:15]], cwd=d, capture_output=True, text=True,
                           env={"PATH": "/usr/bin:/bin", "PYTHONPATH": pythonpath(t, d), "HOME": str(d)})
        print(p.stdout[-6000:])
finally:
    shutil.rmtree(d, ignore_errors=True)
