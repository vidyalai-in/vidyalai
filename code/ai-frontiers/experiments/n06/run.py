"""Run arms x tasks x repeats for AI Frontiers Part 6; resumable (skips runs with a summary.json).

usage: run.py ARM[,ARM...] TASK[,TASK...]|all REPEATS [PARALLEL_RUNS]
ARM is <label>:<n_agents>x<turns_each>, e.g. solo:1x40 team4:4x10
"""
import json, sys, traceback
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import os
import swarm, ledger
swarm.OUT_CAP = int(os.environ.get("OUT_CAP", "1000"))

arms = []
for a in sys.argv[1].split(","):
    label, spec = a.split(":")
    n, b = spec.split("x")
    assigned = b.endswith("a")
    arms.append((label, int(n), int(b.rstrip("a")), assigned))
tasks = swarm.task_names() if sys.argv[2] == "all" else sys.argv[2].split(",")
reps = [int(r) for r in sys.argv[3].split("-")] if "-" in sys.argv[3] else list(range(1, int(sys.argv[3]) + 1))
if len(reps) == 2 and "-" in sys.argv[3]:
    reps = list(range(reps[0], reps[1] + 1))
par = int(sys.argv[4]) if len(sys.argv) > 4 else 3

jobs = [(label, n, b, asg, t, r) for r in reps for t in tasks for (label, n, b, asg) in arms]
stop = False

def one(job):
    global stop
    label, n, b, asg, t, r = job
    rid = f"{label}-{t}-r{r}"
    if (swarm.RUNS / rid / "summary.json").exists() or stop:
        return None
    claim = swarm.RUNS / f"{rid}.claim"
    try:
        os.close(os.open(claim, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        return None
    try:
        s = swarm.run_team(t, n, b, rid, assigned=asg)
        print(f"{rid}: {s['passed']}/{s['total']} wall {s['wall_s']}s ${s['cost']:.4f} calls {s['calls']} merges {s['merge_commits']}", flush=True)
        return s
    except ledger.BudgetExceeded as e:
        stop = True
        print(f"{rid}: BUDGET {e}", flush=True)
    except Exception:
        print(f"{rid}: ERROR\n{traceback.format_exc()}", flush=True)
        claim.unlink(missing_ok=True)

with ThreadPoolExecutor(par) as ex:
    list(ex.map(one, jobs))
print(ledger.report())
