"""Summarize n04 runs: rates with Wilson CIs, a snippet-level bootstrap, misses, cost. Writes results.json."""
import os
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import bughunt as B  # noqa: E402

RUNS = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n04/runs"))
LEDGER = Path(os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab/ledger.jsonl"))
ARMS = ["haiku_off", "sonnet_off", "haiku_think", "haiku_hay", "sonnet_hay", "haiku_patched", "sonnet_patched"]


def boot(rows, key, n=4000, seed=0):
    """95% interval for a rate, resampling snippets (keeps each snippet's repeats together)."""
    by = defaultdict(list)
    for r in rows:
        by[r["snippet"]].append(bool(r["score"][key]))
    ids = sorted(by)
    rng = random.Random(seed)
    stats = []
    for _ in range(n):
        pick = [rng.choice(ids) for _ in ids]
        vals = [v for i in pick for v in by[i]]
        stats.append(sum(vals) / len(vals))
    stats.sort()
    return stats[int(0.025 * n)], stats[int(0.975 * n)]


def rate(rows, key):
    k = sum(bool(r["score"][key]) for r in rows)
    p, lo, hi = B.wilson(k, len(rows))
    return dict(k=k, n=len(rows), rate=round(p, 4), wilson=[round(lo, 4), round(hi, 4)])


def main():
    cost = defaultdict(float)
    for line in LEDGER.read_text().splitlines():
        e = json.loads(line)
        if e["part"] == "n04":
            cost[e["note"].replace("n04 batch ", "") if e["note"].startswith("n04 batch") else "pilot"] += e["cost"]
    res = {}
    for arm in ARMS:
        p = RUNS / f"{arm}.jsonl"
        if not p.exists():
            continue
        rows = [json.loads(l) for l in p.read_text().splitlines()]
        failed = [r for r in rows if "failed" in r]
        rows = [r for r in rows if "failed" not in r]
        bug = [r for r in rows if r["cls"] != "none"]
        clean = [r for r in rows if r["cls"] == "none"]
        a = dict(requests=len(rows) + len(failed), failed=len(failed),
                 stop_reasons=dict(sorted({s: sum(r["stop_reason"] == s for r in rows)
                                           for s in {r["stop_reason"] for r in rows}}.items())),
                 unparsed=sum(not r["score"]["parsed"] for r in rows),
                 cost_usd=round(cost.get(arm, 0.0), 4))
        if bug:
            a["flagged_buggy"] = rate(bug, "flagged")
            a["class_ok"] = rate(bug, "cls_ok")
            a["line_ok"] = rate(bug, "line_ok")
            a["both_ok"] = rate(bug, "both_ok")
            a["both_ok"]["snippet_bootstrap"] = [round(x, 4) for x in boot(bug, "both_ok")]
        if clean:
            a["false_positive"] = rate(clean, "flagged")
            a["false_positive"]["snippet_bootstrap"] = [round(x, 4) for x in boot(clean, "flagged")]
        if bug and bug[0]["span"]:
            a["line_in_target_file"] = rate(bug, "in_target")
        # per class and per difficulty
        for group in ("cls", "difficulty") if bug else ():
            g = defaultdict(list)
            for r in bug:
                g[r[group]].append(r)
            a[f"by_{group}"] = {k: rate(v, "both_ok") for k, v in sorted(g.items())}
        # snippets not found in all repeats, with what was said
        per = defaultdict(list)
        for r in rows:
            per[r["snippet"]].append(r)
        a["misses"] = {}
        for sid, rs in sorted(per.items()):
            ok = [r["score"]["flagged"] if r["cls"] == "none" else r["score"]["both_ok"] for r in rs]
            bad = (sum(bool(x) for x in ok) > 0) if rs[0]["cls"] == "none" else (sum(bool(x) for x in ok) < len(ok))
            if bad:
                a["misses"][sid] = [dict(r=r["id"][-2:], vulnerable=(r["answer"] or {}).get("vulnerable"),
                                         cls=(r["answer"] or {}).get("bug_class"), line=(r["answer"] or {}).get("line"),
                                         truth=[r["cls"], r["bug_lines"]],
                                         analysis=((r["answer"] or {}).get("analysis") or "")[:240]) for r in rs]
        consistent = sum(len({bool(r["score"]["flagged"] if r["cls"] == "none" else r["score"]["both_ok"])
                              for r in rs}) == 1 for rs in per.values())
        a["snippets_same_outcome_all_repeats"] = [consistent, len(per)]
        u = defaultdict(int)
        for r in rows:
            for k in ("input_tokens", "output_tokens"):
                u[k] += r["usage"].get(k) or 0
        a["mean_tokens"] = {k: round(v / len(rows), 1) for k, v in u.items()}
        res[arm] = a
    # paired Haiku vs Sonnet difference on isolated snippets (snippet bootstrap)
    if all((RUNS / f"{x}.jsonl").exists() for x in ("haiku_off", "sonnet_off")):
        m = {}
        for arm in ("haiku_off", "sonnet_off"):
            d = defaultdict(list)
            for l in (RUNS / f"{arm}.jsonl").read_text().splitlines():
                r = json.loads(l)
                if "failed" not in r and r["cls"] != "none":
                    d[r["snippet"]].append(bool(r["score"]["both_ok"]))
            m[arm] = {k: sum(v) / len(v) for k, v in d.items()}
        ids = sorted(m["haiku_off"])
        diff = [m["sonnet_off"][i] - m["haiku_off"][i] for i in ids]
        rng = random.Random(1)
        bs = sorted(sum(rng.choice(diff) for _ in ids) / len(ids) for _ in range(4000))
        res["sonnet_minus_haiku_both_ok"] = dict(mean=round(sum(diff) / len(diff), 4),
                                                 boot95=[round(bs[100], 4), round(bs[3899], 4)])
    res["cost_total_usd"] = round(sum(cost.values()), 4)
    res["cost_by_note"] = {k: round(v, 4) for k, v in cost.items()}
    Path(os.path.expanduser("~/.cache/vidyalai-scratch/n04/results.json")).write_text(json.dumps(res, indent=1))
    for arm in ARMS:
        if arm in res:
            a = res[arm]
            fp = a.get("false_positive", {})
            z = {"rate": float("nan"), "wilson": None}
            print(f"{arm:14s} flag {a.get('flagged_buggy', z)['rate']:.3f} cls {a.get('class_ok', z)['rate']:.3f} "
                  f"line {a.get('line_ok', z)['rate']:.3f} both {a.get('both_ok', z)['rate']:.3f} {a.get('both_ok', z)['wilson']} "
                  f"FP {fp.get('rate', float('nan')):.3f} {fp.get('wilson')} stops {a['stop_reasons']} "
                  f"unparsed {a['unparsed']} ${a['cost_usd']}")


if __name__ == "__main__":
    main()
