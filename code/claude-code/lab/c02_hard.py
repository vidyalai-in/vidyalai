"""Part 2 (c02) follow-up: the workflow arms on the harder task set (hard_tasks.py).

Arms (Haiku, sandbox on, acceptEdits unless noted), with the full issue text in every arm:
  full          the issue
  full_verify   the issue + "reproduce with a failing test first, run the tests before finishing"
  full_plan     run 1 in --permission-mode plan, run 2 resumes the session and executes the plan

Prompts, verification text and plan flow are Part 2's (c02_workflow.py); the tasks, the prepared
Python env and the grader are the hard set's (hard_tasks.py). Part label c02h, own run cap.

Usage: python c02_hard.py run REPS [--workers N]     # every task x arm x rep, shuffled
       python c02_hard.py summary
"""

import json
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cc_run  # noqa: E402
import c02_workflow as c02  # noqa: E402
import hard_tasks as ht  # noqa: E402

PART = "c02h"
OUT = cc_run.ROOT / "c02h"
RESULTS = OUT / "results.jsonl"
ARMS = ["full", "full_verify", "full_plan"]
MODEL = "claude-haiku-5-5"
_lock = threading.Lock()


def record(task, arm, rep, recs, wd, extra):
    g = ht.grade(task, wd)
    row = dict(task=task["id"], arm=arm, rep=rep, model=MODEL, grade=g, resolved=g["resolved"],
               runs=[{k: v for k, v in r.items() if k not in ("model_usage", "result_text")} for r in recs],
               result_text=(recs[-1].get("result_text") or "")[:1500], **extra)
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(row) + "\n")
    return row


def run_one(task, arm, rep):
    ht.ensure_venv()
    wd = ht.task_workdir(task["id"])
    env = ht.dev_env(wd)
    extra = {}
    if arm == "full_plan":
        r1 = cc_run.run(c02.prompt_for(task, "full"), wd, PART, arm + "_1plan", model=MODEL, task=task["id"],
                        rep=rep, permission_mode="plan", extra_args=["--continue"], settings=c02.settings(),
                        env_extra=env)
        plan, result = c02.plan_text(r1["transcript"], wd)
        extra.update(plan=plan, plan_result=(result or "")[:3000], plan_diff=c02.diff(wd))
        recs = [r1]
        if r1.get("session_id"):
            recs.append(cc_run.run(c02.EXECUTE, wd, PART, arm + "_2exec", model=MODEL, task=task["id"], rep=rep,
                                   extra_args=["--resume", r1["session_id"]], settings=c02.settings(),
                                   env_extra=env))
    else:
        recs = [cc_run.run(c02.prompt_for(task, arm), wd, PART, arm, model=MODEL, task=task["id"], rep=rep,
                           settings=c02.settings(), env_extra=env)]
    for r in recs:
        if r.get("sandbox_enabled") is not True or r.get("sandbox_warning") or r.get("api_key_source") not in (None, "none"):
            raise RuntimeError(f"isolation check failed for {task['id']} {arm}: {r.get('sandbox_enabled')} "
                               f"{r.get('api_key_source')}")
    extra["diff"] = c02.diff(wd)   # before grading: grading copies the hidden tests in
    return record(task, arm, rep, recs, wd, extra)


def done():
    if not RESULTS.exists():
        return set()
    return {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())}


def main(reps, workers=3):
    OUT.mkdir(parents=True, exist_ok=True)
    tasks = ht.load_tasks()
    seen = done()
    jobs = [(t, a, r) for r in range(reps) for t in tasks for a in ARMS if (t["id"], a, r) not in seen]
    random.Random(7).shuffle(jobs)
    print(f"{len(tasks)} tasks, {len(jobs)} sessions to do", flush=True)
    stop = threading.Event()

    def one(ij):
        i, (t, a, r) = ij
        if stop.is_set():
            return
        if i < workers:
            time.sleep(8 * i)
        try:
            row = run_one(t, a, r)
            g = row["grade"]
            cost = sum(cc_run.cost_of(x) or 0 for x in row["runs"])
            print(f"{t['id']:36s} {a:12s} r{r} resolved={row['resolved']} f2p={g['f2p_pass']}/{g['f2p_total']} "
                  f"p2p_fail={g['p2p_fail']} turns={sum(x['num_turns'] or 0 for x in row['runs'])} ${cost:.4f}",
                  flush=True)
        except Exception as e:
            print(f"{t['id']} {a} r{r} ERROR {e}", flush=True)
            if "isolation" in str(e) or "cap" in str(e):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
        main(int(sys.argv[2]), w)
