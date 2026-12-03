"""Aggregate runs/seed1-3.jsonl into results/summary.json and print the tables."""
import json, collections
ARMS = ["base", "same", "expand", "same_dream", "expand_dream", "sleep", "sleep_old", "joint"]
rows = [json.loads(l) for s in (1, 2, 3) for l in open(f"runs/seed{s}.jsonl")]
S = {"seeds": [1, 2, 3], "facts_per_day": 40, "arms": {}}
def st(v): return {"mean": sum(v) / len(v), "lo": min(v), "hi": max(v), "per_seed": v}
for a in ARMS:
    R = [r for r in rows if r["arm"] == a]
    fin = sorted([r for r in R if r["after_day"] == max(x["after_day"] for x in R)], key=lambda r: r["seed"])
    assert len(fin) == 3, (a, len(fin))
    d = {"old_qa_pct": st([100 * sum(r["qa"][:3]) / 120 for r in fin]), "new_qa_pct": st([100 * r["qa"][3] / 40 for r in fin]),
         "all_qa_pct": st([100 * sum(r["qa"]) / 160 for r in fin]), "all_newwording_pct": st([100 * sum(r["new_wording"]) / 160 for r in fin]),
         "ppl": st([r["ppl"] for r in fin]), "secs": st([r["secs"] for r in fin]),
         "day1_by_day": [st([100 * r["qa"][0] / 40 for r in R if r["after_day"] == k]) for k in (1, 2, 3, 4)] if a not in ("base", "joint") else None,
         "learned_same_day": st([100 * r["qa"][r["after_day"] - 1] / 40 for r in R]) if a not in ("base", "joint") else None,
         "dream_exact": {k: st([r["dreams_exact_facts"] for r in R if r["after_day"] == k and "dreams_exact_facts" in r]) for k in (1, 2, 3, 4) if any(r["after_day"] == k and "dreams_exact_facts" in r for r in R)}}
    S["arms"][a] = d
json.dump(S, open("results/summary.json", "w"), indent=1)
f = lambda x: f'{x["mean"]:.1f} ({x["lo"]:.1f}-{x["hi"]:.1f})'
for a, d in S["arms"].items():
    print(f'{a:13s} old {f(d["old_qa_pct"]):22s} new {f(d["new_qa_pct"]):22s} all {f(d["all_qa_pct"]):20s} reworded {f(d["all_newwording_pct"]):20s} ppl {f(d["ppl"]):18s} secs {f(d["secs"])}')
for a, d in S["arms"].items():
    if d["day1_by_day"]: print(a, "day-1 recall by day:", [f(x) for x in d["day1_by_day"]], "same-day", f(d["learned_same_day"]), {k: round(v["mean"], 2) for k, v in d["dream_exact"].items()})
