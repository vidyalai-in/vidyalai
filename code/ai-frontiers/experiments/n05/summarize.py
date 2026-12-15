"""Aggregate runs/*.jsonl into results.json (committable, small) and diagrams/n05-steps.json."""
import glob, json, math, os, random, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
from lab import openweights as O, difflm as Dl
from scipy import stats

RUNS = os.path.expanduser("~/.cache/vidyalai-scratch/n05/runs")
res = {"quality": {}, "speed": {}, "paired": {}}
rows = {}
for f in sorted(glob.glob(f"{RUNS}/*.jsonl")):
    arm = os.path.basename(f)[:-6]
    if arm in ("speed", "snapshots", "maskcheck"):
        continue
    r = [json.loads(l) for l in open(f)]
    for x in r:   # rescore every saved reply with the final parser (see difflm.parse_answer)
        sc = Dl.score(x["text"], x)
        x["pred"], x["correct"], x["parsed"] = sc["pred"], sc["correct"], sc["parsed"]
    rows[arm] = {x["id"]: x for x in r}
    k, n = sum(x["correct"] for x in r), len(r)
    p, lo, hi = O.wilson(k, n)
    bp = [x["batch_passes"] for x in r[::25]] if r[0]["batch_passes"] is not None else None
    res["quality"][arm] = {
        "correct": k, "n": n, "p": p, "lo": lo, "hi": hi,
        "parsed": sum(x["parsed"] for x in r), "hit_limit": sum(x["hit_limit"] for x in r),
        "mean_answer_tokens": sum(x["n_tokens"] for x in r) / n,
        "repeat_rate": sum(x["repeat"] for x in r) / n,
        "items_with_repeat": sum(x["repeat"] > 0 for x in r),
        "passes_per_batch": bp,
        "seconds": sum(x["batch_seconds"] for x in r[::25]),
    }


def paired(a, b, B=10000, seed=0):
    """Accuracy difference a - b over the same items, percentile bootstrap over items."""
    ids = sorted(rows[a])
    d = [int(rows[a][i]["correct"]) - int(rows[b][i]["correct"]) for i in ids]
    rng = random.Random(seed)
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(B))
    return {"diff": sum(d) / len(d), "lo": bs[int(0.025 * B)], "hi": bs[int(0.975 * B)]}


for a, b in [("ar", "d128_b32"), ("d128_b32", "d16_b32"), ("d128_b32", "d32_b32"),
             ("d128_b32", "rand128_b32"), ("d128_b32", "d128_b128"), ("d128_b32", "thr0.9_b32"), ("d32_b128", "d32_b32"), ("ar", "thr0.9_b32")]:
    if a in rows and b in rows:
        res["paired"][f"{a} - {b}"] = paired(a, b)

sp = f"{RUNS}/speed.jsonl"
if os.path.exists(sp):
    S = [json.loads(l) for l in open(sp)]
    for cfg in sorted({s["config"] for s in S}):
        for bs in (1, 16):
            xs = [s for s in S if s["config"] == cfg and s["batch"] == bs]
            if not xs:
                continue
            tps = [sum(s["answer_tokens"]) / s["seconds"] for s in xs]
            m = sum(tps) / len(tps)
            sd = (sum((t - m) ** 2 for t in tps) / (len(tps) - 1)) ** 0.5 if len(tps) > 1 else 0
            ci = stats.t.ppf(0.975, len(tps) - 1) * sd / math.sqrt(len(tps)) if len(tps) > 1 else 0
            lat = [s["seconds"] for s in xs]
            res["speed"][f"{cfg}@{bs}"] = {
                "runs": len(xs), "tok_s_mean": m, "tok_s_ci": ci,
                "seconds_per_batch_mean": sum(lat) / len(lat),
                "answer_tokens_mean": sum(sum(s["answer_tokens"]) for s in xs) / sum(len(s["answer_tokens"]) for s in xs),
                "passes_mean": (sum(s["passes"] for s in xs) / len(xs)) if xs[0]["passes"] else None,
                "canvas_tok_s": sum(s["gen_len"] * len(s["answer_tokens"]) for s in xs) / sum(lat) if cfg != "ar" else None,
                "correct": sum(sum(s["correct"]) for s in xs), "items": sum(len(s["correct"]) for s in xs)}

json.dump(res, open(os.path.expanduser("~/.cache/vidyalai-scratch/n05/results.json"), "w"), indent=1)

# chart data
q = res["quality"]
chart = {"ar_acc": q.get("ar"),
         "diff_acc": [dict(q[f"d{s}_b32"], steps=s) for s in (16, 32, 64, 128) if f"d{s}_b32" in q],
         "speed": {"ar": {}, "diff": []}}
if "thr0.9_b32" in q:
    t = q["thr0.9_b32"]
    # x position: passes per answer when run alone (batch 1 speed runs); in the batch-25
    # quality runs a batch waits for its slowest item, so per-batch passes are higher
    alone = res["speed"].get("thr0.9@1", {}).get("passes_mean")
    chart["thr_acc"] = dict(t, passes=alone or sum(t["passes_per_batch"]) / len(t["passes_per_batch"]),
                            passes_per_batch25=sum(t["passes_per_batch"]) / len(t["passes_per_batch"]))
chart["speed"]["thr"] = {}
for bs in ("1", "16"):
    k = f"thr0.9@{bs}"
    if k in res["speed"]:
        chart["speed"]["thr"][bs] = {"mean": res["speed"][k]["tok_s_mean"], "ci": res["speed"][k]["tok_s_ci"],
                                     "passes": res["speed"][k]["passes_mean"]}
for bs in ("1", "16"):
    k = f"ar@{bs}"
    if k in res["speed"]:
        chart["speed"]["ar"][bs] = {"mean": res["speed"][k]["tok_s_mean"], "ci": res["speed"][k]["tok_s_ci"]}
for s in (16, 32, 64, 128):
    bb = {}
    for bs in ("1", "16"):
        k = f"d{s}@{bs}"
        if k in res["speed"]:
            bb[bs] = {"mean": res["speed"][k]["tok_s_mean"], "ci": res["speed"][k]["tok_s_ci"]}
    if bb:
        chart["speed"]["diff"].append({"steps": s, "by_batch": bb})
json.dump(chart, open(os.path.expanduser("~/AlpsCode/ai/vidyalai/diagrams/n05-steps.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
