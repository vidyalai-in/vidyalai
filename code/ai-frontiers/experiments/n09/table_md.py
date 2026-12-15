"""Print the markdown results table for the article from results/summary.json. Written by the AI writing agent."""
import os
import json, math
S = json.load(open(os.path.expanduser("~/.cache/vidyalai-scratch/n09/results/summary.json")))
T, P = S["table"], S["per_instance"]
ROWS = [("none", "No repair"), ("zero_outlier_rows", "Script, blind: zero outlier rows"),
        ("clip15_all", "Script, blind: clip every matrix at 15x median"), ("zero_matrix", "Script: flag one matrix, zero it"),
        ("neighbour_mean", "Script: flag, average its neighbours"), ("clip15_flagged", "Script: flag, clip at 15x median"),
        ("lowrank_denoise", "Script: flag, drop outsized singular values"), ("haiku", "Haiku 5.5, thinking off"),
        ("haiku_think", "Haiku 5.5, adaptive thinking"), ("sonnet", "Sonnet 5.5, thinking off")]
print("| Repair | Runs (A / B) | Damage A: test perplexity | Damage A: task accuracy | Damage B: test perplexity | Damage B: task accuracy |")
print("|---|---|---|---|---|---|")
for m, lab in ROWS:
    cells = []
    ns = []
    for k in ("rows", "lowrank"):
        a = T.get(f"{k}|{m}")
        if not a:
            cells += ["", ""]; ns.append("0"); continue
        runs = P[f"{k}|{m}"]
        ppls = [r["ppl"] for r in runs]
        f = lambda x: f"{x:,.1f}" if x < 1000 else f"{x:,.0f}"
        cells.append(f"{f(a['ppl_geomean'])} ({f(min(ppls))} to {f(max(ppls))})")
        lo, hi = a["acc_wilson"]
        cells.append(f"{a['acc_pooled']*100:.1f}% [{lo*100:.1f}, {hi*100:.1f}]")
        ns.append(str(a["runs"]))
    print(f"| {lab} | {' / '.join(ns)} | " + " | ".join(cells) + " |")
print()
print("base", S["base"])
for arm, a in S["per_arm"].items():
    print(arm, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in a.items()})
for k, r in sorted(S["runs"].items()):
    print(k, r["calls"], r["crashes"], r["edit"][:2], r["dev_final"], round(r["cost"], 4))
