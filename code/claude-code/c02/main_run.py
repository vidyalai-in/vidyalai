"""Main c02 run: 23 main tasks x 5 arms (vague_plan = 2 runs), 2 concurrent workers, resumable."""
import os
import json, random, sys, threading, time, traceback
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c02_workflow as w, cc_run

ARMS = ["vague", "vague_verify", "full", "full_verify", "vague_plan"]
T = {t['id']: t for t in cc_run.load_tasks()}
dev, main = w.split_tasks()
done = set()
if w.RESULTS.exists():
    for l in w.RESULTS.read_text().splitlines():
        r = json.loads(l); done.add((r['task'], r['arm']))
jobs = [(t, a) for t in main for a in ARMS if (t, a) not in done]
random.Random(7).shuffle(jobs)
print(f"{len(jobs)} jobs to run", flush=True)
lock = threading.Lock()
retries = {"n": 0}

def limited(row):
    for r in row["runs"]:
        txt = (r.get("result_text") or "").lower()
        if r.get("is_error") and ("limit" in txt or "rate" in txt or "overloaded" in txt):
            return True
    return False

def worker(k):
    while True:
        with lock:
            if not jobs: return
            t, a = jobs.pop(0)
        try:
            row = w.run_plan(T[t]) if a == "vague_plan" else w.run_simple(T[t], a)
            rs = row["runs"]
            print(f"[{k}] {time.strftime('%H:%M:%S')} {t} {a} resolved={row['grade'].get('resolved')} "
                  f"turns={[r['num_turns'] for r in rs]} cost={sum(r['total_cost_usd'] or 0 for r in rs):.4f} "
                  f"err={[r['is_error'] for r in rs]} sub={[r['subtype'] for r in rs]} sb={[r['sandbox_enabled'] for r in rs]}",
                  flush=True)
            if any(r.get("sandbox_enabled") is not True or r.get("sandbox_warning") for r in rs):
                print("SANDBOX NOT ENABLED: stopping", flush=True); jobs.clear(); return
            if limited(row):
                print(f"[{k}] usage/rate limit hit; sleeping 10 min", flush=True)
                time.sleep(600)
        except Exception:
            traceback.print_exc(); print(f"[{k}] job {t} {a} failed", flush=True)
            if "run cap reached" in traceback.format_exc():
                jobs.clear(); return

ths = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
[th.start() for th in ths]; [th.join() for th in ths]
print("DONE", flush=True)
