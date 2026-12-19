"""Part 11, demo 1: wall-clock time of a full run, a picked run ("safe" rule) and a map-building run, one at a time, on 20 random commits a repo.
Also reruns picked sets under a seeded fault: does a failing test fail the same way without its neighbours? Writes tia/timing.json"""
import json, random, statistics, sys
import s11_tia as L, s11_analyze_tia as A
out = {}
for repo in L.REPOS:
    cs = L.commits(repo); rng = random.Random(5); d = L.W / "wt" / f"{repo}-0"; rows = []
    for i in sorted(rng.sample(range(len(cs) - L.N, len(cs)), 20)):
        p, c = cs[i - 1], cs[i]; m, now = L.load_map(repo, p, {}), L.load_map(repo, c, {})
        known = {r[0] for r in now["results2"] if not r[0].startswith("COLLECT")}; sel = A.picks(repo, p, c, m, known)[0]["safe"]
        L.checkout(d, c); L.run_tests(repo, d)                             # warm the file cache once
        full = [L.run_tests(repo, d)[1] for _ in range(3)]
        part = [0.0] if not sel else [L.run_tests(repo, d, only=sorted(sel) if len(sel) < len(known) else None)[1] for _ in range(3)]
        cov = L.run_tests(repo, d, cov=True)[1]
        rows.append(dict(commit=c[:8], tests=len(known), picked=len(sel), full=statistics.median(full), part=statistics.median(part), cov=cov)); print(repo, rows[-1], flush=True)
    faults = [json.loads(l) for l in (L.W / f"faults-{repo}.jsonl").read_text().splitlines()]; same = []
    for f in rng.sample([f for f in faults if f["fail"]], 25):
        i = cs.index(f["commit"]); now = L.load_map(repo, f["commit"], {}); known = {r[0] for r in now["results2"] if not r[0].startswith("COLLECT")}
        sel = A.picks(repo, cs[i - 1], f["commit"], L.load_map(repo, cs[i - 1], {}), known)[0]["function"]
        if not sel: continue
        L.checkout(d, f["commit"]); L.apply_fault(d, f); rows2, _ = L.run_tests(repo, d, only=sorted(sel))
        got = set(L.failing(rows2, L.baseline(now) & sel)); want = set(f["fail"]) & sel; same.append(dict(id=f["id"], want=len(want), got=len(got), same=got == want))
    s = lambda k: sum(r[k] for r in rows)
    out[repo] = dict(rows=rows, total_full=s("full"), total_part=s("part"), saved=1 - s("part") / s("full"), map_overhead=s("cov") / s("full"), subset_check=same)
    print(repo, "full", round(s("full"), 1), "picked", round(s("part"), 1), "saved", round(out[repo]["saved"], 3), "map run x", round(out[repo]["map_overhead"], 2), "subset same", sum(x["same"] for x in same), "of", len(same), [x for x in same if not x["same"]], flush=True)
(L.W / "timing.json").write_text(json.dumps(out, indent=1))
