"""Summarize Part 3 runs: adherence per convention and arm, functional pass rate, startup tokens, cost."""
import os
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

C03 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c03"))
src = Path(sys.argv[1]) if len(sys.argv) > 1 else C03 / "results/runs.jsonl"
model = sys.argv[2] if len(sys.argv) > 2 else "claude-haiku-5-5"
out = Path(sys.argv[3]) if len(sys.argv) > 3 else C03 / "results/summary_haiku.json"
ARMS = ["none", "init", "curated", "bloated", "agents"]
CONV = ["money", "logging", "errors", "docstrings", "changelog", "tests"]

rows = [json.loads(l) for l in src.read_text().splitlines()]
rows = [r for r in rows if r["model"] == model]


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0, c - h), min(1, c + h))


def boot_mean(xs, b=4000, seed=0):
    rnd = random.Random(seed)
    m = sum(xs) / len(xs)
    bs = sorted(sum(rnd.choice(xs) for _ in xs) / len(xs) for _ in range(b))
    return (m, bs[int(0.025 * b)], bs[int(0.975 * b)])


def paired_boot(a, b, n=4000, seed=1):
    """a, b: dicts key -> value over the same keys; CI of mean(a - b)."""
    keys = sorted(set(a) & set(b))
    diffs = [a[k] - b[k] for k in keys]
    return boot_mean(diffs, n, seed) + (len(keys),)


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


S = {"model": model, "arms": {}, "per_task": {}, "pairs": {}}
by = defaultdict(list)
for r in rows:
    by[r["arm"]].append(r)
for arm in ARMS:
    rs = by.get(arm, [])
    if not rs:
        continue
    n = len(rs)
    func = sum(r["grade"]["functional"] for r in rs)
    adh = [r["grade"]["conv"]["adherence"] for r in rs]
    allok = sum(all(r["grade"]["conv"]["checks"].values()) for r in rs)
    conv = {}
    for c in CONV:
        app = [r for r in rs if c in r["grade"]["conv"]["checks"]]
        k = sum(r["grade"]["conv"]["checks"][c] for r in app)
        conv[c] = dict(k=k, n=len(app), rate=wilson(k, len(app)))
    fr = [r["first_request"]["total"] for r in rs if r.get("first_request")]
    trap = [r["grade"]["trap_pass"] for r in rs if "trap_pass" in r["grade"]]
    S["arms"][arm] = dict(
        n=n, functional=dict(k=func, rate=wilson(func, n)), adherence=boot_mean(adh),
        all_conventions=dict(k=allok, rate=wilson(allok, n)), conv=conv,
        first_request_tokens=dict(mean=sum(fr) / len(fr), min=min(fr), max=max(fr)),
        turns=boot_mean([r["num_turns"] for r in rs]),
        cost=boot_mean([r["total_cost_usd"] for r in rs]), cost_total=sum(r["total_cost_usd"] for r in rs),
        tokens=dict(input=sum(r["input_tokens"] for r in rs) / n, cache_read=sum(r["cache_read"] for r in rs) / n,
                    cache_write=sum(r["cache_write"] for r in rs) / n, output=sum(r["output_tokens"] for r in rs) / n),
        wall=boot_mean([r["wall_s"] for r in rs]), tool_calls=boot_mean([r["n_tool_calls"] for r in rs]),
        trap=dict(k=sum(trap), n=len(trap)),
        errors=sum(bool(r["is_error"]) for r in rs),
    )
    S["per_task"][arm] = {}
    for r in rs:
        t = S["per_task"][arm].setdefault(r["task"], dict(func=0, adh=[], n=0))
        t["func"] += r["grade"]["functional"]
        t["adh"].append(round(r["grade"]["conv"]["adherence"], 3))
        t["n"] += 1


def key(r):
    return (r["task"], r["rep"])


vals = {arm: {key(r): r["grade"]["conv"]["adherence"] for r in by.get(arm, [])} for arm in ARMS}
allc = {arm: {key(r): all(r["grade"]["conv"]["checks"].values()) for r in by.get(arm, [])} for arm in ARMS}
for a, b in [("curated", "none"), ("curated", "bloated"), ("curated", "init"), ("init", "none"),
             ("bloated", "none"), ("agents", "curated"), ("agents", "none")]:
    if vals.get(a) and vals.get(b):
        m, lo, hi, n = paired_boot(vals[a], vals[b])
        ks = sorted(set(allc[a]) & set(allc[b]))
        bb = sum(allc[a][k] and not allc[b][k] for k in ks)
        cc = sum(allc[b][k] and not allc[a][k] for k in ks)
        S["pairs"][f"{a}-{b}"] = dict(adh_diff=(m, lo, hi), n=n, all_conv_a_only=bb, all_conv_b_only=cc,
                                       mcnemar_p=mcnemar_exact(bb, cc))
out.write_text(json.dumps(S, indent=1))

print(f"model {model}, runs {len(rows)}")
print(f"{'arm':8s} {'n':>3s} {'func':>12s} {'adherence':>18s} {'all-conv':>14s} {'first-req':>9s} {'turns':>6s} {'$/run':>8s}")
for arm, a in S["arms"].items():
    f = a["functional"]["rate"]; ad = a["adherence"]; al = a["all_conventions"]["rate"]
    print(f"{arm:8s} {a['n']:3d} {a['functional']['k']:3d} {f[0]:.2f}     {ad[0]:.2f} [{ad[1]:.2f},{ad[2]:.2f}]    "
          f"{a['all_conventions']['k']:3d} {al[0]:.2f}    {a['first_request_tokens']['mean']:9.0f} {a['turns'][0]:6.1f} {a['cost'][0]:8.4f}")
print()
print(f"{'arm':8s} " + " ".join(f"{c:>16s}" for c in CONV))
for arm, a in S["arms"].items():
    print(f"{arm:8s} " + " ".join(f"{a['conv'][c]['k']:3d}/{a['conv'][c]['n']:<3d}{a['conv'][c]['rate'][0]:.2f}    " for c in CONV))
print()
for k, v in S["pairs"].items():
    print(k, "adh diff %.3f [%.3f, %.3f] n=%d" % (*v["adh_diff"], v["n"]), "all-conv a-only", v["all_conv_a_only"],
          "b-only", v["all_conv_b_only"], "McNemar p=%.4f" % v["mcnemar_p"])
print()
for arm, a in S["arms"].items():
    print(arm, "trap", a["trap"], "tokens/run", {k: round(v) for k, v in a["tokens"].items()}, "wall %.1f" % a["wall"][0],
          "tools %.1f" % a["tool_calls"][0], "cost total %.3f" % a["cost_total"], "errors", a["errors"])
