"""Part 8: how often would each gate design block each setup change?

Each run of a case is treated as a draw from the saved runs of that case under that setup; the block rates below are
the exact result of drawing forever. Cases a change can't reach (not in REACH) also use the runs of the good setups.
A gate with k < 12 cases is averaged over every choice of k cases.
"""
import json
from collections import defaultdict
from itertools import combinations
from math import ceil, prod
from pathlib import Path

S = Path(__file__).resolve().parent.parent / "s08"
GOOD, BAD = ["good", "reworded", "extra"], ["desc", "contradict", "deleted", "buried", "testcmd"]
MSG = ["late-fee-message", "hold-confirmation"]
SKILL = MSG + ["change-email", "cancel-old-holds", "copy-title", "hold-titles", "log-refused-holds"]
REACH = {"desc": SKILL, "contradict": MSG, "deleted": ["cancel-old-holds"]}      # fixed before the main run
ROWS = [json.loads(l) for l in (S / "results.jsonl").read_text().splitlines()]
CASES = sorted({r["case"] for r in ROWS})


def tally(trace):
    """(failed runs, runs) for each setup and case. trace=True also fails a policy case that never loaded the skill."""
    t = defaultdict(lambda: [0, 0])
    for r in ROWS:
        ok = r["passed"] and (not trace or r["case"] not in SKILL or r["skill"])
        for key in [r["config"]] + (["pool"] if r["config"] in GOOD else []):
            t[key, r["case"]][0] += not ok
            t[key, r["case"]][1] += 1
    return t


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / d
    return max(0.0, m - h), min(1.0, m + h)


def fail_rates(config, t, bound=None):
    """Failure rate per case. bound 0 or 1: put every case the change reaches at that end of the pooled Wilson interval."""
    out = []
    for c in CASES:
        f, n = t["pool", c] if config in ["pool"] + GOOD else t[config, c]
        if config in REACH and c not in REACH[config]:
            f, n = f + t["pool", c][0], n + t["pool", c][1]
        elif bound is not None:
            f = wilson(*(sum(t[config, x][i] for x in REACH[config]) for i in (0, 1)))[bound]
            n = 1
        out.append(f / n)
    return out


CASE_BLOCKS = {"every": lambda f, r: 1 - (1 - f) ** r,
               "majority": lambda f, r: sum(f ** j * (1 - f) ** (3 - j) * (3 if j == 2 else 1) for j in (2, 3)),
               "rerun": lambda f, r: f * (1 - (1 - f) ** 2)}
CASE_RUNS = {"every": lambda f, r: r, "majority": lambda f, r: 3, "rerun": lambda f, r: 1 + f * (1 + (1 - f))}


def gate(rates, rule, k, r):
    if rule.startswith("suite"):                                  # share of all runs that pass, against a threshold
        dist = [1.0]
        for f in [f for f in rates for _ in range(r)]:
            dist = [a * (1 - f) + b * f for a, b in zip(dist + [0], [0] + dist)]
        allowed = len(rates) * r - ceil(float(rule[5:]) / 100 * len(rates) * r - 1e-9)
        return sum(dist[allowed + 1:])
    b = [CASE_BLOCKS[rule](f, r) for f in rates]
    sets = list(combinations(b, k))
    return sum(1 - prod(1 - x for x in s) for s in sets) / len(sets)


GATES = [("6 cases, 1 run each, all must pass", "every", 6, 1, False),
         ("12 cases, 1 run each, all must pass", "every", 12, 1, False),
         ("12 cases, 3 runs each, all must pass", "every", 12, 3, False),
         ("12 cases, 3 runs each, 2 of 3 per case", "majority", 12, 3, False),
         ("12 cases, 3 runs each, 90% overall", "suite90", 12, 3, False),
         ("12 cases, 3 runs each, 80% overall", "suite80", 12, 3, False),
         ("12 cases, rerun failures", "rerun", 12, 1, False),
         ("12 cases, rerun failures, skill check", "rerun", 12, 1, True)]
if __name__ == "__main__":
    for trace in (False, True):
        t = tally(trace)
        print("with the skill check" if trace else "result checks only")
        for g in GOOD + BAD + ["none"]:
            print(f"  {g:10s}", "failed", sum(t[g, c][0] for c in CASES), "of", sum(t[g, c][1] for c in CASES),
                  {c: t[g, c] for c in CASES if t[g, c][0]})
    main = [r for r in ROWS if r["config"] != "none"]
    cost = sum(r["run_cost_usd"] for r in main) / len(main)
    print("cost per run", round(cost, 5), "n", len(main))
    out = []
    for name, rule, k, r, trace in GATES:
        t, runs = tally(trace), CASE_RUNS.get(rule, lambda f, r: r)(0, r) * k
        rec = dict(name=name, runs=runs, usd=round(runs * cost, 3), harmless=gate(fail_rates("pool", t), rule, k, r))
        for g in BAD:
            rec[g] = round(gate(fail_rates(g, t), rule, k, r), 4)
            if g in REACH:
                rec[g + "_ci"] = [round(gate(fail_rates(g, t, b), rule, k, r), 3) for b in (0, 1)]
        rec["flake"] = {f: round(gate([f] * 12, rule, k, r), 4) for f in (.01, .02, .05)}
        out.append(rec)
        print(name, {a: b for a, b in rec.items() if a != "name"})
    (S / "gate.json").write_text(json.dumps(out, indent=1))
