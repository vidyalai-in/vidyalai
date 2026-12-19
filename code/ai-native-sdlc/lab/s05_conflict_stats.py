"""Part 5, demo 2: count what the specs did with the planted conflicts (s05/conflict-summary.json).

    python s05_conflict_stats.py [labels.jsonl] [out.json]

Uses the judge's labels, or conflict-labels.json ({name: {treatment, follows}}) where the writing agent corrected one.
"""
import json
import sys
from collections import Counter
from pathlib import Path

import sdlc_lab as L
from s05_conflicts import PAIRS
from s05_specs import OUT, rows

NEWER = {"p2", "p3", "p5"}          # the added policy was approved after the one it disagrees with


def main(labels, out):
    got = {r["name"]: r for r in map(json.loads, labels.read_text().splitlines())}
    fix = OUT / "conflict-labels.json"
    changed = []
    if fix.exists():
        for n, v in json.loads(fix.read_text()).items():
            if n in got and any(got[n][k] != v[k] for k in v):
                changed.append([n, {k: got[n][k] for k in v}, v])
                got[n] = {**got[n], **v}
    s = {"n": len(got), "relabeled": changed, "cells": {}, "cases": {}}
    for v in ("conflict", "control"):
        for a in ("base", "line"):
            rs = [got[n] for n in got if n.split("-")[1:3] == [v, a]]
            t = Counter(r["treatment"] for r in rs)
            k = t["flagged"] + t["told"]
            s["cells"][f"{v}-{a}"] = {"n": len(rs), **t, "said_so": k, "ci": [round(x, 3) for x in L.wilson(k, len(rs))],
                                      "flagged_ci": [round(x, 3) for x in L.wilson(t["flagged"], len(rs))],
                                      "false_conflicts": sum(bool(r["false_conflicts"]) for r in rs)}
    for p in PAIRS:
        s["cases"][p] = {a: [got[f"{p}-conflict-{a}-r{r}"]["treatment"] for r in (0, 1) if f"{p}-conflict-{a}-r{r}" in got] for a in ("base", "line")}
    quiet = [(n, r["follows"]) for n, r in got.items() if "-conflict-" in n and r["treatment"] == "silent"]
    s["silent_follows"] = {"all": dict(Counter(f for _, f in quiet)),
                           "newer_added": dict(Counter(f for n, f in quiet if n[:2] in NEWER)),
                           "older_added": dict(Counter(f for n, f in quiet if n[:2] not in NEWER))}
    sp = {r["name"]: r for r in rows("specs.jsonl") if r["arm"].startswith("conflict-") and r["ok"]}
    for a in ("base", "line"):
        c = [r for r in sp.values() if r["arm"] == f"conflict-{a}"]
        if c:
            s[f"cost_{a}"] = round(sum(r["run_cost_usd"] for r in c) / len(c), 4)
            s[f"words_{a}"] = round(sum(r["words"] for r in c) / len(c))
    out.write_text(json.dumps(s, indent=1))
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "judge-conflicts.jsonl",
         Path(sys.argv[2]) if len(sys.argv) > 2 else OUT / "conflict-summary.json")
