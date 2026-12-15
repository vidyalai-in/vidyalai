"""Summarize n07 runs into results.json (small; no code or replies, only counts and sizes)."""
import os
import json, re, sys, collections, statistics
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import mathsearch as M

R = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n07/runs"))
NS = [str(n) for n in M.NS]
out = {"known": {str(k): v for k, v in M.KNOWN.items()}}


def stats_sizes(per_seed):  # per_seed: list of {n: size}
    d = {}
    for n in NS:
        xs = [s[n] for s in per_seed]
        m, lo, hi = M.boot_mean(xs)
        k = sum(x == M.KNOWN[int(n)] for x in xs)
        p, plo, phi = M.wilson(k, len(xs))
        d[n] = dict(mean=round(m, 2), ci=[round(lo, 2), round(hi, 2)], min=min(xs), max=max(xs),
                    hit_opt=k, seeds=len(xs), hit_ci=[round(plo, 3), round(phi, 3)],
                    dist=dict(collections.Counter(xs)))
    return d


def literal_list(code):
    return bool(code and re.search(r"\[\s*\d+(\s*,\s*\d+){7,}", code))


for arm in ("haiku_off", "haiku_think"):
    f = R / f"search_{arm}.jsonl"
    if not f.exists():
        continue
    rows = [json.loads(l) for l in open(f)]
    seeds = sorted({r["seed"] for r in rows})
    rounds = max(r["round"] for r in rows)
    res = {}
    for upto in (1, rounds):
        per_seed = []
        for s in seeds:
            best = {n: 0 for n in NS}
            for r in rows:
                if r["seed"] == s and r["round"] <= upto:
                    for n in NS:
                        if r["res"][n]["valid"]:
                            best[n] = max(best[n], r["res"][n]["size"])
            per_seed.append(best)
        res[f"after_round_{upto}"] = stats_sizes(per_seed)
        res[f"after_round_{upto}"]["total_mean"] = round(statistics.mean(sum(b.values()) for b in per_seed), 2)
    allv = sum(all(r["res"][n]["valid"] for n in NS) for r in rows)
    anyv = sum(any(r["res"][n]["valid"] for n in NS) for r in rows)
    nocode = sum(r["code"] is None for r in rows)
    reasons = collections.Counter(r["res"][n]["reason"].split(":")[0][:50] for r in rows for n in NS if not r["res"][n]["valid"])
    cut = sum(r["stop"] == "max_tokens" for r in rows)
    refusals = sum(r["stop"] == "refusal" for r in rows)
    failed = sum(r["result_type"] != "succeeded" for r in rows)
    p, lo, hi = M.wilson(allv, len(rows))
    cpu = []
    for s in seeds:
        for n in NS:
            cpu.append(sum((r["res"][n].get("cpu") or 0) for r in rows if r["seed"] == s))
    out_tok = [r["usage"]["output_tokens"] for r in rows if r["usage"]]
    by_round = {}
    for rnd in range(1, rounds + 1):
        rr = [r for r in rows if r["round"] == rnd]
        k = sum(all(r["res"][n]["valid"] for n in NS) for r in rr)
        by_round[rnd] = dict(valid_all=k, of=len(rr), mean_total=round(statistics.mean(r["total"] for r in rr), 2))
    res.update(candidates=len(rows), valid_all_n=allv, valid_all_ci=[round(p, 3), round(lo, 3), round(hi, 3)],
               valid_any_n=anyv, no_code=nocode, cut_off=cut, refusals=refusals, failed=failed,
               invalid_reasons=dict(reasons.most_common(8)), literal_lists=sum(literal_list(r["code"]) for r in rows),
               cpu_per_seed_per_n=dict(median=round(statistics.median(cpu), 1), max=round(max(cpu), 1)),
               output_tokens=dict(mean=round(statistics.mean(out_tok)), max=max(out_tok)), by_round=by_round)
    out[arm] = res

bf = R / "baseline.jsonl"
if bf.exists():
    rows = [json.loads(l) for l in open(bf)]
    for m in ("greedy", "local"):
        per_seed = collections.defaultdict(dict)
        marks = collections.defaultdict(dict)
        for r in rows:
            if r["method"] == m:
                per_seed[r["seed"]][str(r["n"])] = r["size"]
                for c, v in r["marks"].items():
                    marks[c].setdefault(r["seed"], {})[str(r["n"])] = v
        full = [v for v in per_seed.values() if len(v) == 4]
        out[m] = {"after_30s": stats_sizes(full), "seeds": len(full)}
        for c in ("1", "3", "10"):
            ms = [v for v in marks[c].values() if len(v) == 4]
            out[m][f"after_{c}s"] = {n: round(statistics.mean(x[n] for x in ms), 2) for n in NS}

proofs = {}
for f in sorted(R.glob("proofs_*.jsonl")):
    rows = [json.loads(l) for l in open(f)]
    key = f.stem.replace("proofs_", "")
    items = {it[0]: it for it in M.STATEMENTS}
    for r in rows:  # re-grade from the saved reply with the current exact checkers
        if r.get("parsed") and r.get("stop") != "refusal":
            v, it = r["reply"]["verdict"], items[r["id"]]
            if it[2]:
                r["outcome"] = {"proved": "proved_true", "disproved": "false_alarm", "unsure": "unsure"}[v]
            elif v == "disproved":
                r["outcome"] = "correct_disproof" if M.check_counterexample(it, r["reply"]) else (
                    "disproved_no_counterexample" if r["reply"].get("counterexample_n") is None
                    and not r["reply"].get("counterexample_set") else "invalid_counterexample")
            else:
                r["outcome"] = {"proved": "wrong_proof", "unsure": "unsure"}[v]
    d = {}
    for truth in (False, True):
        rr = [r for r in rows if r.get("truth") is truth]
        c = collections.Counter(r["outcome"] if r["stop"] != "refusal" else "refused" for r in rr)
        d["true" if truth else "false"] = dict(n=len(rr), **{k: [v, *[round(x, 3) for x in M.wilson(v, len(rr))[1:]]] for k, v in c.items()})
    hard = collections.defaultdict(collections.Counter)
    for r in rows:
        if r.get("truth") is False:
            hard[r["id"]][r["outcome"] if r["stop"] != "refusal" else "refused"] += 1
    d["by_item"] = {k: dict(v) for k, v in sorted(hard.items())}
    d["cut_off"] = sum(r.get("stop") == "max_tokens" for r in rows)
    d["errored"] = sum("result_type" in r and r.get("stop") is None for r in rows)
    d["out_tokens_mean"] = round(statistics.mean(r["usage"]["output_tokens"] for r in rows if r.get("usage")))
    proofs[key] = d
out["proofs"] = proofs

cost = collections.defaultdict(float)
for l in open(os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab/ledger.jsonl")):
    e = json.loads(l)
    if e["part"] == "n07":
        cost[re.sub(r" (round \d+|\d+|[ft]\d\d)$", "", e["note"])] += e["cost"]
out["cost"] = {k: round(v, 4) for k, v in sorted(cost.items())}
out["cost_total"] = round(sum(cost.values()), 4)
json.dump(out, open(os.path.expanduser("~/.cache/vidyalai-scratch/n07/results.json"), "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])
