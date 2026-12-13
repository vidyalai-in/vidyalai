"""Summarise the c02h runs: resolved per arm (all / hard 5 / other), turns, list-price cost, wall time,
timeouts, and whether verify-arm runs ran a test before the first source edit. Excludes tasks in EXCLUDE."""
import json, math, re, statistics as st, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import cc_run
R = cc_run.ROOT / "c02h"
EXCLUDE = {"sqlglot-doris-modify-comment": "hidden test pins exp.CommentColumnConstraint, which the issue never names"}
HARD = {"sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc", "sqlglot-tsql-extract-dow-doy",
        "sqlglot-snowflake-show-semantic", "tomlkit-arrays-edit-composite"}
ARMS = ["full", "full_verify", "full_plan"]
TEST = re.compile(r"pytest|unittest")

def wilson(k, n, z=1.96):
    if not n: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(100 * (c - h) / d, 1), round(100 * (c + h) / d, 1))

def events(path):
    for line in Path(path).read_text().splitlines():
        try: yield json.loads(line)
        except json.JSONDecodeError: pass

def test_before_edit(transcript):
    """(ran tests at all, ran a test before the first Edit/Write to a non-test source file)"""
    ran, first_edit_seen, before = False, False, False
    for e in events(transcript):
        if e.get("type") != "assistant": continue
        for b in e["message"].get("content", []):
            if not isinstance(b, dict) or b.get("type") != "tool_use": continue
            if b["name"] == "Bash" and TEST.search(b["input"].get("command", "")):
                ran = True; before = before or not first_edit_seen
            if b["name"] in ("Edit", "Write", "MultiEdit"):
                p = b["input"].get("file_path", "")
                if "/test" not in p and not p.endswith(".md"): first_edit_seen = True
    return ran, before

rows = [r for r in map(json.loads, open(R / "results.jsonl")) if r["task"] not in EXCLUDE]
out = {"excluded": EXCLUDE, "n_tasks": len({r["task"] for r in rows}), "arms": {}}
for a in ARMS:
    rr = [r for r in rows if r["arm"] == a]
    def rate(sel):
        k = sum(r["resolved"] for r in sel); return {"k": k, "n": len(sel), "pct": round(100 * k / len(sel), 1) if sel else None, "ci95": wilson(k, len(sel))}
    cost = [sum(cc_run.cost_of(x) for x in r["runs"]) for r in rr]
    turns = [sum(x["num_turns"] or 0 for x in r["runs"]) for r in rr]
    wall = [sum(x["wall_s"] or 0 for x in r["runs"]) for r in rr]
    tb = [test_before_edit(x["transcript"]) for r in rr for x in r["runs"][-1:]]
    out["arms"][a] = {"all": rate(rr), "hard5": rate([r for r in rr if r["task"] in HARD]),
                      "other": rate([r for r in rr if r["task"] not in HARD]),
                      "mean_cost_usd": round(st.mean(cost), 4), "total_cost_usd": round(sum(cost), 3),
                      "mean_turns": round(st.mean(turns), 1), "median_wall_s": round(st.median(wall), 1),
                      "timeouts": sum(any(x.get("timed_out") for x in r["runs"]) for r in rr),
                      "timeouts_resolved": sum(any(x.get("timed_out") for x in r["runs"]) and r["resolved"] for r in rr),
                      "ran_tests": sum(t[0] for t in tb), "test_before_first_src_edit": sum(t[1] for t in tb)}
    if a == "full_plan":
        out["arms"][a]["plan_run_mean_cost_usd"] = round(st.mean(cc_run.cost_of(r["runs"][0]) for r in rr), 4)
        out["arms"][a]["plan_diff_clean"] = sum(1 for r in rr if all(l.startswith("?? .plans") or not l.strip() for l in r["plan_diff"].splitlines()))
per = {}
for r in rows: per.setdefault(r["task"], {}).setdefault(r["arm"], []).append(r["resolved"])
out["per_task"] = {t: {a: f"{sum(v.get(a, []))}/{len(v.get(a, []))}" for a in ARMS} for t, v in sorted(per.items())}
out["usage"] = {"sessions": len(rows)}
(R / "summary.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
