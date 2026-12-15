"""Summaries for the n02 laptop demo -> results/local_summary.json"""
import os
import json, glob, random, statistics as S, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
from lab import openweights as O
out = {"speed": {}, "eval": {}}
for f in sorted(glob.glob("runs/*_speed*.jsonl")):
    r = [json.loads(l) for l in open(f)]
    t = [x["tok_per_s"] for x in r]
    out["speed"][f.split("/")[-1][:-6]] = {"runs": len(r), "median_tok_s": S.median(t), "min": min(t), "max": max(t),
        "weights_mb": r[0].get("weights_mb"), "peak_alloc_mb": max(x["peak_alloc_mb"] for x in r)}
def boot(rows, B=10000, seed=0):
    ids = sorted({x["id"] for x in rows}); by = {i: [x["correct"] for x in rows if x["id"] == i] for i in ids}
    rng = random.Random(seed); vals = []
    for _ in range(B):
        smp = [rng.choice(ids) for _ in ids]; c = [v for i in smp for v in by[i]]
        vals.append(sum(c) / len(c))
    vals.sort(); return vals[int(0.025 * B)], vals[int(0.975 * B)]
evals = {}
for f in sorted(glob.glob("runs/*_eval.jsonl")):
    r = [json.loads(l) for l in open(f)]; r = [x for x in r if "correct" in x]
    tag = f.split("/")[-1][:-11]; evals[tag] = r
    k, n = sum(x["correct"] for x in r), len(r)
    p, lo, hi = O.wilson(k, n)
    items = {}
    for x in r: items.setdefault(x["id"], []).append(x["correct"])
    kinds = {}
    for x in r: kinds.setdefault(x["kind"], []).append(x["correct"])
    out["eval"][tag] = {"correct": k, "n": n, "rate": p, "wilson95": [lo, hi], "item_boot95": list(boot(r)),
        "items_all3": sum(all(v) for v in items.values()), "items_none": sum(not any(v) for v in items.values()),
        "unparsed": sum(not x["parsed"] for x in r), "cut_off": sum(bool(x.get("cut_off")) for x in r),
        "mean_new_tokens": S.mean(x.get("new_tokens", x.get("usage", {}).get("output_tokens", 0)) for x in r),
        "mean_seconds": S.mean(x["seconds"] for x in r) if "seconds" in r[0] else None,
        "by_kind": {kk: [sum(v), len(v)] for kk, v in kinds.items()}}
json.dump(out, open("results/local_summary.json", "w"), indent=1)
print(json.dumps(out, indent=1))

def paired(a, b, B=10000, seed=1):
    """Difference in accuracy a - b, bootstrap over items (both runs answer the same 30 items)."""
    ids = sorted({x["id"] for x in evals[a]} & {x["id"] for x in evals[b]})
    m = lambda t, i: [x["correct"] for x in evals[t] if x["id"] == i]
    da = {i: m(a, i) for i in ids}; db = {i: m(b, i) for i in ids}
    diff = lambda smp: sum(sum(da[i]) for i in smp) / sum(len(da[i]) for i in smp) - \
                       sum(sum(db[i]) for i in smp) / sum(len(db[i]) for i in smp)
    rng = random.Random(seed); v = sorted(diff([rng.choice(ids) for _ in ids]) for _ in range(B))
    return {"diff": diff(ids), "ci95": [v[int(0.025 * B)], v[int(0.975 * B)]]}
out["paired"] = {}
for a, b in [("Qwen3.5-2B_bf16", "Qwen3.5-0.8B_bf16"), ("Qwen3.5-2B_bf16", "Qwen3.5-2B_nf4"),
             ("haiku-5-5_off", "Qwen3.5-2B_bf16")]:
    if a in evals and b in evals and len(evals[a]) == len(evals[b]) == 90:
        out["paired"][f"{a} - {b}"] = paired(a, b)
json.dump(out, open("results/local_summary.json", "w"), indent=1)
print(json.dumps(out["paired"], indent=1))
