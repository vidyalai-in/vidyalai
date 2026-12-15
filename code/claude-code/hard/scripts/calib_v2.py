"""Calibration driver for the v2 extension (part label cal2). Uses hard_tasks.run_task unchanged, with:
results in hard/calibration_v2.jsonl (the v1 calibration.jsonl is left untouched), the work dir's git identity
set to lab / lab@example.invalid before the run, own caps (100 Haiku, 10 Sonnet for cal2), 2 workers.

Usage: python calib_v2.py MODEL REPS [--arm ARM] [--spec FILE] [--workers N] ID [ID ...]
"""
import os
import json, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import cc_run, hard_tasks  # noqa: E402

hard_tasks.PART = "cal2"
hard_tasks.RESULTS = hard_tasks.HARD / "calibration_v2.jsonl"
CAP = {"haiku": 100, "sonnet": 10}
_orig_wd = hard_tasks.task_workdir
_cap_lock = threading.Lock()


def task_workdir(task_id):
    wd = _orig_wd(task_id)
    for k, v in (("user.name", "lab"), ("user.email", "lab@example.invalid")):
        subprocess.run(["git", "-C", str(wd), "config", k, v], check=True)
    return wd


hard_tasks.task_workdir = task_workdir


def used():
    n = {"haiku": 0, "sonnet": 0}
    for l in cc_run.USAGE.read_text().splitlines():
        r = json.loads(l)
        if r["part"] == "cal2":
            n["haiku" if "haiku" in r["model"] else "sonnet"] += 1
    return n


def main():
    model, reps, args = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    arm, spec, workers = "baseline", "spec_v2_cands.json", 2
    while args[:1] and args[0].startswith("--"):
        if args[0] == "--arm": arm = args[1]
        elif args[0] == "--spec": spec = args[1]
        elif args[0] == "--workers": workers = min(2, int(args[1]))
        args = args[2:]
    tasks = hard_tasks.load_tasks(args or None, spec=spec)
    done = set()
    if hard_tasks.RESULTS.exists():
        done = {(r["arm"], r["model"], r["task"], r["rep"]) for r in map(json.loads, hard_tasks.RESULTS.read_text().splitlines())}
    jobs = [(t, r) for r in range(reps) for t in tasks if (arm, model, t["id"], r) not in done]
    print(f"{len(jobs)} runs to do; used so far {used()}", flush=True)
    kind = "haiku" if "haiku" in model else "sonnet"
    inflight = [0]

    def one(i_job):
        i, (t, r) = i_job
        with _cap_lock:
            if used()[kind] + inflight[0] + 1 > CAP[kind]:
                print(f"{t['id']} r{r} SKIP cap", flush=True); return
            inflight[0] += 1
        if i < workers:
            time.sleep(10 * i)
        try:
            rec = hard_tasks.run_task(t, model=model, rep=r, arm=arm)
            print(f"{t['id']:38s} r{r} resolved={rec['resolved']} f2p={rec['grade']['f2p_pass']}/"
                  f"{rec['grade']['f2p_total']} p2p_fail={rec['grade']['p2p_fail']} turns={rec['num_turns']} "
                  f"${rec['run_cost_usd'] or 0:.4f} {rec['wall_s']}s {rec['subtype']} sb={rec['sandbox_enabled']} "
                  f"key={rec['api_key_source']}", flush=True)
        except Exception as e:
            print(f"{t['id']} r{r} ERROR {e}", flush=True)
        finally:
            with _cap_lock:
                inflight[0] -= 1

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


if __name__ == "__main__":
    main()
