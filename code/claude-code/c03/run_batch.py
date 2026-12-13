"""Run a list of (arm, task, rep[, model]) jobs, at most 2 concurrently, appending results (resumable)."""
import os
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c03_memory as m  # noqa: E402

jobs = json.loads(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].startswith("[") else json.load(open(sys.argv[1]))
out = sys.argv[2] if len(sys.argv) > 2 else str(m.RESULTS / "runs.jsonl")
workers = int(sys.argv[3]) if len(sys.argv) > 3 else 2
seen = m.done(out)
todo = [j for j in jobs if (j[0], j[1], j[2], j[3] if len(j) > 3 else "claude-haiku-5-5") not in seen]
print(f"{len(todo)} jobs to run", flush=True)
for a in {j[0] for j in todo}:
    m.arm_source(a)


def one(j):
    arm, task, rep = j[:3]
    model = j[3] if len(j) > 3 else "claude-haiku-5-5"
    for attempt in range(3):
        rec = m.run_task(arm, task, rep, model=model)
        if not rec["is_error"] or rec["num_turns"]:
            break
        err = rec.get("result_text", "")
        print(f"error {arm} {task} r{rep}: {rec['subtype']} {err[:200]}", flush=True)
        if "limit" in err.lower() or "rate" in err.lower():
            time.sleep(300)
        else:
            break
    if not rec.get("sandbox_enabled"):
        raise SystemExit("SANDBOX NOT ENABLED: stopping")
    m.save(rec, out)
    g = rec["grade"]
    print(f"{arm:8s} {task} r{rep} {model[7:12]} func={g['functional']} adh={g['conv']['adherence']:.2f} "
          f"{g['conv']['checks']} turns={rec['num_turns']} ${rec['total_cost_usd']:.4f} "
          f"first={rec['first_request'] and rec['first_request']['total']} {rec['wall_s']}s", flush=True)


with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
