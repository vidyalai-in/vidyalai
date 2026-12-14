"""Main c11 run: every PR x arm x rep, at most 2 sessions at once, resumable (skips done rows)."""
import os
import random, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c11_review as r

ARMS = [("plain", "claude-haiku-5-5", 2), ("tests", "claude-haiku-5-5", 2), ("skill", "claude-haiku-5-5", 2),
        ("plain", "claude-sonnet-5-5", 1)]
which = sys.argv[1:] or ["haiku", "sonnet"]
jobs = []
for rep in range(2):
    for arm, model, reps in ARMS:
        if rep >= reps or model.split("-")[1] not in which:
            continue
        for t in r.tasks():
            name = ("skilllow" if arm == "skill" else arm) + "-" + model.split("-")[1]
            jobs.append((t, arm, model, rep, name))
random.Random(11).shuffle(jobs)
jobs.sort(key=lambda j: j[3])        # all rep 0 first
done = r.done()
jobs = [j for j in jobs if (j[0], j[4], j[3]) not in done]
print(f"{len(jobs)} runs to do", flush=True)
stop = threading.Event()

def one(ij):
    i, (t, arm, model, rep, name) = ij
    if stop.is_set():
        return
    if i < 2:
        time.sleep(10 * i)
    try:
        row = r.review(t, arm, rep=rep, model=model, level="low")
        run = row["run"]
        n = len(row["findings"] or []) if row["findings"] is not None else None
        print(f"{t:36s} {name:14s} r{rep} findings={n} via={row['via']} turns={run['num_turns']} "
              f"${run['run_cost_usd'] or 0:.4f} {run['wall_s']}s {run['subtype']} err={run['is_error']}", flush=True)
        if run["is_error"] and "limit" in (row.get("result_text") or "").lower():
            print("LIMIT HIT, stopping", flush=True); stop.set()
    except Exception as e:
        print(f"{t} {name} r{rep} ERROR {e}", flush=True); traceback.print_exc()
        if "sandbox" in str(e) or "cap" in str(e):
            stop.set()

with ThreadPoolExecutor(max_workers=2) as ex:
    list(ex.map(one, enumerate(jobs)))
print("DONE", flush=True)
