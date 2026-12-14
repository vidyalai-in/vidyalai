"""Extra arm: /code-review at level medium, Haiku, 1 run per PR, 2 sessions at once."""
import os
import sys, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c11_review as r
done = r.done()
jobs = [t for t in r.tasks() if (t, "skillmedium-haiku", 0) not in done]
print(len(jobs), "runs to do", flush=True)
def one(it):
    i, t = it
    if i < 2: time.sleep(8 * i)
    try:
        row = r.review(t, "skill", rep=0, level="medium")
        run = row["run"]
        print(f"{t:36s} skillmedium r0 findings={None if row['findings'] is None else len(row['findings'])} via={row['via']} "
              f"turns={run['num_turns']} ${run['run_cost_usd'] or 0:.4f} {run['wall_s']}s {run['subtype']} err={run['is_error']}", flush=True)
    except Exception as e:
        print(t, "ERROR", e, flush=True)
with ThreadPoolExecutor(max_workers=2) as ex:
    list(ex.map(one, enumerate(jobs)))
print("DONE", flush=True)
