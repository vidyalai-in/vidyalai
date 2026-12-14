"""Part 12 (c12): run the main schedule, one arm at a time, interleaved across arms and repeats so the
parallel repeats are spaced out. Skips (set, arm, rep) rows already in results.jsonl. Stops on an
isolation failure or a run-cap error. Written for this article by the AI writing agent.

Usage: python schedule.py JOBS     e.g.  long:seq,one,sub,par:0-2  short:seq,one,sub,par:0-2
"""

import os
import json
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../lab'))
import c12_parallel as c12  # noqa: E402


def done():
    p = c12.RESULTS
    if not p.exists():
        return set()
    return {(r["set"], r["arm"], r["rep"], r["model"]) for r in map(json.loads, p.read_text().splitlines())}


def parse(specs):
    jobs = []
    per = []
    for s in specs:
        setname, arms, reps = s.split(":")
        a, b = map(int, reps.split("-"))
        per.append([(setname, arm, rep) for rep in range(a, b + 1) for arm in arms.split(",")])
    # interleave: rep-major within each spec, specs alternated
    while any(per):
        for lst in per:
            if lst:
                jobs.append(lst.pop(0))
    return jobs


if __name__ == "__main__":
    model = "claude-haiku-5-5"
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--model" in sys.argv:
        model = sys.argv[sys.argv.index("--model") + 1]
    for s, a, r in parse(args):
        if (s, a, r, model) in done():
            continue
        t0 = time.time()
        print(f"{time.strftime('%H:%M:%S')} start {s} {a} r{r} {model}", flush=True)
        try:
            row = c12.ARMS[a](s, r, model)
            g = row["grades"]
            cost = sum(x["cost"] for x in row["sessions"] + row.get("resolutions", []))
            print(f"{time.strftime('%H:%M:%S')} done {s} {a} r{r} wall={row['wall_e2e']:.0f}s "
                  f"resolved={sum(v['resolved'] for v in g.values())}/4 cost=${cost:.4f} "
                  f"merges={[m['status'] for m in row.get('merges', [])]} harness={row['harness_commits']}",
                  flush=True)
        except Exception as e:
            print(f"ERROR {s} {a} r{r}: {e}", flush=True)
            traceback.print_exc()
            if "isolation" in str(e) or "cap" in str(e):
                break
            if "limit" in str(e).lower():
                time.sleep(600)
        time.sleep(5)
