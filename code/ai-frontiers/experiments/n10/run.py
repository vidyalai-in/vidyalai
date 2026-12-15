"""Run sessions x arms in threads. Usage: run.py OUTDIR SEEDS ARMS [WORKERS] [N_TURNS]
SEEDS like 0-19, ARMS comma list. Each (seed, arm) writes OUTDIR/<arm>-s<seed>.jsonl; finished pairs are skipped."""
import os
import json, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import compact as C, ledger

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
a, b = sys.argv[2].split("-") if "-" in sys.argv[2] else (sys.argv[2], sys.argv[2])
seeds = list(range(int(a), int(b) + 1))
arms = sys.argv[3].split(",")
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
n_turns = int(sys.argv[5]) if len(sys.argv) > 5 else None
cl = ledger.client()

def done(p):
    return p.exists() and any('"event": "done"' in l for l in p.open())

def job(seed, arm):
    p = out / f"{arm}-s{seed}.jsonl"
    if done(p):
        return f"skip {arm} s{seed}"
    if p.exists():
        p.unlink()  # restart an unfinished pair from scratch
    sess = C.make_session(seed)
    sp = out / f"session-s{seed}.json"
    if not sp.exists():
        sp.write_text(json.dumps(sess))
    t0 = time.time()
    r = C.run_arm(cl, sess, arm, p, n_turns=n_turns)
    return f"{arm} s{seed} ${r['stats']['cost']:.4f} calls={r['stats']['calls']} peak={r['stats']['peak']} {time.time()-t0:.0f}s"

jobs = [(s, a) for s in seeds for a in arms]
with ThreadPoolExecutor(workers) as ex:
    futs = {ex.submit(job, s, a): (s, a) for s, a in jobs}
    for f in as_completed(futs):
        try:
            print(f.result(), flush=True)
        except ledger.BudgetExceeded as e:
            print("BUDGET", futs[f], e, flush=True)
        except Exception:
            print("ERROR", futs[f], traceback.format_exc(), flush=True)
print("spent n10:", sum(e["cost"] for e in ledger._entries() if e["part"] == "n10"))
