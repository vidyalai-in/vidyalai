"""Calibration: does each hidden test fail on the base app, pass on a solution built from the full fact sheet,
and leave room when the agent only gets the ticket?"""
import sys
from concurrent.futures import ThreadPoolExecutor
import sdlc_lab as L

def base():
    import shutil
    for cr in L.ALL:
        wd = L.workdir(f"base-{cr}")
        g = L.grade(cr, wd); shutil.rmtree(wd)
        print(cr, "passes on base:", [f for f, v in g["facts"].items() if v], "old ok:", g["old_ok"], g["tail"][-300:], flush=True)

def prompt(cr, arm):
    if arm == "full":
        return L.ticket(cr) + "\n## Rules\n\n" + L.fact_lines(cr) + L.ASK
    return L.ticket(cr) + L.ASK

def go(args):
    cr, arm, model, rep = args
    if L.done("scal", arm, cr, rep, model):
        return
    r = L.run_cr("scal", arm, cr, prompt(cr, arm), rep, model)
    g = r["grade"]
    print(arm, model[7:12], cr, f"{g['passed']}/{g['total']}", {k: v for k, v in g["kinds"].items()},
          "old", g["old_ok"], "fail", [f for f, v in g["facts"].items() if not v], f"{r['wall_s']:.0f}s ${r['run_cost_usd']:.3f}",
          r["num_turns"], "ERR" if r["is_error"] else "", g["tail"][-200:], flush=True)

if __name__ == "__main__":
    if sys.argv[1] == "base":
        base()
    else:
        arm, model = sys.argv[1], {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}[sys.argv[2]]
        crs = sys.argv[3].split(",") if len(sys.argv) > 3 else L.ALL
        with ThreadPoolExecutor(3) as ex:
            list(ex.map(go, [(c, arm, model, 0) for c in crs]))
