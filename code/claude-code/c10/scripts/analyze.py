"""Part 10 analysis: token deltas per plugin configuration, firing table, costs. Writes results/summary.json."""
import os
import json, math, statistics as st, sys
from pathlib import Path
R = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c10/results"))
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 8: 2.306, 10: 2.228}


def load(name):
    p = R / name
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def last_result_cost(transcript):
    """Cost from the transcript's last result event (runs with a background subagent emit two)."""
    res = [json.loads(l) for l in open(transcript) if '"type": "result"' in l or '"type":"result"' in l]
    res = [e for e in res if e.get("type") == "result"]
    return res[-1].get("total_cost_usd") if res else None, len(res)


PROJ = {"skill": 69, "agent": 26, "hooks": 0, "mcp": 0, "all": 95, "loose": None, "installed": 95,
        "pub-feature-dev": 194, "pub-pr-review-toolkit": 1600, "pub-plugin-dev": 1704,
        "pub-code-modernization": 1024, "pub-all4+hygiene": 194 + 1600 + 1704 + 1024 + 95}
tok = load("tokens.jsonl")
by = {}
for r in tok:
    by.setdefault(r["arm"].removeprefix("tok-"), []).append(r)
base = [r["parse"]["first_request"] for r in by["none"]]
out = {"tokens": {}}
for k, rs in by.items():
    v = [r["parse"]["first_request"] for r in rs]
    m = st.mean(v)
    d = m - st.mean(base)
    se = math.sqrt(st.variance(v) / len(v) + st.variance(base) / len(base))
    df = len(v) + len(base) - 2
    h = T95.get(df, 2.0) * se
    out["tokens"][k] = dict(n=len(v), mean=round(m, 1), sd=round(st.stdev(v), 1), delta=round(d, 1),
                            ci=(round(d - h, 1), round(d + h, 1)), projected=PROJ.get(k),
                            n_skills=len(rs[0]["parse"]["init_skills"]), n_agents=len(rs[0]["parse"]["init_agents"]),
                            mcp=[m_["name"] for m_ in rs[0]["parse"]["init_mcp"] or []],
                            cost_mean=round(st.mean([x["run_cost_usd"] for x in rs]), 5),
                            cache_write=round(st.mean([x["parse"]["first_request_usage"]["cache_creation_input_tokens"] for x in rs]), 1),
                            cache_read=round(st.mean([x["parse"]["first_request_usage"]["cache_read_input_tokens"] for x in rs]), 1))
fire = load("fire.jsonl")
fo = {}
for r in fire:
    a = r["arm"]
    p = r["parse"]
    e = fo.setdefault(a, dict(n=0, skill=0, agent_ns=0, agent_any=0, agents=[], mcp=0, guard=0, stop_block=0,
                              stop_runs=0, tests_after=0, checks=[], cost=[], turns=[], wall=[], results=0))
    e["n"] += 1
    e["skill"] += any(s and "release-checklist" in s for s in p["skill_calls"])
    e["agents"] += p["agent_calls"]
    e["agent_ns"] += "repo-hygiene:reviewer" in p["agent_calls"]
    e["agent_any"] += bool(p["agent_calls"])
    e["mcp"] += bool(p["mcp_calls"])
    e["guard"] += p["guard_denials"] > 0
    e["stop_block"] += any(h["hook"] == "stop" and h["decision"] == "block" for h in r["hooks"])
    e["stop_runs"] += sum(h["hook"] == "stop" for h in r["hooks"])
    e["tests_after"] += bool(r["tests_after"][0])
    if "grade" in r:
        e["checks"].append(r["grade"]["n_checks"])
    c, nres = last_result_cost(r["transcript"])
    e["cost"].append(c)
    e["results"] = max(e["results"], nres)
    e["turns"].append(r["num_turns"])
    e["wall"].append(r["wall_s"])
    e["mcp_denied"] = e.get("mcp_denied", 0) + (r["permission_denials"] or 0)
for a, e in fo.items():
    e["cost_mean"] = round(st.mean(e["cost"]), 5)
    e["turns_mean"] = round(st.mean(e["turns"]), 1)
    e["wall_median"] = round(st.median(e["wall"]), 1)
    if e["checks"]:
        e["all8"] = sum(c == 8 for c in e["checks"])
        e["all8_ci"] = wilson(e["all8"], len(e["checks"]))
    e["skill_ci"] = wilson(e["skill"], e["n"])
out["fire"] = fo
out["toy"] = [dict(arm=r["arm"], marker_has_canary=r["marker_has_canary"], claude_saw=r["claude_saw_canary"],
                   bash=r["parse"]["bash"]) for r in load("toy.jsonl")]
out["scope"] = [dict(arm=r["arm"], plugins=r["parse"]["init_plugins"], first=r["parse"]["first_request"]) for r in load("scope.jsonl")]
json.dump(out, open(R / "summary.json", "w"), indent=1)
for k, v in out["tokens"].items():
    print(f"{k:24s} n={v['n']} mean={v['mean']:8.1f} sd={v['sd']:5.1f} delta={v['delta']:7.1f} ci={v['ci']} proj={v['projected']} skills={v['n_skills']} agents={v['n_agents']} cw={v['cache_write']} cr={v['cache_read']}")
for a, e in fo.items():
    print(a, {k: e[k] for k in ("n", "skill", "agent_ns", "agents", "mcp", "guard", "stop_block", "tests_after", "cost_mean", "turns_mean", "wall_median", "results", "mcp_denied")}, e.get("all8"), e.get("all8_ci"))
print(out["toy"]); print(out["scope"])

# Sonnet check and corrected list-price totals (runs with a background subagent emit two result events;
# take the transcript's last result event's total_cost_usd for those)
son = load("sonnet.jsonl")
out["sonnet"] = [dict(arm=r["arm"], task=r["task"], skill=r["parse"]["skill_calls"], agent=r["parse"]["agent_calls"],
                      checks=r.get("grade", {}).get("n_checks"), first=r["parse"]["first_request"],
                      cost=last_result_cost(r["transcript"])[0]) for r in son]
use = [json.loads(l) for l in open(os.path.expanduser("~/.cache/vidyalai-scratch/cc/lab/cc_usage.jsonl")) if '"part": "c10"' in l]
tot = {"haiku": [0, 0.0], "sonnet": [0, 0.0]}
for u in use:
    k = "haiku" if "haiku" in u["model"] else "sonnet"
    c = u.get("run_cost_usd") or u.get("total_cost_usd") or 0
    if u.get("transcript") and Path(u["transcript"]).exists():
        lc, n = last_result_cost(u["transcript"])
        if n > 1 and lc:
            c = max(c, lc)
    tot[k][0] += 1
    tot[k][1] += c
out["totals"] = {k: dict(runs=v[0], list_price=round(v[1], 3)) for k, v in tot.items()}
json.dump(out, open(R / "summary.json", "w"), indent=1)
print(out["sonnet"]); print(out["totals"])
