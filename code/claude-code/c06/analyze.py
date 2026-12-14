"""Summarize Part 6 runs: trigger rates, checklist adherence, tokens, turns, list price.
Usage: python analyze.py results/results.jsonl [results/probes.jsonl] > results/summary.json"""
import os
import json
import math
import random
import sys
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
from c06_skills import CHECKS, parse  # noqa: E402

rows = [json.loads(l) for l in open(sys.argv[1])]
rows = [r for r in rows if "error" not in r]
for r in rows:   # re-parse saved transcripts with the current parser
    if r.get("transcript"):
        r["parse"] = parse(r["transcript"])


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (p, max(0, c - h), min(1, c + h))


def boot(xs, B=10000, seed=6):
    if not xs:
        return (None, None, None)
    rnd = random.Random(seed)
    n = len(xs)
    ms = sorted(sum(rnd.choice(xs) for _ in range(n)) / n for _ in range(B))
    return (sum(xs) / n, ms[int(0.025 * B)], ms[int(0.975 * B) - 1])


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def exact_mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


out = {"n_rows": len(rows), "models": sorted({r["model"] for r in rows}), "arms": {}}
by = defaultdict(list)
for r in rows:
    by[(r["model"], r["arm"], r["kind"])].append(r)

for (model, arm, kind), rs in sorted(by.items()):
    key = f"{model}|{arm}|{kind}"
    a = {"n": len(rs)}
    trig = [bool(r.get("parse", {}).get("triggered")) for r in rs]
    a["triggered"] = sum(trig)
    a["trigger_rate"] = wilson(sum(trig), len(rs))
    a["read_skill_file_no_trigger"] = sum(1 for r in rs if r.get("parse", {}).get("read_skill_file")
                                          and not r.get("parse", {}).get("triggered"))
    a["errors"] = sum(1 for r in rs if r.get("is_error") or r.get("timed_out"))
    a["turns"] = mean([r.get("num_turns") for r in rs])
    a["wall_s"] = mean([r.get("wall_s") for r in rs])
    a["cost"] = mean([r.get("run_cost_usd") for r in rs])
    a["cost_total"] = sum(r.get("run_cost_usd") or 0 for r in rs)
    for t in ("input_tokens", "output_tokens", "cache_read", "cache_write"):
        a[t] = mean([r.get(t) for r in rs])
    a["first_request"] = mean([r.get("parse", {}).get("first_request") for r in rs])
    loads = [r["parse"]["skill_load_tokens"] for r in rs if r.get("parse", {}).get("skill_load_tokens") is not None
             and r["parse"].get("skill_load_clean")]
    a["skill_load_n_clean"] = len(loads)
    a["skill_load_tokens"] = (mean(loads), min(loads), max(loads)) if loads else None
    if kind == "trigger":
        share = [r["grade"]["n_checks"] / len(CHECKS) for r in rs]
        a["adherence"] = boot(share)
        a["all_checks"] = sum(1 for r in rs if r["grade"]["n_checks"] == len(CHECKS))
        a["all_checks_wilson"] = wilson(a["all_checks"], len(rs))
        a["per_check"] = {c: sum(1 for r in rs if r["grade"][c]) for c in CHECKS}
        # adherence split by whether the skill was triggered (skill arms)
        if arm in ("precise", "vague", "command", "bigbody", "hidden"):
            t_rs = [r for r in rs if r.get("parse", {}).get("triggered")]
            n_rs = [r for r in rs if not r.get("parse", {}).get("triggered")]
            a["adherence_if_triggered"] = mean([r["grade"]["n_checks"] / len(CHECKS) for r in t_rs])
            a["adherence_if_not_triggered"] = mean([r["grade"]["n_checks"] / len(CHECKS) for r in n_rs])
        a["by_prompt"] = {}
        for r in rs:
            a["by_prompt"].setdefault(r["task"], []).append(
                [bool(r.get("parse", {}).get("triggered")), r["grade"]["n_checks"]])
    if kind == "nontrigger":
        a["side_effects"] = {k: sum(1 for r in rs if r["side_effects"][k])
                             for k in ("version_changed", "tagged", "changelog_rolled")}
        a["false_trigger_prompts"] = sorted({r["task"] for r in rs if r.get("parse", {}).get("triggered")})
        a["by_prompt"] = {}
        for r in rs:
            a["by_prompt"].setdefault(r["task"], []).append(bool(r.get("parse", {}).get("triggered")))
    out["arms"][key] = a

# paired comparisons on trigger prompts (Haiku): every-check runs, and mean check share difference
H = "claude-haiku-5-5"
idx = {(r["arm"], r["task"], r["rep"]): r for r in rows if r["model"] == H and r["kind"] == "trigger"}
pairs = {}
for a1, a2 in (("precise", "none"), ("vague", "none"), ("claudemd", "none"), ("precise", "claudemd"),
               ("precise", "vague")):
    ks = [(t, rep) for (arm, t, rep) in idx if arm == a1 and (a2, t, rep) in idx]
    b = sum(1 for t, rep in ks if idx[(a1, t, rep)]["grade"]["n_checks"] == len(CHECKS)
            and idx[(a2, t, rep)]["grade"]["n_checks"] != len(CHECKS))
    c = sum(1 for t, rep in ks if idx[(a1, t, rep)]["grade"]["n_checks"] != len(CHECKS)
            and idx[(a2, t, rep)]["grade"]["n_checks"] == len(CHECKS))
    diffs = [(idx[(a1, t, rep)]["grade"]["n_checks"] - idx[(a2, t, rep)]["grade"]["n_checks"]) / len(CHECKS)
             for t, rep in ks]
    pairs[f"{a1}-{a2}"] = dict(n=len(ks), only_first_all=b, only_second_all=c, mcnemar_p=exact_mcnemar(b, c),
                               mean_diff=boot(diffs))
out["paired"] = pairs

if len(sys.argv) > 2:
    probes = [json.loads(l) for l in open(sys.argv[2])]
    out["probes"] = [{k: p.get(k) for k in ("arm", "task", "note", "num_turns", "run_cost_usd", "subtype")}
                     | {"first_request": p.get("parse", {}).get("first_request"),
                        "first_usage": p.get("parse", {}).get("first_request_usage"),
                        "triggered": p.get("parse", {}).get("triggered"),
                        "skill_calls": p.get("parse", {}).get("skill_calls"),
                        "skill_load_tokens": p.get("parse", {}).get("skill_load_tokens"),
                        "init_skills_has": "release-checklist" in (p.get("parse", {}).get("init_skills") or []),
                        "init_slash_has": "release-checklist" in (p.get("parse", {}).get("init_slash") or []),
                        "grade_checks": (p.get("grade") or {}).get("n_checks")} for p in probes]
print(json.dumps(out, indent=1))
