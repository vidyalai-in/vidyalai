"""Part 5: every number in the article, from the logs (s05/summary.json). The unit is the change request."""
import json
import random
from collections import Counter, defaultdict

import sdlc_lab as L
import cc_run
from s05_specs import OUT, PART, rows

KINDS = ("ticket", "policy", "requester")
KIND = {cr: {f["id"]: f["kind"] for f in L.facts(cr)} for cr in L.DEV}
N = 10000


def runs(model):
    """{arm: [graded runs]}. The ticket arm is Part 1's published baseline: same prompt, app, tests and CLI version."""
    out = defaultdict(list)
    for r in L.results("s01"):
        if r["arm"] == "ticket" and model in r["model"] and not r["is_error"]:
            out["ticket"].append(r)
    for r in L.results(PART):
        if model in r["model"] and not r["is_error"]:
            out[r["arm"]].append(r)
    return out


def per_cr(rs, kind):
    d = {cr: [0, 0] for cr in L.DEV}
    for r in rs:
        for f, ok in r["grade"]["facts"].items():
            if kind in ("all", KIND[r["task"]][f]):
                d[r["task"]][0] += ok; d[r["task"]][1] += 1
    return {c: v for c, v in d.items() if v[1]}


def boot(a, b=None, seed=5):
    """Ratio of sums (or the difference of two), 95% interval from resampling change requests."""
    rng, crs = random.Random(seed), sorted(a)
    ratio = lambda d, s: sum(d[c][0] for c in s) / sum(d[c][1] for c in s)
    stat = (lambda s: ratio(a, s)) if b is None else (lambda s: ratio(a, s) - ratio(b, s))
    draws = sorted(stat([rng.choice(crs) for _ in crs]) for _ in range(N))
    return [round(x, 3) for x in (stat(crs), draws[int(.025 * N)], draws[int(.975 * N) - 1])]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def main():
    out = {}
    for model in ("haiku", "sonnet"):
        arms = runs(model)
        o = out[model] = {"share": {}, "diff": {}, "runs": {}}
        for arm, rs in arms.items():
            o["share"][arm] = {k: dict(zip(("mean", "lo", "hi"), boot(per_cr(rs, k))), hits=sum(v[0] for v in per_cr(rs, k).values()),
                                       n=sum(v[1] for v in per_cr(rs, k).values())) for k in (*KINDS, "all")}
            o["runs"][arm] = {"n": len(rs), "all_facts": sum(r["grade"]["all"] for r in rs), "old_ok": sum(r["grade"]["old_ok"] for r in rs),
                              "cost": round(mean([r["run_cost_usd"] for r in rs]), 4), "turns": round(mean([r["num_turns"] for r in rs]), 1),
                              "wall": round(mean([r["wall_s"] for r in rs])), "out_tokens": round(mean([r["output_tokens"] for r in rs])),
                              "cache_read": round(mean([r["cache_read"] for r in rs])), "cache_write": round(mean([r["cache_write"] for r in rs])),
                              "patch_lines": round(mean([sum(l[:1] == "+" and l[:3] != "+++" for l in (L.SDLC / r["part"] / "patches" / r["patch"]).read_text().splitlines()) for r in rs])),
                              "by_rep": {rep: round(sum(v[0] for v in per_cr([r for r in rs if r["rep"] == rep], "requester").values()) / 65, 3)
                                         for rep in sorted({r["rep"] for r in rs})}}
        for a, b in [("intent", "ticket"), ("spec", "ticket"), ("spec", "intent"), ("full", "spec"), ("full", "intent")]:
            if arms.get(a) and arms.get(b):
                o["diff"][f"{a} - {b}"] = {k: boot(per_cr(arms[a], k), per_cr(arms[b], k)) for k in (*KINDS, "all")}
        # cr05's tests find items by copy_id, which nothing the agent reads asks for: the same numbers without it
        less = lambda a, k: {c: v for c, v in per_cr(arms[a], k).items() if c != "cr05"}
        o["without_cr05"] = {"share": {a: {k: boot(less(a, k)) for k in KINDS} for a in arms},
                             "diff": {f"{a} - {b}": {k: boot(less(a, k), less(b, k)) for k in KINDS}
                                      for a, b in [("intent", "ticket"), ("spec", "ticket"), ("spec", "intent"), ("full", "spec")]
                                      if arms.get(a) and arms.get(b)}}

    # specs: size and cost
    sp = [r for r in rows("specs.jsonl") if r["arm"] == "spec-write" and r["ok"]]
    if sp:
        import re
        n_req = [len(re.findall(r"^### R\d+", (OUT / "specs" / f"{r['name']}.md").read_text(), re.M)) for r in sp]
        iw = [len((L.SDLC / "s04/intents" / f"checklist-{r['cr']}-r{r['rep']}.md").read_text().split()) for r in sp]
        out["specs"] = {"n": len(sp), "words": round(mean([r["words"] for r in sp])), "words_range": [min(r["words"] for r in sp), max(r["words"] for r in sp)],
                        "intent_words": round(mean(iw)), "requirements": round(mean(n_req), 1), "requirements_range": [min(n_req), max(n_req)],
                        "cost": round(mean([r["run_cost_usd"] for r in sp]), 4), "turns": round(mean([r["num_turns"] for r in sp]), 1),
                        "touched_other_files": sum(bool(r["other_files"]) for r in sp)}

    # where requester facts go: intent file (Part 4's judge) -> spec (this judge) -> code (hidden tests)
    j4 = {(r["cr"], r["rep"]): r["facts"] for r in map(json.loads, (L.SDLC / "s04/judge-sonnet.jsonl").read_text().splitlines())
          if r["cond"] == "checklist-k4"}
    j5 = {(r["cr"], r["rep"]): r["facts"] for r in rows("judge-facts.jsonl")}
    if j5:
        out["spec_labels"] = {k: dict(Counter(l for (cr, _), fs in j5.items() for f, l in fs.items() if KIND[cr][f] == k)) for k in KINDS}
        inv = [len(r["invented"]) for r in rows("judge-facts.jsonl")]
        out["invented"] = {"total": sum(inv), "specs_with": sum(x > 0 for x in inv)}
        arms = runs("haiku")
        res = {a: {(r["task"], r["rep"]): r["grade"]["facts"] for r in arms[a]} for a in ("intent", "spec")}
        flow = {}
        for k in KINDS:
            c = Counter()
            for key, fs in j5.items():
                for f, l in fs.items():
                    if KIND[key[0]][f] == k:
                        i = "in intent" if j4[key][f] == "stated" else "not in intent"
                        s = "in spec" if l == "stated" else "not in spec"
                        c[f"{i}, {s}"] += 1
                        for a in ("intent", "spec"):
                            if key in res[a]:
                                c[f"{i}, {s}: passed in {a} arm"] += res[a][key][f]
            flow[k] = dict(sorted(c.items()))
        out["flow"] = flow
    use = [json.loads(l) for l in cc_run.USAGE.read_text().splitlines()]
    use = [u for u in use if u["part"] == PART]
    out["usage"] = {f"{u}": {"runs": len(x), "usd": round(sum(cc_run.cost_of(y) for y in x), 3), "sandbox_on": sum(bool(y["sandbox_enabled"]) for y in x)}
                    for u in sorted({(y["arm"], y["model"]) for y in use}) for x in [[y for y in use if (y["arm"], y["model"]) == u]]}
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
