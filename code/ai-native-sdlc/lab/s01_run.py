"""Part 1 baseline: each change request given to the agent as its ticket and nothing else.

python s01_run.py ticket haiku 0,1,2          # 12 requests x 3 repeats
python s01_run.py ticket sonnet 0
"""
import sys
from concurrent.futures import ThreadPoolExecutor

import sdlc_lab as L

MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}


def go(job):
    arm, model, cr, rep = job
    if L.done("s01", arm, cr, rep, model):
        return None
    r = L.run_cr("s01", arm, cr, L.ticket(cr) + L.ASK, rep, model)
    g = r["grade"]
    print(arm, model[7:13], cr, f"r{rep}", f"{g['passed']}/{g['total']}", g["kinds"], "old", g["old_ok"],
          f"{r['wall_s']:.0f}s ${r['run_cost_usd'] or 0:.3f} turns {r['num_turns']}", "sandbox", r["sandbox_enabled"],
          "ERROR " + str(r["subtype"]) if r["is_error"] else "", g["tail"][-200:], flush=True)
    return r["is_error"]


if __name__ == "__main__":
    arm, model = sys.argv[1], MODELS[sys.argv[2]]
    reps = [int(x) for x in sys.argv[3].split(",")]
    crs = sys.argv[4].split(",") if len(sys.argv) > 4 else L.DEV
    jobs = [(arm, model, cr, rep) for rep in reps for cr in crs]
    with ThreadPoolExecutor(2) as ex:
        for err in ex.map(go, jobs):
            if err:
                ex.shutdown(cancel_futures=True)
                sys.exit("stopped: a run returned an error")
