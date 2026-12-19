"""Run the queue model with inputs taken from the measured repos. Output: s02/sim.json.

Measured inputs (resampled): PR size, CI minutes, share of PRs sent back with requested changes.
Assumed inputs (not visible in GitHub data): 8 developers, 35% of their time spent writing code, minutes a review takes.
Calibrated input: developer pace, set so the baseline median wait for a first review matches the measured one."""
import json, pathlib, statistics, sys
from functools import partial
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from s02_queue import simulate
from s02_stages import REPOS, load, stages, D
R = pathlib.Path(__file__).resolve().parents[1]; SEEDS = 400
WORK = 40 / 168                                                       # calendar hours -> working hours
def review_h(lines, split=1, base=10, per_hour=300, cap=3.0): return (base + min(60 * cap / split, 60 * lines / per_hour)) / 60
def inputs(repos):
    sizes, ci, ch, picks = [], [], [], []
    rng = np.random.default_rng(1)
    for r in repos:                                                  # the same number of PRs from every repo, so no repo dominates
        P, E, H, M = load(r); by = {p["number"]: p for p in P["prs"]}
        X = [stages(by[e["number"]], e, H[e["number"]]) for e in E["prs"] if by[e["number"]]["mergedAt"] and by[e["number"]]["baseRefName"] == M["branch"] and by[e["number"]]["author_kind"] == "human"]
        take = lambda v, k=200: list(rng.choice(v, k)) if v else []
        sizes += take([x["size"] for x in X]); ci += take([min(x["ci"], 24) for x in X if x["ci"]]); ch.append(np.mean([x["changes"] for x in X if x["human"]]))
        picks.append(float(np.median([x["pickup"] for x in X if x["pickup"] is not None])))
    return [float(s) for s in sizes], [float(c) for c in ci], float(np.median(ch)), float(np.median(picks)), picks
def job(a):
    seed, kw = a; kw = dict(kw); o = simulate(seed, review=partial(review_h, base=kw.pop("fixed_min", 10)), **kw)
    return statistics.median(o["lead"]), float(np.percentile(o["lead"], 90)), statistics.median(o["pickup"]) if o["pickup"] else 0.0, o["queue_end"], o["merged"] / 12, o["util"], o["opened"] / 12
def run(ex, kw, seeds=SEEDS):
    a = np.array(list(ex.map(job, [(s, kw) for s in range(seeds)], chunksize=10))); rng = np.random.default_rng(7); o = {}
    for i, k in enumerate(("lead_median", "lead_p90", "pickup_median", "queue_end", "merged_week", "util", "opened_week")):
        v = a[:, i]; b = v[rng.integers(0, seeds, (2000, seeds))].mean(1); o[k] = [round(float(x), 3) for x in (v.mean(), *np.percentile(b, [2.5, 97.5]))]
    return o
if __name__ == "__main__":
    repos = [r for r in REPOS if all((D / f"{r}.{s}.json").exists() for s in ("detail", "hist"))]; sizes, ci, p_ch, pick, picks = inputs(repos); target = pick * WORK
    with ProcessPoolExecutor(6) as ex:
        base = dict(devs=8, slots=1, sizes=sizes, ci=ci, p_changes=p_ch, days=60)
        def cyc(c, **k): return {**base, "code_h": .35 * c, "other_h": .65 * c, **k}      # c = working hours per change per developer
        lo, hi = 2.0, 40.0
        for _ in range(12):                                          # bisection: a slower pace means a shorter wait
            c = (lo + hi) / 2; w = run(ex, cyc(c), 100)["pickup_median"][0]; lo, hi = (c, hi) if w > target else (lo, c)
        F = dict(speedup=5.0); out = dict(inputs=dict(repos=repos, target_wait_h=target, p_changes=p_ch, hours_per_change=c, review_mean_h=float(np.mean([review_h(s) for s in sizes])), size_median=float(np.median(sizes)), seeds=SEEDS), runs={})
        S = {"baseline": cyc(c), "coding 5x faster": cyc(c, **F), "5x + second review slot": cyc(c, **F, slots=2), "5x + PRs split in two": cyc(c, **F, split=2),
             "5x + split, only 2 fixed minutes per review": cyc(c, **F, split=2, fixed_min=2), "5x, unsplit, 2 fixed minutes": cyc(c, **F, fixed_min=2),
             "5x + 30% need no human": cyc(c, **F, no_human=.3), "5x + split + 30% no human": cyc(c, **F, split=2, no_human=.3)}
        for k, kw in S.items(): out["runs"][k] = run(ex, kw); print(f"{k:30}", {q: v[0] for q, v in out["runs"][k].items()})
        out["sensitivity"] = {}
        for f in (1.6, 1.25, 1.0, 0.88, 0.79):                              # same question for teams whose reviewers start less busy
            a, b = run(ex, cyc(c * f)), run(ex, cyc(c * f, **F)); out["sensitivity"][f"{a['util'][0]:.2f}"] = dict(before=a, after=b); print("load", a["util"][0], "->", b["util"][0], "lead", a["lead_median"][0], "->", b["lead_median"][0], "queue", a["queue_end"][0], "->", b["queue_end"][0])
    print(out["inputs"]); (R / "s02" / "sim.json").write_text(json.dumps(out, indent=1))
