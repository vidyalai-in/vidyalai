"""Build hard/calibration.json from calibration.jsonl and print the calibration summary.

Every run is listed (task, model, arm, rep, issue version, resolved, list-price cost, turns, tokens,
failure class). A run counts for a task's final rate only if it used the task's final issue text
(issue_sha equal to the sha of tasks_spec.json's issue). Failure classes come from failure_classes.json.
Usage: python3 report.py [--final]   (--final: use tasks_spec.json; default: spec_all.json)
"""
import os
import hashlib, json, math, sys
from collections import defaultdict
from pathlib import Path

H = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard"))


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def sha(s):
    return hashlib.sha1(s.encode()).hexdigest()[:10]


spec_file = H / ("tasks_spec.json" if "--final" in sys.argv else "spec_all.json")
spec = {s["id"]: s for s in json.loads(spec_file.read_text())}
classes = json.loads((H / "failure_classes.json").read_text()) if (H / "failure_classes.json").exists() else {}
runs = [json.loads(l) for l in (H / "calibration.jsonl").read_text().splitlines()]
out = []
for r in runs:
    t = r["task"]
    final_issue = t in spec and r.get("issue_sha") == sha(spec[t]["issue"])
    # runs logged before issue_sha existed: round-1 (baseline arm) issue text, recorded in issues/*.json
    if r.get("issue_sha") is None and t in spec and r["arm"] == "baseline":
        final_issue = spec[t].get("issue_round") != "lean"
    sid = (r.get("session_id") or "")[:8]
    out.append(dict(task=t, model=r["model"], arm=r["arm"], rep=r["rep"], issue_sha=r.get("issue_sha"),
                    final_issue=final_issue, in_final_set=t in spec, resolved=r["resolved"],
                    f2p_pass=r["grade"]["f2p_pass"], f2p_total=r["grade"]["f2p_total"], p2p_fail=r["grade"]["p2p_fail"],
                    cost_usd=r.get("run_cost_usd"), turns=r.get("num_turns"), wall_s=r.get("wall_s"),
                    input_tokens=r.get("input_tokens"), output_tokens=r.get("output_tokens"),
                    cache_read=r.get("cache_read"), cache_write=r.get("cache_write"),
                    sandbox_enabled=r.get("sandbox_enabled"), api_key_source=r.get("api_key_source"),
                    session=sid, transcript=r.get("transcript"),
                    failure_class=None if r["resolved"] else classes.get(sid, {}).get("class", "unclassified"),
                    failure_note=None if r["resolved"] else classes.get(sid, {}).get("note")))
if "--write" in sys.argv:
    (H / "calibration.json").write_text(json.dumps(out, indent=1))

per = defaultdict(list)
for o in out:
    if o["in_final_set"] and o["final_issue"]:
        per[(o["task"], o["model"])].append(o)
for model in ("claude-haiku-5-5", "claude-sonnet-5-5"):
    rows = {t: sorted(v, key=lambda o: o["rep"]) for (t, m), v in per.items() if m == model}
    if not rows:
        continue
    k = sum(o["resolved"] for v in rows.values() for o in v)
    n = sum(len(v) for v in rows.values())
    k2 = sum(o["resolved"] for v in rows.values() for o in v[:2])
    n2 = sum(len(v[:2]) for v in rows.values())
    macro = sum(sum(o["resolved"] for o in v) / len(v) for v in rows.values()) / len(rows)
    lo, hi = wilson(k, n)
    lo2, hi2 = wilson(k2, n2)
    print(f"{model}: tasks={len(rows)} all runs {k}/{n}={k/n:.1%} [{lo:.1%}, {hi:.1%}] | first two runs {k2}/{n2}"
          f"={k2/n2:.1%} [{lo2:.1%}, {hi2:.1%}] | mean per-task rate {macro:.1%}")
    for t in sorted(rows):
        v = rows[t]
        print(f"   {t:42s} {sum(o['resolved'] for o in v)}/{len(v)}  " + "".join("Y" if o["resolved"] else "n" for o in v)
              + "  " + ",".join(o["failure_class"] for o in v if not o["resolved"]))
missing = [t for t in spec if not any(k[0] == t for k in per)]
if missing:
    print("tasks without final-issue runs:", missing)
