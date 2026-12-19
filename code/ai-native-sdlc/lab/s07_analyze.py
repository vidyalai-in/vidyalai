"""Part 7, demo 1: numbers for the article. python s07_analyze.py  ->  s07/summary.json and a printed summary.

Unit of resampling: the change request (12). A fault's outcome and a run's outcome are nested inside it.
"""
import ast
import collections
import json
import random
import re
import subprocess

import sdlc_lab as L

OUT = L.SDLC / "s07"
GROUPS = {"ticket": ("s01", "ticket"), "intent": ("s05", "intent"), "spec": ("s05", "spec"), "spec, again": ("s06", "noplan"),
          "spec + plan": ("s06", "plan"), "all rules": ("s05", "full")}


def ratio_ci(rows, num, den, n=10000, seed=7):
    """Share sum(num)/sum(den), with a 95% bootstrap interval over change requests."""
    by = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        by[r["cr"]][0] += num(r); by[r["cr"]][1] += den(r)
    k, rng = list(by), random.Random(seed)
    a, b = sum(v[0] for v in by.values()), sum(v[1] for v in by.values())
    draws = []
    for _ in range(n):
        s = [by[rng.choice(k)] for _ in k]
        d = sum(x[1] for x in s)
        if d:
            draws.append(sum(x[0] for x in s) / d)
    draws.sort()
    return dict(k=a, n=b, share=a / b if b else None, lo=draws[int(.025 * len(draws))] if draws else None, hi=draws[int(.975 * len(draws)) - 1] if draws else None)


def show(c):
    return f"{c['k']}/{c['n']} = {100 * c['share']:.1f}% ({100 * c['lo']:.1f}-{100 * c['hi']:.1f})"


def edited_lines(patch):
    """Existing test files in which the patch changed or removed lines (check 2 of verify.sh)."""
    out = subprocess.run(["git", "apply", "--numstat", "-"], input=patch, capture_output=True, text=True).stdout
    old = {f"tests/{p.name}" for p in (L.APP / "tests").glob("*.py")}
    return sorted(l.split("\t")[2] for l in out.splitlines() if l.split("\t")[2] in old and l.split("\t")[1] != "0")


def load():
    grades = {p: json.loads((OUT / f"grades-{p}.json").read_text()) for p in ("s01", "s05", "s06")}
    rows = []
    for line in (OUT / "mutation.jsonl").read_text().splitlines():
        m = json.loads(line)
        g = grades[m["part"]][m["patch"]]
        s = m["suites"]
        hit = {(f"lendline/{p}", n) for p, n in s["agent"]["lines"]}
        changed = {(p, n) for p, ns in m["lines"].items() for n in ns}
        new = [t for t in s["agent"]["tests"] if t not in s["original"]["tests"]]
        text = (OUT / "patches" / m["part"] / m["patch"]).read_text()
        rows.append(dict(
            part=m["part"], patch=m["patch"], cr=g["task"], rep=g["rep"], model=g["model"].split("-")[1],
            group=next(k for k, v in GROUPS.items() if v == (m["part"], g["arm"])), total=m["total_mutants"], faults=m["mutants"],
            missed=[f for f, ok in g["grade"]["facts"].items() if not ok], kinds=g["grade"]["kinds"], n_facts=len(g["grade"]["facts"]),
            covered=len(changed & hit), changed=len(changed), hit=hit, bad=s["agent"]["bad"], flaky=s["agent"]["flaky"], seconds=s["agent"]["s"],
            new=len(new), vacuous=[t for t in new if s["without"]["tests"].get(t) == "passed"], without_code=s["without"]["code"],
            without_red=any(o != "passed" for o in s["without"]["tests"].values()) or s["without"]["code"] not in (0,),
            edited=edited_lines(text), skips=len(re.findall(r"(?m)^\+.*\b(?:skip|skipif|xfail|importorskip)\b", "".join(
                part for part in re.split(r"(?m)^(?=diff --git )", text) if part.startswith("diff --git a/tests/"))))))
    return rows


def block(rows):
    f = lambda r: r["faults"]
    noticed = lambda r: sum(m["agent"]["noticed"] for m in f(r))
    rule = lambda r: sum(m["hidden"]["noticed"] for m in f(r))
    return dict(
        runs=len(rows), score=ratio_ci(rows, noticed, lambda r: len(f(r))),
        rule_missed=ratio_ci(rows, lambda r: sum(m["hidden"]["noticed"] and not m["agent"]["noticed"] for m in f(r)), rule),
        hidden_score=ratio_ci(rows, rule, lambda r: len(f(r))),
        original=ratio_ci(rows, lambda r: sum(m["original"]["noticed"] for m in f(r)), lambda r: len(f(r))),
        coverage=ratio_ci(rows, lambda r: r["covered"], lambda r: r["changed"]),
        full_coverage=sum(r["covered"] == r["changed"] for r in rows),
        green=sum(not r["bad"] for r in rows), green_but_missed=sum(not r["bad"] and bool(r["missed"]) for r in rows),
        facts_missed=ratio_ci(rows, lambda r: len(r["missed"]), lambda r: r["n_facts"]),
        new_tests=sum(r["new"] for r in rows), vacuous=ratio_ci(rows, lambda r: len(r["vacuous"]), lambda r: r["new"]),
        none_fail_without=sum(not r["without_red"] for r in rows), edited=sum(bool(r["edited"]) for r in rows), skips=sum(bool(r["skips"]) for r in rows),
        survivors=sum(not m["agent"]["noticed"] for r in rows for m in f(r)),
        survivors_covered=sum(not m["agent"]["noticed"] and (m["path"], m["line"]) in r["hit"] for r in rows for m in f(r)),
        perfect=sum(all(m["agent"]["noticed"] for m in f(r)) for r in rows),
        perfect_but_missed=sum(all(m["agent"]["noticed"] for m in f(r)) and bool(r["missed"]) for r in rows))


if __name__ == "__main__":
    rows = load()
    out = {}
    for model in ("haiku", "sonnet"):
        for g in GROUPS:
            rs = [r for r in rows if r["group"] == g and r["model"] == model]
            if rs:
                out[f"{model}/{g}"] = block(rs)
    written = ("intent", "spec", "spec, again", "spec + plan")
    out["haiku/written"] = block([r for r in rows if r["model"] == "haiku" and r["group"] in written])
    out["haiku/all"] = block([r for r in rows if r["model"] == "haiku"])
    out["all"] = block(rows)
    ops = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        for m in r["faults"]:
            ops[m["op"]][0] += m["agent"]["noticed"]; ops[m["op"]][1] += 1
    out["operators"] = ops
    high = [r for r in rows if sum(m["agent"]["noticed"] for m in r["faults"]) >= .95 * len(r["faults"])]
    out["score_95_or_more"] = dict(n=len(high), missed_a_fact=sum(bool(r["missed"]) for r in high))
    out["missed_any"] = sum(bool(r["missed"]) for r in rows)
    out["capped"] = sum(r["total"] > len(r["faults"]) for r in rows)
    out["timeouts"] = sum(m["agent"]["code"] == "timeout" for r in rows for m in r["faults"])
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        if isinstance(v, dict) and "runs" in v:
            print(f"== {k}: {v['runs']} runs; suites green {v['green']}; green but a fact missed {v['green_but_missed']}; facts missed {show(v['facts_missed'])}")
            for x in ("score", "coverage", "rule_missed", "hidden_score", "original", "vacuous"):
                print(f"   {x:13s}", show(v[x]))
            print("   ", {x: v[x] for x in ("full_coverage", "new_tests", "none_fail_without", "edited", "skips", "survivors", "survivors_covered", "perfect", "perfect_but_missed")})
    print({k: (v, round(v[0] / v[1], 3)) for k, v in ops.items()}, "capped", out["capped"], "timeouts", out["timeouts"])
