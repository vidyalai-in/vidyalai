"""Part 4: turn the judge's labels, the questions and the usage log into the article's numbers (s04/summary.json)."""
import json
import random
import sys
from collections import Counter, defaultdict

import sdlc_lab as L
import cc_run
from s04_interview import OUT, PART
from s04_judge import CONDS

KINDS = ("ticket", "policy", "requester")
KIND = {cr: {f["id"]: f["kind"] for f in L.facts(cr)} for cr in L.DEV}
TEXT = {cr: {f["id"]: f["text"] for f in L.facts(cr)} for cr in L.DEV}


def rows(name):
    p = OUT / name
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def boot(per_cr, n=10000, seed=4):
    """per_cr: {cr: (hits, total)}. Ratio of sums, with a 95% interval from resampling change requests."""
    rng, crs = random.Random(seed), list(per_cr)
    point = sum(per_cr[c][0] for c in crs) / sum(per_cr[c][1] for c in crs)
    draws = []
    for _ in range(n):
        s = [per_cr[rng.choice(crs)] for _ in crs]
        draws.append(sum(a for a, _ in s) / sum(b for _, b in s))
    draws.sort()
    return [round(x, 4) for x in (point, draws[int(.025 * n)], draws[int(.975 * n) - 1])]


def share(j, cond, kind, labels=("stated",), rep=None):
    per = {}
    for r in j:
        if r["cond"] == cond and rep in (None, r["rep"]):
            ids = [f for f in r["facts"] if KIND[r["cr"]][f] == kind]
            a, b = per.get(r["cr"], (0, 0))
            per[r["cr"]] = (a + sum(r["facts"][f] in labels for f in ids), b + len(ids))
    return {c: v for c, v in per.items() if v[1]}


def diff(a, b):
    return {c: (a[c][0] - b[c][0], a[c][1]) for c in a}


def main(which="sonnet"):
    j = rows(f"judge-{which}.jsonl")
    iv, qa = rows("interviews.jsonl"), rows("qa.jsonl")
    out = {"judge": which, "n_judged": len(j), "share": {}, "labels": {}, "invented": {}, "diff": {}}
    for c in CONDS:
        out["share"][c] = {k: dict(zip(("mean", "lo", "hi"), boot(share(j, c, k)))) |
                           {"hits": sum(v[0] for v in share(j, c, k).values()), "n": sum(v[1] for v in share(j, c, k).values())}
                           for k in KINDS}
        out["labels"][c] = {k: dict(Counter(l for r in j if r["cond"] == c for f, l in r["facts"].items()
                                            if KIND[r["cr"]][f] == k)) for k in KINDS}
        n = [len(r["invented"]) for r in j if r["cond"] == c]
        out["invented"][c] = {"total": sum(n), "docs": len(n), "docs_with": sum(x > 0 for x in n)}
    req = lambda c, **k: share(j, c, "requester", **k)
    for a, b in [("interview-k4", "oneshot"), ("checklist-k4", "oneshot"), ("checklist-k4", "interview-k4"),
                 ("checklist-k1", "interview-k1"), ("checklist-k2", "interview-k2"), ("interview-k2", "interview-k1"), ("interview-k4", "interview-k2"),
                 ("checklist-k2", "checklist-k1"), ("checklist-k4", "checklist-k2")]:
        out["diff"][f"{a} - {b}"] = boot(diff(req(a), req(b)))
    out["by_rep"] = {c: [round(sum(v[0] for v in req(c, rep=r).values()) / sum(v[1] for v in req(c, rep=r).values()), 3)
                         for r in (0, 1)] for c in CONDS}
    out["by_cr"] = {c: {cr: f"{h}/{n}" for cr, (h, n) in sorted(req(c).items())} for c in ("oneshot", "interview-k4", "checklist-k4")}
    # where requester facts were lost: never given away by an answer, or given away but not in the file
    out["flow"] = {}
    for arm in ("interview", "checklist"):
        c = Counter()
        for r in j:
            if r["cond"] != f"{arm}-k4":
                continue
            told = {f for x in qa if (x["arm"], x["cr"], x["rep"]) == (arm, r["cr"], r["rep"]) for f in x["facts"]}
            for f, l in r["facts"].items():
                if KIND[r["cr"]][f] == "requester":
                    c[("told" if f in told else "not told", l)] += 1
        out["flow"][arm] = {f"{a}, {b}": n for (a, b), n in sorted(c.items())}
        q = [x for x in qa if x["arm"] == arm]
        out["flow"][arm + "_questions"] = {
            "questions": len(q), "idk": sum("don't know" in x["answer"].lower() for x in q),
            "idk_only": sum("don't know" in x["answer"].lower() and not x["facts"] for x in q),
            "by_round": {k: {"questions": sum(x["round"] == k for x in q),
                             "new_requester_facts": len({(x["cr"], x["rep"], f) for x in q if x["round"] == k for f in x["facts"]
                                                         if KIND[x["cr"]][f] == "requester"} -
                                                        {(x["cr"], x["rep"], f) for x in q if x["round"] < k for f in x["facts"]})}
                         for k in range(1, 5)},
            "rounds_used": dict(Counter(x["rounds"] for x in iv if x["arm"] == arm))}
    missed = Counter()
    for r in j:
        if r["cond"] in ("interview-k4", "checklist-k4"):
            for f, l in r["facts"].items():
                if KIND[r["cr"]][f] == "requester" and l != "stated":
                    missed[(r["cr"], f)] += 1
    out["missed_most"] = [[f"{cr} {f}", n, TEXT[cr][f]] for (cr, f), n in missed.most_common(20)]
    # cost: an interview's own run plus its share of the requester runs
    use = [json.loads(l) for l in cc_run.USAGE.read_text().splitlines()]
    use = [u for u in use if u["part"] == PART and u["rep"] in (0, 1) and u["arm"] != "judge"]
    out["usage"] = {}
    for arm in ("oneshot", "interview", "checklist"):
        mine, req_ = [u for u in use if u["arm"] == arm], [u for u in use if u["arm"] == f"requester-{arm}"]
        t = lambda us, k: sum(u[k] or 0 for u in us)
        n = len(mine)
        out["usage"][arm] = {"interviews": n, "requester_runs": len(req_),
                             "agent_usd_each": round(t(mine, "run_cost_usd") / n, 4), "requester_usd_each": round(t(req_, "run_cost_usd") / n, 4),
                             "turns": round(t(mine, "num_turns") / n, 1),
                             **{k: round(t(mine, k) / n) for k in ("input_tokens", "cache_read", "cache_write", "output_tokens")},
                             "words": round(sum(x["words"] for x in iv if x["arm"] == arm) / n)}
    (OUT / f"summary-{which}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
