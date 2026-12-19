"""Score the three classifiers. Reads s09/pop.json, rules.json, sample.json, model.jsonl; writes s09/results.json (aggregates only)."""
import collections, json, pathlib, random
S = pathlib.Path(__file__).resolve().parents[1] / "s09"; J = lambda f: json.loads((S / f).read_text())
pop, rules, smp = J("pop.json"), J("rules.json"), J("sample.json"); rnd = random.Random(20261219); O = ("low", "medium", "high")
def wilson(k, n, z=1.96):
    p = k / n; c = (p + z*z/(2*n)) / (1 + z*z/n); h = z * ((p*(1-p)/n + z*z/(4*n*n))**.5) / (1 + z*z/n); return dict(k=k, n=n, share=round(p, 4), lo=round(max(0, c-h), 4), hi=round(c+h, 4))
rows = [json.loads(l) for l in (S.parent / "s09_raw/model.jsonl").read_text().splitlines()]
M = {a: {} for a in ("main", "repeat")}
for r in rows:
    if r["arm"] in M and (r["out"] or r["k"] not in M[r["arm"]]): M[r["arm"]][r["k"]] = r["out"]["tier"] if r["out"] else "none"
m = M["main"]; rl = {k: v[0] for k, v in rules.items()}; strict = {k: O[max(O.index(rl.get(k, "medium")), O.index(v) if v in O else 2)] for k, v in m.items()}
bad, oth = smp["bad"], smp["others"]; N = collections.Counter((v["repo"], v["bad"]) for v in pop.values()); REPOS = ("core", "uv", "pandas", "sqlglot")
out = dict(population={r: dict(others=N[r, False], bad=N[r, True]) for r in REPOS}, n=len(pop), bad=len(bad), reverted=sum(v["reverted"] for v in pop.values()), base_rate=wilson(sum(v["bad"] for v in pop.values()), len(pop)))
out["rules_population"] = {lab: {t: wilson(sum(rl[k] == t for k in ks), len(ks)) for t in O} for lab, ks in (("all", list(rl)), ("others", [k for k in rl if not pop[k]["bad"]]), ("bad", [k for k in rl if pop[k]["bad"]]), ("reverted", [k for k in rl if pop[k]["reverted"]]))}
def weighted(T, tier="low", B=4000):
    """Share of the other pull requests in the tier, each repo weighted to its size in the population; stratified bootstrap."""
    g = {r: [T[k] == tier for k in oth if pop[k]["repo"] == r] for r in REPOS}; w = {r: N[r, False] / sum(N[q, False] for q in REPOS) for r in REPOS}
    f = lambda pick: sum(w[r] * sum(pick(g[r])) / len(g[r]) for r in REPOS); d = sorted(f(lambda x: rnd.choices(x, k=len(x))) for _ in range(B)); return dict(share=round(f(lambda x: x), 4), lo=round(d[int(.025*B)], 4), hi=round(d[int(.975*B)], 4))
for name, T in (("rules", {k: rl.get(k, "medium") for k in bad + oth}), ("haiku", m), ("strict", strict)):
    out[name] = dict(others_weighted={t: weighted(T, t) for t in O}, others_raw={t: wilson(sum(T[k] == t for k in oth), len(oth)) for t in O}, bad={t: wilson(sum(T[k] == t for k in bad), len(bad)) for t in O},
        reverted={t: wilson(sum(T[k] == t for k in bad if pop[k]["reverted"]), out["reverted"]) for t in O}, low_bad=[k for k in bad if T[k] == "low"], by_repo_low={f"{r}/{'bad' if b else 'other'}": [sum(T[k] == "low" for k in ks), len(ks)] for r in REPOS for b, g in ((1, bad), (0, oth)) for ks in [[k for k in g if pop[k]["repo"] == r]]})
def gap(T, whole=False, B=10000):
    """95% interval for (share of others called low) minus (share of bad ones called low). whole: the others are the full population."""
    g = {r: [T[k] == "low" for k in oth if pop[k]["repo"] == r] for r in REPOS}; w = {r: N[r, False] / sum(N[q, False] for q in REPOS) for r in REPOS}; b = [T[k] == "low" for k in bad]; p = out["rules_population"]["others"]["low"]
    d = sorted((rnd.gauss(p["share"], (p["hi"] - p["lo"]) / 3.92) if whole else sum(w[r] * sum(rnd.choices(g[r], k=len(g[r]))) / len(g[r]) for r in REPOS)) - sum(rnd.choices(b, k=len(b))) / len(b) for _ in range(B)); return [round(d[int(.025*B)], 3), round(d[int(.975*B)], 3)]
out["gap"] = dict(rules=gap({k: rl.get(k, "medium") for k in bad}|{k: rl.get(k, "medium") for k in oth}, True), haiku=gap(m), strict=gap(strict))
rep = [(m[k], M["repeat"][k]) for k in smp["repeat"] if k in M["repeat"]]
if rep: out["repeat"] = dict(same_tier=wilson(sum(a == b for a, b in rep), len(rep)), same_low=wilson(sum((a == "low") == (b == "low") for a, b in rep), len(rep)), changes=collections.Counter(f"{a}->{b}" for a, b in rep if a != b), bad_changed=[k for k in smp["repeat"] if pop[k]["bad"] and m[k] != M["repeat"].get(k)])
out["table"] = {g: {f"rules {a}, haiku {b}": sum(rl.get(k, "medium") == a and m[k] == b for k in ks) for a in O for b in (*O, "none")} for g, ks in (("bad", bad), ("others", oth))}
u = [r for r in rows]; out["runs"] = dict(n=len(u), failed=sum(not r["out"] for r in u), cost=round(sum(r["run_cost_usd"] or 0 for r in u), 4), median_s=sorted(r["wall_s"] for r in u)[len(u)//2], tokens={k: sum(r[k] or 0 for r in u) for k in ("input_tokens", "cache_read", "cache_write", "output_tokens")}, versions=sorted({r["cc_version"] for r in u}), sandbox=sorted({str(r["sandbox_enabled"]) for r in u}))
inp = {k: J(f"../s09_raw/inputs/{k.replace('/', '-')}.json") for k in bad + oth}; out["inputs"] = dict(diff_cut=sum(len(d["diff"]) > 24000 for d in inp.values()), body_cut=sum(len(d["body"]) > 6000 for d in inp.values()), files_cut=sum(d["n"] > 150 for d in inp.values()), with_lines_removed=sum(d["lines_removed"] > 0 for d in inp.values()))
(S / "results.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
(S / "tiers.json").write_text(json.dumps({k: dict(bad=pop[k]["bad"], reverted=pop[k]["reverted"], rules=rl.get(k), haiku=m[k], haiku_again=M["repeat"].get(k), both=strict[k]) for k in bad + oth}, indent=0))
