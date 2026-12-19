"""Part 11, demo 3: counts, intervals and costs. Writes s11/triage/summary.json"""
import json, collections, sys
from pathlib import Path
from s11_cases import CASES
T = Path.home() / ".cache/vidyalai-scratch/sdlc/s11/triage"
def wilson(x, n, z=1.96):
    p = x / n; d = 1 + z * z / n; m = (p + z * z / 2 / n) / d; h = z * ((p * (1 - p) / n + z * z / 4 / n / n) ** .5) / d
    return [round(max(0, m - h), 3), round(min(1, m + h), 3)]
rows = [json.loads(l) for l in (T / "main.jsonl").read_text().splitlines()]
groups = collections.defaultdict(list)
for r in rows: groups[r["arm"], r["model"]].append(r)
out = {}
for (arm, model), rs in groups.items():
    ok = [r for r in rs if not r["is_error"]]; v = lambda r: (r["out"] or {}).get("verdict")
    right = sum(v(r) == r["truth"] for r in ok); unclear = sum(v(r) == "unclear" for r in ok)
    g = {c: [v(r) for r in sorted(ok, key=lambda r: r["rep"]) if r["task"] == c] for c in CASES}
    real = [r for r in ok if r["truth"] == "change"]
    out[f"{arm}/{model}"] = dict(runs=len(rs), errors=len(rs) - len(ok), right=right, ci=wilson(right, len(ok)), unclear=unclear, wrong=len(ok) - right - unclear,
        real_called_not_change=sum(v(r) in ("flaky", "environment") for r in real), real=len(real), innocents_blamed=sum(v(r) == "change" for r in ok if r["truth"] != "change"),
        cost=round(sum(r["run_cost_usd"] for r in rs) / len(rs), 5), wall=round(sum(r["wall_s"] for r in rs) / len(rs), 1), turns=round(sum(r["num_turns"] for r in rs) / len(rs), 1),
        tokens={k: round(sum(r[k] for r in rs) / len(rs)) for k in ("input_tokens", "cache_read", "cache_write", "output_tokens")}, sandbox=all(r["sandbox_enabled"] for r in rs), unchanged=all(r["unchanged"] for r in rs), denied=sum(r["permission_denials"] for r in rs), grid=g)
s = json.loads((T / "reruns.json").read_text()); rule = {}
for c, x in s.items():
    more = x["attempts"][x["failed_at"]:x["failed_at"] + 3]; verdict = "flaky" if "success" in more else "change"
    rule[c] = dict(passed=more.count("success"), verdict=verdict, right=verdict == CASES[c][3])
out["rerun rule"] = dict(right=sum(v["right"] for v in rule.values()), cases=rule)
(T / "summary.json").write_text(json.dumps(out, indent=1))
for k, v in out.items(): print(k, {a: b for a, b in v.items() if a not in ("grid", "cases")}); [print("   ", c, CASES[c][3], x) for c, x in (v.get("grid") or v.get("cases")).items()]
