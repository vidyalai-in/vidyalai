"""Part 12, demo 2: the numbers in the article. python s12_analyze.py [results.jsonl] [judge.jsonl]

The unit is the incident. Intervals for shares come from resampling incidents (with their repeats), because the
repeats of one incident rise and fall together; Wilson intervals are used only where each incident counts once.
"""
import json
import random
import sys
from collections import defaultdict

from sdlc_lab import wilson
from s12_diagnose import S12

rows = [json.loads(l) for l in (S12 / (sys.argv[1] if len(sys.argv) > 1 else "results.jsonl")).read_text().splitlines()]
key = {p.parent.name: json.loads(p.read_text()) for p in (S12 / "cases").glob("*/answer.json")}
CODE, OUT = [c for c in sorted(key) if key[c]["where"] == "code"], [c for c in sorted(key) if key[c]["where"] == "outside"]


def share(rs, f, cases, B=10000):
    by = defaultdict(list)
    for r in rs:
        if r["task"] in cases:
            by[r["task"]].append(bool(f(r)))
    k, n = sum(map(sum, by.values())), sum(map(len, by.values()))
    if not n:
        return None
    rng, v, draws = random.Random(0), list(by.values()), []
    for _ in range(B):
        s = [rng.choice(v) for _ in v]
        draws.append(sum(map(sum, s)) / sum(map(len, s)))
    draws.sort()
    return dict(k=k, n=n, p=k / n, lo=draws[int(.025 * B)], hi=draws[int(.975 * B)], wilson=wilson(k, n))


show = lambda d: "-" if d is None else f"{d['k']}/{d['n']} {d['p']:.0%} (incidents {d['lo']:.0%}-{d['hi']:.0%}; Wilson {d['wilson'][0]:.0%}-{d['wilson'][1]:.0%})"
out = {}
print("heuristic 'blame the newest deploy':", sum(key[c]["last_deploy"] == key[c]["commit"] for c in CODE), "of", len(CODE), "code faults; wrong on all", len(OUT), "outside")
groups = sorted({(r["arm"], r["model"]) for r in rows})
judge = {}
if len(sys.argv) > 2:
    for l in (S12 / sys.argv[2]).read_text().splitlines():
        j = json.loads(l); judge[j["arm"], j["model"], j["rep"], j["case"]] = j
for g in groups:
    rs = [r for r in rows if (r["arm"], r["model"]) == g]
    good = [r for r in rs if not r["is_error"] and r["out"]]
    print("\n==", *g, "runs", len(rs), "answered", len(good), "sandbox", {r["sandbox_enabled"] for r in rs}, "unchanged", {r["unchanged"] for r in rs},
          "denied", sum(r["permission_denials"] or 0 for r in rs), "versions", {r["cc_version"] for r in rs})
    G = lambda name: (lambda r: r["grade"][name])
    res = dict(right_code=share(good, G("right"), CODE), file=share(good, G("file_right"), CODE), right_outside=share(good, G("right"), OUT),
               blamed_innocent_code=share(good, G("blamed_innocent"), CODE), blamed_innocent_outside=share(good, G("blamed_innocent"), OUT),
               unknown=share(good, G("said_unknown"), CODE + OUT), headings=share(good, G("headings"), CODE + OUT), numbers=share(good, G("has_numbers"), CODE + OUT))
    for conf in ("low", "medium", "high"):
        res["right_when_" + conf] = share([r for r in good if r["grade"]["confidence"] == conf], G("right"), CODE + OUT)
    J = [(r, judge[r["arm"], r["model"], r["rep"], r["task"]]) for r in good if (r["arm"], r["model"], r["rep"], r["task"]) in judge]
    if J:
        look = {id(r): j for r, j in J}
        jr = [r for r, _ in J]
        j = lambda f: (lambda r: f(look[id(r)]))
        res.update(mechanism=share(jr, j(lambda x: x["mechanism"] == "yes"), CODE), mechanism_outside=share(jr, j(lambda x: x["mechanism"] == "yes"), OUT),
                   problem=share(jr, j(lambda x: x["problem_stated"]), CODE + OUT), invented=share(jr, j(lambda x: len(x["invented"]) > 0), CODE + OUT),
                   rules_made_up=share(jr, j(lambda x: x["rules_made_up"] > 0), CODE + OUT), designs=share(jr, j(lambda x: x["designs_the_fix"]), CODE + OUT))
        print("  invented statements per file", sum(len(x["invented"]) for _, x in J) / len(J))
    for k, v in res.items():
        print(f"  {k:26s}", show(v))
    mean = lambda k: sum(r[k] or 0 for r in good) / len(good)
    res["means"] = {k: mean(k) for k in ("run_cost_usd", "wall_s", "num_turns", "input_tokens", "cache_read", "cache_write", "output_tokens")}
    print("  means", {k: round(v, 4) for k, v in res["means"].items()}, "total $", round(sum(r["run_cost_usd"] or 0 for r in rs), 2))
    print("  per case", " ".join(f"{c}:{sum(r['grade']['right'] for r in good if r['task'] == c)}/{sum(r['task'] == c for r in good)}" for c in sorted(key)))
    out["/".join(g)] = res
(S12 / "summary.json").write_text(json.dumps(out, indent=1))
