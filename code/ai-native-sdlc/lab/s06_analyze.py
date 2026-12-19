"""Part 6: every number in the article, from results.jsonl, plans.jsonl, the saved patches and fact-map.jsonl.

    python s06_analyze.py > ../s06/analyze.txt      # also writes ../s06/summary.json

The drift arm is the plan build plus one feedback session; where plan_check.py was clean it is the plan build itself.
"""
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import sdlc_lab as L
from s06_run import CHECK, OUT, commit, git, plan_path, rows, spec

KINDS = ("ticket", "policy", "requester")
TITLES = {"undeclared": "Changed, but not in the plan", "untouched": "In the plan, but not changed",
          "unplanned": "Requirement not in the plan's Proof section", "untested": "Requirement that no new test names"}


def rechecked(patch, cr, rep, original=True):
    """plan_check.py on a saved patch, against the plan as approved (original) or as the branch left it."""
    d = Path(tempfile.mkdtemp(prefix="s06-re-")) / "app"
    try:
        shutil.copytree(L.APP, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (d / "changes" / cr).mkdir(parents=True)
        (d / "changes" / cr / "spec.md").write_text(spec(cr, rep))
        if "noplan" not in patch:
            (d / "changes" / cr / "plan.md").write_text(plan_path(cr, rep).read_text())
        subprocess.run(["git", "init", "-q", str(d)], check=True)
        commit(d, "base")
        text = (OUT / "patches" / patch).read_text()
        subprocess.run(["git", "apply", "--whitespace=nowarn", *(["--exclude=changes/*"] if original else []), "-"], cwd=d, input=text,
                       text=True, check=True)
        commit(d, "work")
        if "noplan" in patch:
            (d / "changes" / cr / "plan.md").write_text(plan_path(cr, rep).read_text())
        root = git(d, "rev-list", "--max-parents=0", "HEAD").split()[0]
        p = subprocess.run([sys.executable, str(CHECK), f"changes/{cr}", root], cwd=d, capture_output=True, text=True)
        assert not p.stderr, p.stderr
        out = {k: [x.split(": ", 1)[1] for x in p.stdout.splitlines() if x.startswith(t)] for k, t in TITLES.items()}
        sizes = Counter()
        for line in git(d, "diff", "--numstat", root, "HEAD").splitlines():
            a, b, name = line.split("\t")
            sizes["plan" if name.startswith("changes/") else "tests" if name.startswith("tests/") else
                  "docs" if name.endswith(".md") else "code"] += int(a) + int(b)
        files = [x for x in git(d, "diff", "--name-only", "--no-renames", root, "HEAD").splitlines() if not x.startswith("changes/")]
        return out, sizes, files
    finally:
        shutil.rmtree(d.parent)


def boot(values, draws=10000, seed=6):
    """values: {cr: [(hits, n), ...]}. Ratio of sums, resampling change requests."""
    crs, rng = sorted(values), random.Random(seed)
    tot = {c: (sum(h for h, _ in v), sum(n for _, n in v)) for c, v in values.items()}
    f = lambda cs: sum(tot[c][0] for c in cs) / max(1e-9, sum(tot[c][1] for c in cs))
    s = sorted(f([rng.choice(crs) for _ in crs]) for _ in range(draws))
    return dict(mean=f(crs), lo=s[int(.025 * draws)], hi=s[int(.975 * draws)], hits=sum(t[0] for t in tot.values()),
                n=sum(t[1] for t in tot.values()))


def boot_diff(a, b, draws=10000, seed=6):
    """Difference b - a of two ratios over the same change requests."""
    crs, rng = sorted(a), random.Random(seed)
    s = lambda v: {c: (sum(h for h, _ in x), sum(n for _, n in x)) for c, x in v.items()}
    ta, tb = s(a), s(b)
    f = lambda cs: (sum(tb[c][0] for c in cs) / max(1e-9, sum(tb[c][1] for c in cs))
                    - sum(ta[c][0] for c in cs) / max(1e-9, sum(ta[c][1] for c in cs)))
    d = sorted(f([rng.choice(crs) for _ in crs]) for _ in range(draws))
    return dict(diff=f(crs), lo=d[int(.025 * draws)], hi=d[int(.975 * draws)])


def main():
    res = {(r["arm"], r["task"], r["rep"]): r for r in rows() if not r["is_error"]}
    plans = {(r["task"], r["rep"]): r for r in rows("plans.jsonl") if r["ok"]}
    fmap = {(r["cr"], r["rep"]): r["facts"] for r in rows("fact-map.jsonl")}
    cells = sorted({(c, r) for a, c, r in res if a == "plan"} & {(c, r) for a, c, r in res if a == "noplan"})
    final = {}
    for c, r in cells:
        final["noplan", c, r], final["plan", c, r] = res["noplan", c, r], res["plan", c, r]
        for a in ("drift", "relook"):
            final[a, c, r] = res.get((a, c, r), res["plan", c, r])
    arms = ("noplan", "plan", "drift", "relook")
    S = {"cells": len(cells), "arms": {}, "diffs": {}}
    info = {k: rechecked(v["patch"], k[1], k[2]) for k, v in final.items()}
    left = {k: rechecked(v["patch"], k[1], k[2], original=False)[0] for k, v in final.items() if k[0] != "noplan"}

    def ratio(arm, fn):
        out = {}
        for c, r in cells:
            out.setdefault(c, []).append(fn(arm, c, r))
        return out
    nreq = lambda c, r: len(set(re.findall(r"^#+ +(R\d+)\b", spec(c, r), re.M)))
    facts = lambda a, c, r: final[a, c, r]["grade"]["facts"]
    M = {k: (lambda a, c, r, k=k: tuple(final[a, c, r]["grade"]["kinds"].get(k, [0, 0]))) for k in KINDS}
    M["all"] = lambda a, c, r: (final[a, c, r]["grade"]["passed"], final[a, c, r]["grade"]["total"])
    if fmap:
        held = lambda c, r: [f for f, v in fmap[c, r].items() if v["label"] == "stated"]
        M["held"] = lambda a, c, r: (sum(facts(a, c, r)[f] for f in held(c, r)), len(held(c, r)))
        M["not_held"] = lambda a, c, r: (sum(v for f, v in facts(a, c, r).items() if f not in held(c, r)), len(facts(a, c, r)) - len(held(c, r)))
    M["every_fact"] = lambda a, c, r: (int(final[a, c, r]["grade"]["all"]), 1)
    M["old_ok"] = lambda a, c, r: (int(final[a, c, r]["grade"]["old_ok"]), 1)
    for k in TITLES:
        M[k] = lambda a, c, r, k=k: (len(info[a, c, r][0][k]), 1)
        M["any_" + k] = lambda a, c, r, k=k: (int(bool(info[a, c, r][0][k])), 1)
    M["untested_share"] = lambda a, c, r: (len(info[a, c, r][0]["untested"]), nreq(c, r))
    M["any_drift"] = lambda a, c, r: (int(any(info[a, c, r][0].values())), 1)
    src = lambda xs: [x for x in xs if not x.startswith(("tests/", "docs/"))]
    M["any_code_file_drift"] = lambda a, c, r: (int(bool(src(info[a, c, r][0]["undeclared"]) or src(info[a, c, r][0]["untouched"]))), 1)
    M["all_but_cr05"] = lambda a, c, r: M["all"](a, c, r) if c != "cr05" else (0, 0)
    M["files"] = lambda a, c, r: (len(info[a, c, r][2]), 1)
    for k in ("code", "tests", "docs", "plan"):
        M["lines_" + k] = lambda a, c, r, k=k: (info[a, c, r][1][k], 1)

    def total(a, c, r, key):
        x = res["noplan" if a == "noplan" else "plan", c, r][key]
        if a != "noplan":
            x += plans[c, r][key]
        if a in ("drift", "relook") and (a, c, r) in res:
            x += res[a, c, r][key]
        return x
    for key in ("run_cost_usd", "wall_s", "num_turns", "output_tokens", "input_tokens", "cache_read", "cache_write"):
        M[key] = lambda a, c, r, key=key: (total(a, c, r, key), 1)
    for a in arms:
        S["arms"][a] = {k: boot(ratio(a, f)) for k, f in M.items()}
    for x, y in (("noplan", "plan"), ("plan", "drift"), ("plan", "relook"), ("relook", "drift"), ("noplan", "drift")):
        S["diffs"][f"{y}-{x}"] = {k: boot_diff(ratio(x, f), ratio(y, f)) for k, f in M.items()}
    for a in ("plan", "drift", "relook"):
        S["arms"][a]["left_after_plan_edits"] = {k: sum(len(left[a, c, r][k]) for c, r in cells) for k in TITLES}
        S["arms"][a]["plans_edited"] = sum(info_plan(res, a, c, r) for c, r in cells)
        S["arms"][a]["clean_final"] = sum(not any(left[a, c, r].values()) for c, r in cells)
    S["second_sessions"] = {a: sum((a, c, r) in res for c, r in cells) for a in ("drift", "relook")}
    S["files_undeclared"] = {a: Counter(p for c, r in cells for p in info[a, c, r][0]["undeclared"]) for a in arms}
    S["files_untouched"] = {a: Counter(p for c, r in cells for p in info[a, c, r][0]["untouched"]) for a in arms}
    S["untested_ids"] = {a: {f"{c}-r{r}": info[a, c, r][0]["untested"] for c, r in cells if info[a, c, r][0]["untested"]} for a in arms}
    S["plan"] = dict(n=len(plans), cost=sum(p["run_cost_usd"] for p in plans.values()) / max(1, len(plans)),
                     words=sum(len(plan_path(*k).read_text().split()) for k in plans) / max(1, len(plans)),
                     touched_other=sum(bool(p["other_files"]) for p in plans.values()),
                     files=sum(len(re.findall(r"^\s*[-*] +`", plan_path(*k).read_text(), re.M)) for k in plans) / max(1, len(plans)),
                     no_new_test=sum("no new test" in x.lower() for k in plans for x in plan_path(*k).read_text().splitlines()),
                     requirements=sum(nreq(*k) for k in plans))
    S["spec_held"] = {}
    for c, r in cells if fmap else []:
        for f in L.facts(c):
            S["spec_held"].setdefault(f["kind"], Counter())[fmap[c, r][f["id"]]["label"]] += 1
    S["missed_held"] = []
    for c, r in cells if fmap else []:
        for f in held(c, r):
            flip = {a: facts(a, c, r)[f] for a in arms}
            if not all(flip.values()):
                ids = fmap[c, r][f]["ids"]
                S["missed_held"].append(dict(cr=c, rep=r, fact=f, ids=ids, flagged=bool(set(ids) & set(info["plan", c, r][0]["untested"] + info["plan", c, r][0]["unplanned"])), **flip))
    S["flips"] = {f"{a}->{b}": dict(gained=[], lost=[]) for a, b in (("noplan", "plan"), ("plan", "drift"), ("plan", "relook"))}
    for key, d in S["flips"].items():
        a, b = key.split("->")
        for c, r in cells:
            for f in facts(a, c, r):
                x, y = facts(a, c, r)[f], facts(b, c, r)[f]
                if x != y:
                    d["gained" if y else "lost"].append(f"{c}-r{r}-{f}")
    (OUT / "summary.json").write_text(json.dumps(S, indent=1))
    S["plan_edits"] = {a: sorted(f"{c}-r{r}" for c, r in cells if info_plan(res, a, c, r)) for a in ("plan", "drift", "relook")}
    S["spec_edits"] = {a: sorted(f"{c}-r{r}" for c, r in cells if f"b/changes/{c}/spec.md" in (OUT / "patches" / final[a, c, r]["patch"]).read_text())
                       for a in arms}
    S["skipped_tests"] = {a: sorted(f"{c}-r{r}" for c, r in cells if re.search(r"^\+.*pytest\.(mark\.)?skip", (OUT / "patches" / final[a, c, r]["patch"]).read_text(), re.M))
                          for a in arms}
    (OUT / "summary.json").write_text(json.dumps(S, indent=1))
    print("cells", len(cells), "second sessions", S["second_sessions"])
    print(f"{'':16s}" + "".join(f"{a:>30s}" for a in arms))
    for k in M:
        print(f"{k:16s}" + "".join(f"{v['mean']:9.3f} ({v['lo']:.3f}-{v['hi']:.3f})".rjust(30) for v in (S["arms"][a][k] for a in arms)),
              " ", "/".join(str(round(S["arms"][a][k]["hits"], 2)) for a in arms), "of", S["arms"]["plan"][k]["n"])
    for name, d in S["diffs"].items():
        print("\n" + name)
        for k, v in d.items():
            print(f"  {k:16s} {v['diff']:+.3f} ({v['lo']:+.3f} to {v['hi']:+.3f})")
    for k in ("plan", "files_undeclared", "files_untouched", "untested_ids", "spec_held", "missed_held", "flips", "plan_edits", "spec_edits", "skipped_tests"):
        print("\n" + k, json.dumps(S[k], indent=None)[:3500])
    for a in ("plan", "drift", "relook"):
        print(a, {k: S["arms"][a][k] for k in ("left_after_plan_edits", "plans_edited", "clean_final")})


def info_plan(res, a, c, r):
    """Did any session of this arm edit plan.md?"""
    name = res.get((a, c, r), res["plan", c, r])["patch"]
    return f"b/changes/{c}/plan.md" in (OUT / "patches" / name).read_text()


if __name__ == "__main__":
    main()
