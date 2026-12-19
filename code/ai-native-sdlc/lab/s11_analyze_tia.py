"""Part 11, demo 1: which tests each rule would have picked for each commit, and what it would have missed. Writes tia/results.json"""
import gzip, io, json, random, re, sys, tokenize
from pathlib import Path
import s11_tia as L

AGES = [0, 10, 25, 50]
RULES = ["function", "file", "mixed", "safe"]    # mixed: import-time lines select every test that touched the file; safe: they select everything

def quiet(code):
    """Lines with nothing but a comment or white space."""
    try: return {t.start[0] for t in tokenize.generate_tokens(io.StringIO(code).readline) if t.type in (tokenize.COMMENT, tokenize.NL) and not t.line[:t.start[1]].strip()}
    except (SyntaxError, tokenize.TokenError): return set()

def picks(repo, p, c, m, known, old_only=False):
    """{rule: set of tests} for the change p -> c using map m. `known`: tests that exist at c."""
    pkg = L.REPOS[repo]["pkg"]; n = m["tests"]; everything = set(known)
    ran = {f: {fn: {n[i] for i in ids} for fn, ids in fns.items()} for f, fns in m["files"].items()}
    out = {r: set() for r in RULES + ["edited"]}; why = {}
    new = everything - {r[0] for r in m["results"]}                         # not in the map yet: always run
    if not old_only:
        for r in RULES: out[r] |= new
    for path in L.git(repo, "diff", "--name-only", "--no-renames", p, c).split("\n")[:-1]:
        if path.startswith("tests/") and Path(path).name.startswith("test_"):
            if not old_only:
                for r in out: out[r] |= {t for t in everything if t.split("::")[0] == path}
        elif path.startswith("tests/") or (L.CONFIG.match(path)):             # fixtures, data, build settings: run everything
            for r in RULES: out[r] |= everything
            why["config"] = 1
        elif path.startswith(pkg + "/") and path.endswith(".py"):
            a, b = L.show(repo, p, path) or "", L.show(repo, c, path) or ""
            try:
                if L.ast.dump(L.ast.parse(a)) == L.ast.dump(L.ast.parse(b)): continue     # only comments or layout changed
            except SyntaxError: pass
            old, newl = L.added_lines(repo, p, c, path); fa, fb = L.functions(a), L.functions(b)
            qa, qb = quiet(a), quiet(b)
            changed = {fa.get(i, "<import>") for i in old - qa} | {fb.get(i, "<import>") for i in newl - qb}
            by = ran.get(path, {}); touched = set().union(*by.values()) if by else set()
            inner = set().union(*[by.get(f, set()) for f in changed - {"<import>"}])
            out["file"] |= touched; out["function"] |= inner; out["safe"] |= inner
            out["mixed"] |= inner | (touched if "<import>" in changed else set())
            names = set(L.functions(L.show(repo, m["commit"], path) or "").values())
            if "<import>" in changed or not by or changed - names: out["safe"] |= everything; why["import"] = 1
        elif path.startswith(pkg + "/"):                                      # a data file inside the package
            for r in RULES: out[r] |= everything
    return {r: out[r] & everything for r in out}, why

def boot(steps, fn, k=4000, seed=1):
    rng = random.Random(seed); v = sorted(fn([rng.choice(steps) for _ in steps]) for _ in range(k))
    return [v[int(k * .025)], v[int(k * .975)]]

def wilson(x, n, z=1.96):
    if not n: return [0, 1]
    p = x / n; d = 1 + z * z / n; m = (p + z * z / 2 / n) / d; h = z * ((p * (1 - p) / n + z * z / 4 / n / n) ** .5) / d
    return [round(max(0, m - h), 4), round(min(1, m + h), 4)]

def main():
    res = {}
    for repo in L.REPOS:
        cs = L.commits(repo); faults = {}
        for l in (L.W / f"faults-{repo}.jsonl").read_text().splitlines():
            f = json.loads(l); faults.setdefault(f["commit"], []).append(f)
        cache = {}
        def mp(c):
            k = L.tree_key(repo, c)
            if not (L.W / "maps" / repo / f"{k}.json.gz").exists(): return None
            if k not in cache:
                if len(cache) > 60: cache.pop(next(iter(cache)))
                with gzip.open(L.W / "maps" / repo / f"{k}.json.gz", "rt") as h: cache[k] = json.load(h)
            return cache[k]
        steps, n0 = [], len(cs) - L.N
        for i in range(n0, len(cs)):
            p, c = cs[i - 1], cs[i]; now = mp(c)
            secs = {r[0]: r[2] for r in now["results2"] if not r[0].startswith("COLLECT")}; known = set(secs); total = sum(secs.values())
            was = {r[0] for r in mp(p)["results2"] if r[1] == "passed"}
            s = dict(commit=c[:8], tests=len(known), seconds=total, same_tree=L.tree_key(repo, p) == L.tree_key(repo, c), really_failing=sorted(t for t in was & known if {r[0]: r[1] for r in now["results2"]}[t] == "failed" and {r[0]: r[1] for r in now["results"]}[t] == "failed"), rules={}, faults=[])
            for age in AGES:
                m = mp(cs[i - 1 - age]) if i - 1 - age >= 0 else None
                if m is None: continue
                sel, why = picks(repo, p, c, m, known)
                if age == 0: only_old, _ = picks(repo, p, c, m, known, True)
                for r in sel:
                    s["rules"][f"{r}@{age}"] = dict(n=len(sel[r]), sec=round(sum(secs[t] for t in sel[r]), 3), full=len(sel[r]) == len(known))
                for f in faults.get(c, []):
                    if not f["fail"]: continue
                    e = next((x for x in s["faults"] if x["id"] == f["id"]), None)
                    if not e: s["faults"].append(e := dict(id=f["id"], func=f["func"], kind=f["kind"], path=f["path"], line=f["line"], old=f["old"][:60], new=f["new"][:60], fails=len(f["fail"]), caught={}))
                    for r in sel: e["caught"][f"{r}@{age}"] = len(set(f["fail"]) & sel[r])
                    if age == 0:                                         # the same fault with every test edit of the commit ignored
                        old = {r[0] for r in m["results"]} & known; e["old_fails"] = len(set(f["fail"]) & old)
                        e["old_caught"] = {r: len(set(f["fail"]) & old & only_old[r]) for r in RULES}
                if age == 0: s["why"] = sorted(why)
            steps.append(s)
        allf = [f for fs in faults.values() for f in fs]; seen = [f for s in steps for f in s["faults"]]
        out = dict(steps=len(steps), dates=[L.git(repo, "log", "-1", "--format=%cs", cs[n0]).strip(), L.git(repo, "log", "-1", "--format=%cs", cs[-1]).strip()],
                   identical_tree=sum(s["same_tree"] for s in steps), tests_last=steps[-1]["tests"], tests_first=steps[0]["tests"], faults_made=len(allf), faults_caught_by_full=len(seen),
                   import_faults=sum(f["func"] == "<import>" for f in allf), timed_out=sum(f["timed_out"] for f in allf),
                   real_failures=[(s["commit"], len(s["really_failing"])) for s in steps if s["really_failing"]], rules={})
        for key in steps[0]["rules"]:
            T = lambda ss, k="n": sum(s["rules"][key][k] for s in ss if key in s["rules"])
            skip = lambda ss: 1 - T(ss) / sum(s["tests"] for s in ss); skipt = lambda ss: 1 - T(ss, "sec") / sum(s["seconds"] for s in ss)
            miss = [f for f in seen if f["caught"].get(key) == 0]; nt = sum(f["fails"] for f in seen); ct = sum(f["caught"][key] for f in seen)
            fs = [s for s in steps if s["faults"]]; mr = lambda ss: sum(f["caught"][key] == 0 for s in ss for f in s["faults"]) / max(1, sum(len(s["faults"]) for s in ss))
            out["rules"][key] = dict(skipped_tests=round(skip(steps), 4), skipped_tests_ci=[round(x, 4) for x in boot(steps, skip)], skipped_time=round(skipt(steps), 4), skipped_time_ci=[round(x, 4) for x in boot(steps, skipt)],
                full_runs=sum(s["rules"][key]["full"] for s in steps), nothing=sum(s["rules"][key]["n"] == 0 for s in steps),
                missed_faults=len(miss), missed_ci_wilson=wilson(len(miss), len(seen)), missed_ci_commits=[round(x, 4) for x in boot(fs, mr)], failing_tests=nt, failing_tests_not_run=nt - ct, missed=[{k: f[k] for k in ("id", "func", "kind", "path", "line", "old", "new", "fails")} for f in miss])
        was = [f for f in seen if f["old_fails"]]
        out["old_tests_only"] = dict(faults=len(was), missed={r: sum(f["old_caught"][r] == 0 for f in was) for r in RULES}, failing=sum(f["old_fails"] for f in was), not_run={r: sum(f["old_fails"] - f["old_caught"][r] for f in was) for r in RULES},
                                     list={r: [{k: f[k] for k in ("id", "func", "kind", "path", "line", "old", "new", "old_fails")} for f in was if not f["old_caught"][r]] for r in RULES})
        out["collect_errors"] = [(c[:8], [r[0] for r in mp(c)["results2"] if r[0].startswith("COLLECT") and r[1] == "failed"]) for c in cs[n0:] if any(r[0].startswith("COLLECT") for r in mp(c)["results2"])]
        out["detail"] = steps; res[repo] = out
        print(repo, {k: v for k, v in out.items() if k not in ("detail", "rules", "old_tests_only")})
        for k, v in out["rules"].items(): print("  ", k, {a: b for a, b in v.items() if a != "missed"})
        print("  old tests only", {k: v for k, v in out["old_tests_only"].items() if k != "list"})
        for r in RULES: print("    missed by", r); [print("       ", m) for m in out["old_tests_only"]["list"][r]]
        for k in ("file@0", "safe@0", "function@0", "function@50"):
            print("  missed by", k); [print("     ", m) for m in out["rules"][k]["missed"]] if k in out["rules"] else None
    (L.W / "results.json").write_text(json.dumps(res))
if __name__ == "__main__": main()
