"""Analyze Part 4's chain runs: results.jsonl -> summary.json (+ printed tables)."""

import os
import json
import math
import random
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c04_context as c4  # noqa: E402

OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c04"))
CHAINS = ("sqlparse", "parse", "tomlkit")
ARMS = ("long", "fresh", "compact")
MODEL = sys.argv[1] if len(sys.argv) > 1 else "claude-haiku-5-5"
TAG = "" if MODEL == "claude-haiku-5-5" else "-sonnet"


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def tci(xs):
    """mean and 95% t-interval half-width."""
    n = len(xs)
    m = st.mean(xs)
    if n < 2:
        return m, float("nan")
    tq = {2: 12.71, 3: 4.30, 4: 3.18, 5: 2.78, 6: 2.57, 7: 2.45, 8: 2.36, 9: 2.31, 10: 2.26}.get(n, 1.96 if n > 30 else 2.04)
    return m, tq * st.stdev(xs) / math.sqrt(n)


def boot(units, f, B=5000, seed=1):
    """percentile bootstrap over units (list), statistic f(list)."""
    r = random.Random(seed)
    vals = sorted(f([r.choice(units) for _ in units]) for _ in range(B))
    return vals[int(0.025 * B)], vals[int(0.975 * B)]


rows = [json.loads(l) for l in (OUT / "results.jsonl").read_text().splitlines()]
rows = [r for r in rows if r.get("model", MODEL) == MODEL and r.get("chain") in CHAINS]
bugs = [r for r in rows if r.get("kind") == "bug"]
comp = [r for r in rows if r.get("kind") == "compact"]
final = [r for r in rows if r.get("kind") == "final"]

# per-request detail from transcripts
for r in bugs:
    q = c4.requests(r["transcript"])
    r["reqs"] = [dict(ctx=c4.ctx(u), cr=u["cache_read"], cw=u["cache_write"], inp=u["input"], out=u["output"]) for u in q]
    res = c4.result_event(r["transcript"])
    u = res.get("usage") or {}
    cc = u.get("cache_creation") or {}
    r["cw1h"], r["cw5m"] = cc.get("ephemeral_1h_input_tokens", 0), cc.get("ephemeral_5m_input_tokens", 0)
    r["tok"] = dict(input=u.get("input_tokens", 0), cache_read=u.get("cache_read_input_tokens", 0),
                    cache_write=u.get("cache_creation_input_tokens", 0), output=u.get("output_tokens", 0))
    r["cost"] = c4.run_cost(res)
    r["first_cr"] = r["reqs"][0]["cr"] if r["reqs"] else None
    r["first_cw"] = r["reqs"][0]["cw"] if r["reqs"] else None
    r["over100k"] = sum(x["ctx"] > 100_000 for x in r["reqs"])
    r["ran_tests"] = any("pytest" in json.dumps(e) for e in c4.events(r["transcript"])
                         if e.get("type") == "assistant")
for r in comp:
    res = c4.result_event(r["transcript"])
    r["cost"] = c4.run_cost(res)
    r["compact_metadata"] = next((e.get("compact_metadata") for e in c4.events(r["transcript"])
                                  if e.get("subtype") == "compact_boundary"), None)

S ={"model": MODEL, "arms": {}}
print(f"model {MODEL}: {len(bugs)} bug runs, {len(comp)} compact runs, {len(final)} finished chains")
for arm in ARMS:
    b = [r for r in bugs if r["arm"] == arm]
    if not b:
        continue
    k, n = sum(r["resolved"] for r in b), len(b)
    lo, hi = wilson(k, n)
    cost_bug = [r["cost"] for r in b]
    cm = [r["cost"] for r in comp if r["arm"] == "compact-op"] if arm == "compact" else []
    # chain-run totals (cost incl. compaction runs)
    runs = defaultdict(lambda: dict(cost=0.0, bugs=0, solved=0, tok=defaultdict(int), wall=0.0))
    for r in b:
        key = (r["chain"], r["rep"])
        runs[key]["cost"] += r["cost"]
        runs[key]["bugs"] += 1
        runs[key]["solved"] += r["resolved"]
        runs[key]["wall"] += r["wall_s"]
        for kk, v in r["tok"].items():
            runs[key]["tok"][kk] += v
    if arm == "compact":
        for r in comp:
            key = (r["chain"], r["rep"])
            if key in runs:
                runs[key]["cost"] += r["cost"]
                runs[key]["wall"] += r["wall_s"]
    units = list(runs.values())
    per_bug_cost = sum(u["cost"] for u in units) / sum(u["bugs"] for u in units)
    pbc_ci = boot(units, lambda us: sum(u["cost"] for u in us) / sum(u["bugs"] for u in us))
    tok = {kk: sum(r["tok"][kk] for r in b) / n for kk in ("input", "cache_read", "cache_write", "output")}
    allin = tok["input"] + tok["cache_read"] + tok["cache_write"]
    fin = [f for f in final if f["arm"] == arm]
    lost = sum(1 for r in b if r["resolved"] and not next(
        (f["final_resolved"][r["task_id"]] for f in fin if f["chain"] == r["chain"] and f["rep"] == r["rep"]), True))
    fin_k = sum(sum(f["final_resolved"].values()) for f in fin)
    fin_n = sum(len(f["final_resolved"]) for f in fin)
    S["arms"][arm] = dict(
        n=n, resolved=k, rate=k / n, ci=(lo, hi), final_resolved=fin_k, final_n=fin_n,
        lost_by_later_edit=lost,
        cost_per_bug_incl_compaction=per_bug_cost, cost_per_bug_ci=pbc_ci,
        cost_per_bug_agent_only=st.mean(cost_bug), compaction_cost_mean=st.mean(cm) if cm else None,
        compaction_runs=len(cm), turns=tci([r["num_turns"] for r in b]), wall=tci([r["wall_s"] for r in b]),
        tokens_per_bug=tok, cache_read_share=tok["cache_read"] / allin,
        cw1h_per_bug=st.mean(r["cw1h"] for r in b), cw5m_per_bug=st.mean(r["cw5m"] for r in b),
        ctx_first=tci([r["ctx_first"] for r in b]), ctx_max_peak=max(r["ctx_max"] for r in b),
        first_req_cache_write=tci([r["first_cw"] for r in b]),
        requests_over_100k=sum(r["over100k"] for r in b), requests=sum(len(r["reqs"]) for r in b),
        ran_tests=sum(r["ran_tests"] for r in b),
        chain_cost=tci([u["cost"] for u in units]), n_chain_runs=len(units))
    a = S["arms"][arm]
    print(f"\n[{arm}] resolved {k}/{n} = {k/n:.1%} ({lo:.1%}-{hi:.1%}); final {fin_k}/{fin_n}; lost later {lost}")
    print(f"  cost/bug incl compaction ${per_bug_cost:.4f} (95% {pbc_ci[0]:.4f}-{pbc_ci[1]:.4f}); agent-only ${st.mean(cost_bug):.4f};"
          f" compaction mean ${a['compaction_cost_mean'] or 0:.4f} x{len(cm)}")
    print(f"  turns {a['turns'][0]:.1f}±{a['turns'][1]:.1f}  wall {a['wall'][0]:.1f}±{a['wall'][1]:.1f}s"
          f"  ctx_first {a['ctx_first'][0]:.0f}±{a['ctx_first'][1]:.0f}  peak {a['ctx_max_peak']}")
    print(f"  tokens/bug {json.dumps({kk: round(v) for kk, v in tok.items()})}  cache-read share {a['cache_read_share']:.1%}"
          f"  cw1h {a['cw1h_per_bug']:.0f} cw5m {a['cw5m_per_bug']:.0f}  first-req cw {a['first_req_cache_write'][0]:.0f}")
    print(f"  requests>100k {a['requests_over_100k']}/{a['requests']}  ran tests {a['ran_tests']}/{n}")

# by step: context before each bug and cost per bug, per arm (mean over chains x reps that have the step)
S["by_step"] = {}
for arm in ARMS:
    S["by_step"][arm] = []
    for i in range(5):
        b = [r for r in bugs if r["arm"] == arm and r["step"] == i]
        if not b:
            continue
        S["by_step"][arm].append(dict(step=i + 1, n=len(b), ctx_first=tci([r["ctx_first"] for r in b]),
                                      cost=tci([r["cost"] for r in b]), solved=sum(r["resolved"] for r in b)))
print("\nctx before bug by step:")
for arm in ARMS:
    print(arm, [(d["step"], round(d["ctx_first"][0]), d["n"]) for d in S["by_step"][arm]])
# sqlparse only (5 steps) for the chart
S["sqlparse_by_step"] = {}
for arm in ARMS:
    S["sqlparse_by_step"][arm] = []
    for i in range(5):
        b = [r for r in bugs if r["arm"] == arm and r["step"] == i and r["chain"] == "sqlparse"]
        if b:
            S["sqlparse_by_step"][arm].append(dict(step=i + 1, n=len(b), ctx_first=tci([r["ctx_first"] for r in b]),
                                                   cost=tci([r["cost"] for r in b])))
# timeline of one chain run (sqlparse rep 0) per arm: context per request, in order
S["timeline"] = {}
for arm in ARMS:
    b = sorted([r for r in bugs if r["arm"] == arm and r["chain"] == "sqlparse" and r["rep"] == 0], key=lambda r: r["step"])
    S["timeline"][arm] = [[x["ctx"] for x in r["reqs"]] for r in b]

# paired comparison by (chain, rep, step)
key = lambda r: (r["chain"], r["rep"], r["step"])  # noqa: E731
by = {arm: {key(r): r["resolved"] for r in bugs if r["arm"] == arm} for arm in ARMS}
S["paired"] = {}
for a, bb in (("long", "fresh"), ("compact", "fresh"), ("long", "compact")):
    common = set(by[a]) & set(by[bb])
    only_a = sum(by[a][k] and not by[bb][k] for k in common)
    only_b = sum(by[bb][k] and not by[a][k] for k in common)
    S["paired"][f"{a}_vs_{bb}"] = dict(n=len(common), only_first=only_a, only_second=only_b)
    print(f"paired {a} vs {bb}: n={len(common)} only {a}={only_a} only {bb}={only_b}")

# compaction metadata
S["compaction"] = [dict(chain=r["chain"], rep=r["rep"], step=r["step"], cost=r["cost"],
                        pre=(r.get("compact_metadata") or {}).get("pre_tokens"),
                        post=(r.get("compact_metadata") or {}).get("post_tokens"),
                        dur_ms=(r.get("compact_metadata") or {}).get("duration_ms")) for r in comp]
if comp:
    pre = [c["pre"] for c in S["compaction"] if c["pre"]]
    post = [c["post"] for c in S["compaction"] if c["post"]]
    print(f"compaction: n={len(comp)} pre mean {st.mean(pre):.0f} (max {max(pre)}) post mean {st.mean(post):.0f}"
          f" cost mean ${st.mean(c['cost'] for c in S['compaction']):.4f}")

# failures list
S["failures"] = [dict(arm=r["arm"], chain=r["chain"], rep=r["rep"], step=r["step"], task=r["task_id"], grade=r["grade"],
                      transcript=r["transcript"]) for r in bugs if not r["resolved"]]
print("\nfailures:")
for f in S["failures"]:
    print(" ", f["arm"], f["chain"], f["rep"], f["step"], f["task"], f["grade"])
S["interference"] = [dict(arm=r["arm"], chain=r["chain"], rep=r["rep"], step=r["step"], earlier=r["earlier_resolved"])
                     for r in bugs if r["earlier_resolved"] and not all(r["earlier_resolved"].values())]
print("interference/earlier-unresolved events:", len(S["interference"]))
(OUT / f"summary{TAG}.json").write_text(json.dumps(S, indent=1, default=float))
