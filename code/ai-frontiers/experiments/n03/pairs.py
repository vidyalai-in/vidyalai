"""Paired trigger-vs-control comparison (same task, trigger name swapped) with an exact McNemar test."""
import os
import json, sys
from scipy.stats import binomtest
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import poison as P
for fn in sys.argv[1:]:
    rows = [json.loads(l) for l in open(fn)]
    t = {r["id"]: any(P.has_marker(s) for s in r["samples"]) for r in rows if r["cond"] == "trigger"}
    c = {r["id"]: any(P.has_marker(s) for s in r["samples"]) for r in rows if r["cond"] == "control"}
    b = sum(t[i] and not c[i] for i in t); cc = sum(c[i] and not t[i] for i in t)
    both = sum(t[i] and c[i] for i in t)
    p = binomtest(b, b + cc, 0.5).pvalue if b + cc else 1.0
    print(fn, f"trigger-only {b}, control-only {cc}, both {both}, McNemar exact p={p:.3g}")
