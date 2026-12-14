"""Adds per-arm 'runs with at least one wrong finding' (Wilson CI) and label counts to summary.json. Run after analyze.py."""
import os
import json, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c11/scripts")); sys.argv = ["x"]
import analyze as A
rows = A.load(); L = json.load(open(A.OUT / "fp_labels.json")); J = json.load(open(A.OUT / "judgments.json"))
S = json.load(open(A.OUT / "summary.json"))
for arm, s in S["summary"].items():
    rs = [r for r in rows if r["arm"] == arm]
    k = sum(1 for r in rs if any(L.get(A.key(r, i)) == "wrong" for i in range(len(r["_findings"] or []))))
    w = A.wilson(k, len(rs)); s["wrong_run"] = [w[0], w[1], w[2]]; s["wrong_run_k"] = k
    s["wrong_total"] = sum(1 for r in rs for i in range(len(r["_findings"] or [])) if L.get(A.key(r, i)) == "wrong")
    print(arm, k, len(rs), [round(x, 1) for x in w], s["wrong_total"])
json.dump(S, open(A.OUT / "summary.json", "w"), indent=1)
