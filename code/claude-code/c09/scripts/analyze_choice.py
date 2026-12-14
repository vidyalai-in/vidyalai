"""Rescore every tool-choice run from its transcript (current tasks.py and score()) and summarize per arm."""
import os
import json, math, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c09"))
import c09_mcp as L
from tasks import TOOL_TASKS, NO_TOOL_TASKS
T = {t[0]: t for t in TOOL_TASKS + NO_TOOL_TASKS}

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d * 100, (c + h) / d * 100)

def tci(xs):
    n = len(xs); m = sum(xs) / n
    if n < 2: return m, 0
    sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
    from statistics import NormalDist
    tcrit = {2: 12.71, 3: 4.30, 4: 3.18, 5: 2.78}.get(n, 1.96 if n > 60 else 2.0)
    return m, tcrit * sd / math.sqrt(n)

rows = []
for l in open(L.OUT / "choice_results.jsonl"):
    old = json.loads(l)
    rec = dict(transcript=old["transcript"], arm=old["arm"], rep=old["rep"], model=old["model"], subtype=old["subtype"],
               num_turns=old["turns"], wall_s=old["wall_s"], run_cost_usd=old["cost"], input_tokens=old["input"],
               cache_read=old["cache_read"], cache_write=old["cache_write"], output_tokens=old["output"],
               permission_denials=old["permission_denials"], result_text=old.get("result_text", ""))
    r = L.score(rec, T[old["task"]])
    rows.append(r)
json.dump(rows, open(L.OUT / "choice_scored.json", "w"))

def summ(arm, kind):
    rs = [r for r in rows if r["arm"] == arm and r["kind"] == kind]
    if not rs: return None
    n = len(rs)
    out = dict(arm=arm, kind=kind, n=n)
    for k in ("correct_first", "target_ok") if kind == "tool" else ("correct_first", "answer_ok"):
        c = sum(bool(r[k]) for r in rs); lo, hi = wilson(c, n); out[k] = (c, round(100 * c / n, 1), round(lo, 1), round(hi, 1))
    out["wrong_server_runs"] = sum(r["wrong_server_calls"] > 0 for r in rs)
    out["wrong_server_calls"] = sum(r["wrong_server_calls"] for r in rs)
    out["same_server_extra"] = sum(r["same_server_extra"] for r in rs)
    out["finished"] = sum(r["subtype"] == "success" for r in rs)
    for k in ("turns", "n_search", "cost", "wall_s", "output"):
        m, h = tci([r[k] or 0 for r in rs]); out[k] = (round(m, 5 if k == "cost" else 2), round(h, 5 if k == "cost" else 2))
    tok = [(r["input"] or 0) + (r["cache_read"] or 0) + (r["cache_write"] or 0) for r in rs]
    m, h = tci(tok); out["prompt_tokens_total"] = (round(m), round(h))
    for k in ("input", "cache_read", "cache_write"):
        out[k] = round(sum(r[k] or 0 for r in rs) / n)
    return out

arms = sorted({r["arm"] for r in rows})
summary = []
for a in arms:
    for kind in ("tool", "none"):
        s = summ(a, kind)
        if s: summary.append(s); print(json.dumps(s))
json.dump(summary, open(L.OUT / "choice_summary.json", "w"), indent=1)
print("\nMisses:")
for r in rows:
    if not r["correct_first"] or not (r.get("target_ok") if r["kind"] == "tool" else r.get("answer_ok")):
        print(r["task"], r["arm"], r["rep"], "first=", r["first_mcp"], "calls=", r["mcp_calls"], "search=", r["searches"], r["subtype"])
