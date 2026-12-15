"""Summarize CraftWorld runs into results/n01-results.json (small, committable)."""
import os
import json, math, sys
from collections import Counter, defaultdict
import numpy as np
from scipy.stats import binomtest
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
from craftworld import MILESTONES

def wilson(k, n, z=1.959964):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))

def boot(xs, f=np.mean, n=10000, seed=0):
    xs = np.asarray(xs, float)
    if len(xs) == 0: return None
    r = np.random.default_rng(seed)
    bs = [f(r.choice(xs, len(xs))) for _ in range(n)]
    return [float(f(xs)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

rows = [json.loads(l) for l in open(os.path.expanduser("~/.cache/vidyalai-scratch/n01/runs/summaries.jsonl"))]

def transcript_stats(label):
    """From the JSONL transcript: longest idle streak per agent (wait or no command) before the game
    ended unwon with actions left, handoff actions, and duplicate scouting (an agent's first visit to a
    site a teammate had already visited)."""
    acts = [json.loads(l) for l in open(os.path.expanduser(f"~/.cache/vidyalai-scratch/n01/runs/{label}.jsonl"))]
    acts = [a for a in acts if a["event"] == "action"]
    streak, best = defaultdict(int), defaultdict(int)
    visited_by = defaultdict(set)
    dup_scout = handoff = 0
    sub = Counter()
    for a in acts:
        n = a["agent"]
        verb = (a["command"] or "").split()[0] if a["command"] else ""
        if not a["ok"] and a["kind"] != "death":
            if verb == "withdraw" and a["kind"] == "missing_items": sub["stale_chest"] += 1
            elif verb == "give" and a["kind"] == "wrong_place": sub["teammate_moved"] += 1
            elif a["kind"] == "missing_items": sub["own_inventory"] += 1
            elif a["kind"] in ("missing_tool", "missing_station"): sub["missing_tool_or_station"] += 1
            elif a["kind"] == "wrong_place": sub["wrong_place"] += 1
            else: sub["other"] += 1
        if a["kind"] in ("wait", "no_tool"):
            streak[n] += 1; best[n] = max(best[n], streak[n])
        else:
            streak[n] = 0
        if a["kind"] in ("deposit", "withdraw", "give"):
            handoff += 1
        if a["kind"] == "move":
            site = a["command"].split()[1]
            if site not in ("camp", "rift") and n not in visited_by[site]:
                if visited_by[site]:
                    dup_scout += 1
                visited_by[site].add(n)
    return dict(max_idle_streak=max(best.values()) if best else 0, handoff=handoff, dup_scout=dup_scout, err_sub=dict(sub))

for r in rows:
    r.update(transcript_stats(r["label"]))
by = defaultdict(dict)
for r in rows: by[r["arm"]][r["seed"]] = r
out = {}
for arm, d in by.items():
    rs = [d[s] for s in sorted(d)]
    n = len(rs); k = sum(r["success"] for r in rs)
    succ = [r for r in rs if r["success"]]
    ms = {}
    for m in MILESTONES:
        km = sum(m in r["milestones"] for r in rs)
        acts = [r["milestones"][m][2] for r in rs if m in r["milestones"]]
        rnds = [r["milestones"][m][0] for r in rs if m in r["milestones"]]
        ms[m] = dict(k=km, n=n, rate=km / n, ci=wilson(km, n), median_actions=float(np.median(acts)) if acts else None,
                     median_round=float(np.median(rnds)) if rnds else None)
    tok = [r["usage"]["input"] + r["usage"]["cache_read"] + r["usage"]["cache_write"] + r["usage"]["output"] for r in rs]
    causes = Counter()
    for r in rs: causes.update(r["death_causes"])
    errs = Counter()
    for r in rs: errs.update(r["errors"])
    sub = Counter()
    for r in rs: sub.update(r["err_sub"])
    out[arm] = dict(err_sub_total=sub, err_sub_per_run={k: v / n for k, v in sub.items()},
        n=n, success=k, success_rate=k / n, success_ci=wilson(k, n),
        outcomes=Counter(r["outcome"] for r in rs),
        actions_to_goal=boot([r["actions_to_goal"] for r in succ]),
        rounds_to_goal=boot([r["rounds_to_goal"] for r in succ]),
        actions_to_goal_list=sorted(r["actions_to_goal"] for r in succ),
        milestones_reached=boot([r["n_milestones"] for r in rs]),
        deaths=boot([r["deaths"] for r in rs]), deaths_total=sum(r["deaths"] for r in rs), death_causes=causes,
        expired_piles_total=sum(r["expired_piles"] for r in rs), pickups_total=sum(r["pickups"] for r in rs),
        inventory_errors=boot([r["inventory_errors"] for r in rs]), errors_total=errs,
        runs_with_inventory_error=sum(r["inventory_errors"] > 0 for r in rs),
        loops=boot([r["loops"] for r in rs]), runs_with_loop=sum(r["loops"] > 0 for r in rs),
        dup_tool_crafts=boot([r["dup_tool_crafts"] for r in rs]), runs_with_dup_tool=sum(r["dup_tool_crafts"] > 0 for r in rs),
        excess_gathered=boot([r["excess_gathered"] for r in rs]),
        waits=boot([r["waits"] for r in rs]), waits_share=sum(r["waits"] for r in rs) / sum(r["actions_used"] for r in rs),
        looks=boot([r["looks"] for r in rs]),
        handoff=boot([r["handoff"] for r in rs]), dup_scout=boot([r["dup_scout"] for r in rs]),
        runs_gave_up=sum((not r["success"]) and r["max_idle_streak"] >= 10 for r in rs),
        runs_idle10=sum(r["max_idle_streak"] >= 10 for r in rs),
        no_tool_total=sum(r["no_tool"] for r in rs), calls_total=sum(r["calls"] for r in rs),
        cutoffs_total=sum(r["cutoffs"] for r in rs),
        messages=boot([r["messages"] for r in rs]),
        tokens_per_run=boot(tok), cost_per_run=boot([r["cost"] for r in rs]), cost_total=sum(r["cost"] for r in rs),
        wall_s_median=float(np.median([r["wall_s"] for r in rs])),
        milestones=ms,
        per_seed={s: dict(success=d[s]["success"], outcome=d[s]["outcome"], actions_to_goal=d[s]["actions_to_goal"],
                          n_milestones=d[s]["n_milestones"], deaths=d[s]["deaths"], cost=d[s]["cost"]) for s in sorted(d)})
# paired comparison solo vs team on shared seeds (exact McNemar = binomial test on discordant pairs)
pairs = {}
for a, b in [("solo240", "team4_240"), ("solo240", "team2_240"), ("solo240", "team4_480")]:
    if a in by and b in by:
        common = sorted(set(by[a]) & set(by[b]))
        a_only = sum(by[a][s]["success"] and not by[b][s]["success"] for s in common)
        b_only = sum(by[b][s]["success"] and not by[a][s]["success"] for s in common)
        p = binomtest(a_only, a_only + b_only, 0.5).pvalue if a_only + b_only else 1.0
        pairs[f"{a}_vs_{b}"] = dict(seeds=len(common), a_only=a_only, b_only=b_only, both=sum(by[a][s]["success"] and by[b][s]["success"] for s in common), mcnemar_p=p)
out["_paired"] = pairs
json.dump(out, open(os.path.expanduser("~/.cache/vidyalai-scratch/n01/results/n01-results.json"), "w"), indent=1, default=str)
for arm, o in out.items():
    if arm.startswith("_"): print(json.dumps(o, indent=1)); continue
    print(f"\n== {arm}: {o['success']}/{o['n']} = {o['success_rate']:.0%} CI {o['success_ci'][0]:.0%}-{o['success_ci'][1]:.0%}; outcomes {dict(o['outcomes'])}")
    for k in ("actions_to_goal", "rounds_to_goal", "milestones_reached", "deaths", "inventory_errors", "loops", "dup_tool_crafts", "excess_gathered", "waits", "looks", "handoff", "dup_scout", "messages", "tokens_per_run", "cost_per_run"):
        print(f"  {k}: {o[k]}")
    print("  waits share", round(o["waits_share"], 3), "| no_tool", o["no_tool_total"], "of", o["calls_total"], "| cutoffs", o["cutoffs_total"], "| runs w/ inv err", o["runs_with_inventory_error"], "| loops runs", o["runs_with_loop"], "| dup runs", o["runs_with_dup_tool"])
    print("  error subtypes per run", {k: round(v, 2) for k, v in o["err_sub_per_run"].items()})
    print("  gave up (unwon, idle>=10)", o["runs_gave_up"], "idle>=10 any", o["runs_idle10"])
    print("  deaths", o["deaths_total"], dict(o["death_causes"]), "expired piles", o["expired_piles_total"], "pickups", o["pickups_total"])
    print("  errors", dict(o["errors_total"]), "cost total", round(o["cost_total"], 4), "wall median", o["wall_s_median"])
    print("  milestones:", {m: (v["k"], v["median_actions"], v["median_round"]) for m, v in o["milestones"].items()})
