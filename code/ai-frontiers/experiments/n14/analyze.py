"""Summarize n14 runs: accuracy per arm and tier with Wilson CIs, paired differences, pass@k,
best-of-runs, cut-offs, tokens. Writes results/spotcheck.json."""
import os
import json, sys, collections
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
from lab import launchcharts as L
RUNS = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n14/runs"))
ARMS = ["haiku_low_off_json", "haiku_low_think_json", "haiku_medium_think_json", "haiku_high_think_json",
        "haiku_max_think_json", "haiku_low_off_work", "sonnet_low_off_json", "sonnet_low_think_json",
        "sonnet_high_think_json", "sonnet_low_off_work"]
res, per = {}, {}
for arm in ARMS:
    p = RUNS / f"{arm}.jsonl"
    if not p.exists():
        continue
    rows = [json.loads(x) for x in p.open()]
    ok = [r for r in rows if "failed" not in r]
    if arm == "sonnet_high_think_json":  # second repeat stopped at 27 items by the budget guard; use repeat 0
        extra = [r for r in ok if r["rep"] == 1]
        print(f"  ({arm} repeat 1, excluded: {sum(r['correct'] for r in extra)}/{len(extra)})")
        ok = [r for r in ok if r["rep"] == 0]
    n, k = len(ok), sum(r["correct"] for r in ok)
    cut = sum(r["stop_reason"] == "max_tokens" for r in ok)
    unparsed = sum(r["answer"] is None for r in ok)
    out_tok = [r["usage"]["output_tokens"] for r in ok]
    tiers = {}
    for t in L.TIERS:
        tr = [r for r in ok if r["tier"] == t]
        tiers[t] = dict(k=sum(r["correct"] for r in tr), n=len(tr), wilson=L.wilson(sum(r["correct"] for r in tr), len(tr)))
    reps = sorted({r["rep"] for r in ok})
    by_rep = {rp: sum(r["correct"] for r in ok if r["rep"] == rp) / max(1, sum(1 for r in ok if r["rep"] == rp)) for rp in reps}
    items = collections.defaultdict(list)
    for r in ok:
        items[r["id"]].append(r["correct"])
    per[arm] = {i: sum(v) / len(v) for i, v in items.items()}
    passk = {}
    if len(reps) >= 3:
        for kk in (1, 3):
            passk[kk] = sum(L.pass_at_k(len(v), sum(v), kk) for v in items.values()) / len(items)
    res[arm] = dict(n=n, k=k, failed=len(rows) - n, acc=L.wilson(k, n), cutoffs=cut, unparsed=unparsed,
                    mean_out_tokens=sum(out_tok) / max(1, n), max_out_tokens=max(out_tok, default=0),
                    tiers=tiers, by_rep=by_rep, best_rep=max(by_rep.values()) if by_rep else None,
                    pass_at_k=passk)
    print(f"{arm:24s} {k}/{n} = {100*k/max(1,n):.1f}% CI {100*res[arm]['acc'][1]:.1f}-{100*res[arm]['acc'][2]:.1f} "
          f"cut {cut} unparsed {unparsed} out {res[arm]['mean_out_tokens']:.0f} (max {res[arm]['max_out_tokens']}) "
          f"reps {[round(100*v,1) for v in by_rep.values()]} passk {({k_: round(100*v,1) for k_, v in passk.items()})}")
    print("     tiers:", {t: f"{d['k']}/{d['n']}" for t, d in tiers.items()})
pairs = [("haiku_low_off_json", "haiku_high_think_json"), ("haiku_low_off_json", "haiku_low_think_json"),
         ("haiku_low_think_json", "haiku_medium_think_json"), ("haiku_medium_think_json", "haiku_high_think_json"),
         ("sonnet_low_off_json", "sonnet_low_think_json"), ("sonnet_low_think_json", "sonnet_high_think_json"), ("haiku_high_think_json", "haiku_max_think_json"),
         ("sonnet_low_off_json", "sonnet_high_think_json"), ("haiku_low_off_json", "sonnet_low_off_json"),
         ("haiku_high_think_json", "sonnet_high_think_json"), ("haiku_low_off_json", "haiku_low_off_work"),
         ("sonnet_low_off_json", "sonnet_low_off_work"), ("haiku_low_off_work", "sonnet_low_off_json")]
diffs = {}
for a, b in pairs:
    if a in per and b in per:
        ids = sorted(set(per[a]) & set(per[b]))
        d = L.paired_bootstrap([per[a][i] for i in ids], [per[b][i] for i in ids])
        diffs[f"{b} - {a}"] = d
        print(f"{b} - {a}: {100*d[0]:+.1f} pts (95% CI {100*d[1]:+.1f} to {100*d[2]:+.1f}), {len(ids)} items")
json.dump(dict(arms=res, paired_diffs=diffs), open(os.path.expanduser("~/.cache/vidyalai-scratch/n14/results/spotcheck.json"), "w"), indent=1)

# Cost per arm from the project ledger (batch entries are noted "n14 batch <arm>").
cost = collections.Counter()
for line in open(os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab/ledger.jsonl")):
    e = json.loads(line)
    if e.get("part") == "n14":
        cost[e["note"].replace("n14 batch ", "") if e["note"].startswith("n14 batch") else "pilot"] += e["cost"]
for k, v in cost.items():
    print(f"cost {k}: ${v:.4f}")
print(f"cost total: ${sum(cost.values()):.4f}")
d = json.load(open(os.path.expanduser("~/.cache/vidyalai-scratch/n14/results/spotcheck.json")))
d["cost_usd"] = dict(cost, total=sum(cost.values()))
json.dump(d, open(os.path.expanduser("~/.cache/vidyalai-scratch/n14/results/spotcheck.json"), "w"), indent=1)
