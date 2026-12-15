"""After a hand fix to a task's base (recorded in CHANGES.md), re-run the hidden tests on base: F2P tests that now
pass move to P2P; P2P must still pass; recompute gold_diff_lines against HEAD. Usage: revalidate_v2.py TASK_ID"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from tasklib import HARD, TASKS, run_pytest
from harvest import fresh_copy
tid = sys.argv[1]
tj = TASKS / tid / "task.json"; t = json.loads(tj.read_text())
chk = Path(tempfile.mkdtemp(dir=HARD / "tmp")); gold = Path(tempfile.mkdtemp(dir=HARD / "tmp"))
try:
    shutil.copytree(TASKS / tid / "base", chk, dirs_exist_ok=True)
    shutil.copytree(TASKS / tid / "hidden", chk, dirs_exist_ok=True)
    r = run_pytest(t, chk, t["test_files"])
    now_pass = [x for x in t["f2p"] if r.get(x) == "PASSED"]
    p2p_bad = [x for x in t["p2p"] if r.get(x) != "PASSED"]
    t["f2p"] = [x for x in t["f2p"] if x not in now_pass]
    t["p2p"] = sorted(t["p2p"] + now_pass)
    fresh_copy(HARD / "repos" / t["repo"], gold)
    d = subprocess.run(["diff", "-ru", str(chk / t["src_prefix"]), str(gold / t["src_prefix"])], capture_output=True, text=True).stdout
    t["gold_diff_lines"] = sum(1 for l in d.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---")))
    t["valid"] = bool(t["f2p"]) and not p2p_bad
    t["base_fixups"] = t.get("base_fixups", []) + [sys.argv[2] if len(sys.argv) > 2 else "hand fix"]
    tj.write_text(json.dumps(t, indent=1))
    print(tid, "f2p", len(t["f2p"]), "moved_to_p2p", len(now_pass), "p2p_bad", p2p_bad[:5], "gold_diff", t["gold_diff_lines"], "valid", t["valid"])
finally:
    shutil.rmtree(chk, ignore_errors=True); shutil.rmtree(gold, ignore_errors=True)
