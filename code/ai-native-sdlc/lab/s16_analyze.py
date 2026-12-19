"""Part 16: every number in the article's demo. python s16_analyze.py  -> s16/summary.json and a printout"""
import itertools
import json
import random
import sys

import s16_loop as X
import sdlc_lab as L
import cc_run

ARMS = ["oneshot", "intent", "intent-review", "full-build", "full"]
PAIRS = [("intent", "oneshot"), ("full", "intent"), ("intent-review", "intent"), ("full-build", "intent"), ("full", "full-build"), ("full", "intent-review")]
KINDS = ["ticket", "requester", "policy"]
CRS = L.HELD
mean = lambda v: sum(v) / len(v) if v else float("nan")


def boot(per, f=mean, n=10000):
    """95% interval from resampling the requests. per: one value (or tuple) per request."""
    rng = random.Random(16)
    s = sorted(f([per[rng.randrange(len(per))] for _ in per]) for _ in range(n))
    return s[int(.025 * n)], s[int(.975 * n)]


share = lambda v: sum(k for k, _ in v) / sum(n for _, n in v)
res = {(r["arm"], r["task"], r["rep"], r["model"]): r for r in X.rows("results.jsonl")}
ses = {}
for s in X.rows("sessions.jsonl"):                       # the last successful session of a step counts; failed ones are listed apart
    if not s["is_error"]:
        ses[s["step"], s["task"], s["rep"], s["model"]] = s
iv = {(r["cr"], r["rep"]): r for r in X.rows("interviews.jsonl") if r["arm"] == "checklist"}
usage = [json.loads(x) for x in cc_run.USAGE.read_text().splitlines()]
usage = [u for u in usage if u["part"] == X.PART and not (u["arm"] or "").endswith("-pilot")]


def asked_share(arm, cr, rep):
    """This request's share of the simulated requester's runs, which answer several requests at once."""
    return sum(cc_run.cost_of(u) / len(u["task"].split("+")) for u in usage if u["arm"] == arm and u["rep"] == rep and cr in u["task"].split("+"))


def cost(arm, cr, rep, model):
    """(list price, agent seconds without the interview)"""
    intent = (iv[cr, rep]["run_cost_usd"] or 0) + asked_share("requester-checklist", cr, rep)
    spec = asked_share(f"requester-spec-{model}", cr, rep)
    steps = {"oneshot": ["oneshot"], "intent": ["intent-build"], "intent-review": ["intent-build", "intent-review-review", "intent-review-fix"],
             "full-build": ["spec-write", "plan-write", "full-build"], "full": ["spec-write", "plan-write", "full-build", "full-review", "full-fix"]}[arm]
    got = [ses[s, cr, rep, model] for s in steps if (s, cr, rep, model) in ses]
    return (sum(g["run_cost_usd"] for g in got) + (intent if arm != "oneshot" else 0) + (spec if arm.startswith("full") else 0),
            sum(g["wall_s"] for g in got))


def words(text):
    return len(text.split())


def load(arm, cr, rep, model):
    """What people are asked for: questions, files to accept, words to read, changed lines."""
    q = len([1 for x in X.rows("qa.jsonl") if (x["cr"], x["rep"]) == (cr, rep)]) if arm != "oneshot" else 0
    w, files = 0, 0
    if arm != "oneshot":
        w, files = words(X.intent(cr, rep)), 1
    if arm.startswith("full"):
        q += len([1 for x in X.rows("spec-qa.jsonl") if (x["cr"], x["rep"], x["model"]) == (cr, rep, model)])
        w += words(X.spec_path(cr, rep, model).read_text()) + words(X.plan_path(cr, rep, model).read_text())
        files = 3
    r = res[arm, cr, rep, model]
    return dict(questions=q, files=files, words=w, diff=r["diff"], app=r["app"])


out = {}
for model, reps in (("haiku", (0, 1, 2)), ("sonnet", (0,))):
    cells = {a: [(c, r) for c in CRS for r in reps if (a, c, r, model) in res] for a in ARMS}
    if not cells["oneshot"]:
        continue
    o = out[model] = {"arms": {}, "pairs": {}}
    per = {}                                              # facts passed per change, averaged over the repeats of one request
    print(f"\n== {model} ==")
    for a in ARMS:
        if not cells[a]:
            continue
        g = {k: res[a, *k, model]["grade"] for k in cells[a]}
        per[a] = {c: mean([g[k]["passed"] for k in g if k[0] == c]) for c in CRS}
        d = o["arms"][a] = dict(runs=len(g), per_request=per[a], facts_per_change=mean(list(per[a].values())))
        for kind in (*KINDS, "all"):
            f = lambda x: (x["passed"], x["total"]) if kind == "all" else x["kinds"][kind]
            v = [tuple(map(sum, zip(*[f(g[k]) for k in g if k[0] == c]))) for c in CRS]
            d[kind] = dict(k=sum(x for x, _ in v), n=sum(n for _, n in v), share=share(v), ci=boot(v, share), per_request=dict(zip(CRS, v)))
        d["all_passed"], d["old_ok"] = sum(x["all"] for x in g.values()), sum(x["old_ok"] for x in g.values())
        c = {k: cost(a, *k, model) for k in g}
        by = [mean([c[k][0] for k in g if k[0] == r]) for r in CRS]
        d["usd"], d["usd_ci"], d["agent_s"] = mean(by), boot(by), mean([x[1] for x in c.values()])
        ld = [load(a, *k, model) for k in g]
        d["load"] = {m: mean([x[m] for x in ld]) for m in ld[0]}
        print(f"{a:14s} runs {d['runs']:2d} facts/change {d['facts_per_change']:.2f} " + " ".join(
            f"{k} {d[k]['k']}/{d[k]['n']}={d[k]['share']:.0%} ({d[k]['ci'][0]:.0%}-{d[k]['ci'][1]:.0%})" for k in (*KINDS, "all")))
        print(f"{'':14s} every fact {d['all_passed']}/{d['runs']} old tests {d['old_ok']}/{d['runs']} ${d['usd']:.4f} ({d['usd_ci'][0]:.4f}-{d['usd_ci'][1]:.4f})"
              f" agent {d['agent_s']:.0f}s load { {k: round(v, 1) for k, v in d['load'].items()} } per request { {k: round(v, 2) for k, v in per[a].items()} }")
    for b, a in PAIRS:
        if b not in per or a not in per:
            continue
        both = {c: [r for r in reps if (a, c, r, model) in res and (b, c, r, model) in res] for c in CRS}
        diff = [mean([res[b, c, r, model]["grade"]["passed"] - res[a, c, r, model]["grade"]["passed"] for r in both[c]]) for c in CRS]
        m = mean(diff)
        signs = [mean([x * s for x, s in zip(diff, ss)]) for ss in itertools.product((1, -1), repeat=4)]
        p = sum(abs(x) >= abs(m) - 1e-9 for x in signs) / len(signs)
        verdict = ("WORTH IT" if m >= 1 and sum(x > 0 for x in diff) >= 3 and min(diff) >= -.5 else
                   "NOTHING MEASURABLE" if abs(m) <= .5 else "CAN'T SAY")
        gained = [(c, r, f) for c in CRS for r in both[c] for f, ok in res[b, c, r, model]["grade"]["facts"].items() if ok and not res[a, c, r, model]["grade"]["facts"][f]]
        lost = [(c, r, f) for c in CRS for r in both[c] for f, ok in res[a, c, r, model]["grade"]["facts"].items() if ok and not res[b, c, r, model]["grade"]["facts"][f]]
        du = mean([mean([cost(b, c, r, model)[0] - cost(a, c, r, model)[0] for r in both[c]]) for c in CRS])
        o["pairs"][f"{b} - {a}"] = dict(diff=m, ci=boot(diff), per_request=dict(zip(CRS, diff)), p=p, verdict=verdict, usd=du,
                                        gained=gained, lost=lost, usd_per_fact=du / m if m > 0 else None)
        ci = boot(diff)
        print(f"{b} - {a}: {m:+.2f} facts ({ci[0]:+.2f} to {ci[1]:+.2f}) per request {[round(x, 2) for x in diff]} p={p} ${du:+.4f} {verdict} gained {len(gained)} lost {len(lost)}")
        print("   gained", gained, "\n   lost", lost)

print("\n== reviews ==")
rev = {}
for r in X.rows("reviews.jsonl"):
    v = rev.setdefault(f"{r['arm']} {r['model']}", dict(runs=0, important=0, nit=0, question=0, with_important=0, red_verify=0, red_plan=0, denied=0, changed=0))
    lv = [f["level"] for f in r["review"]["findings"]]
    v["runs"] += 1; v["with_important"] += "important" in lv; v["denied"] += r["denied"]; v["changed"] += not r["unchanged"]
    for k in ("important", "nit", "question"):
        v[k] += lv.count(k)
    v["red_verify"] += r["checks"]["verify"]["code"] != 0
    v["red_plan"] += r["checks"].get("plan", {"code": 0})["code"] != 0
for k, v in rev.items():
    print(k, v, "fix rounds", sum(f"{x['arm']} {x['model']}" == k for x in X.rows("fixes.jsonl")))
out["reviews"] = rev

j = {(x["cr"], x["cond"]): x for x in X.rows("judge-haiku.jsonl")}
if j:
    kind = {(c, f["id"]): f["kind"] for c in CRS for f in L.facts(c)}
    told = {}
    for q in X.rows("spec-qa.jsonl"):
        told.setdefault((q["cr"], q["rep"], q["model"]), set()).update(q["facts"])
    t = dict(requester=0, stated=0, answered_later=0, stated_passed_intent=0, stated_passed_full=0, later_passed_full=0, nowhere=0, nowhere_passed_full=0, later=[], nowhere_list=[])
    for c in CRS:
        for r in (0, 1, 2):
            for f, lab in j[c, f"r{r}"]["facts"].items():
                if kind[c, f] != "requester":
                    continue
                t["requester"] += 1
                inb, fu = (res[a, c, r, "haiku"]["grade"]["facts"][f] for a in ("intent", "full"))
                if lab == "stated":
                    t["stated"] += 1; t["stated_passed_intent"] += inb; t["stated_passed_full"] += fu
                elif f in told.get((c, r, "haiku"), set()):
                    t["answered_later"] += 1; t["later_passed_full"] += fu; t["later"].append((c, r, f, lab, inb, fu))
                else:
                    t["nowhere"] += 1; t["nowhere_passed_full"] += fu; t["nowhere_list"].append((c, r, f, lab, inb, fu))
    out["facts_trail"] = t
    print("\n== where the requester facts were ==\n", json.dumps(t))
sq = X.rows("spec-qa.jsonl")
out["spec_questions"] = {m: dict(asked=sum(q["model"] == m for q in sq), dont_know=sum(q["model"] == m and "don't know" in q["answer"].lower() for q in sq)) for m in ("haiku", "sonnet")}
out["interview"] = dict(questions=mean([len([1 for x in X.rows("qa.jsonl") if (x["cr"], x["rep"]) == k]) for k in iv]), rounds=mean([r["rounds"] for r in iv.values()]))
out["runs"] = {m: len([u for u in usage if m in u["model"]]) for m in ("haiku", "sonnet")}
out["list_price_all"] = sum(cc_run.cost_of(u) for u in usage)
out["denied"] = sum(u["permission_denials"] or 0 for u in usage)
print(out["spec_questions"], out["interview"], out["runs"], f"${out['list_price_all']:.2f}")
(X.OUT / "summary.json").write_text(json.dumps(out, indent=1))
