import os
import json, re, sys, collections
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import mathsearch as M
pat = re.compile(r"\[\s*\d+(?:\s*,\s*\d+){7,}\s*\]")
def sidon_lists(code):
    out = []
    for l in pat.findall(code or ""):
        xs = [int(x) for x in re.findall(r"\d+", l)]
        if len(set(xs)) == len(xs) and M.is_sidon(xs) and not all(M.isprime(x) for x in xs if x > 1):
            out.append(len(xs))
    return out
res = {}
for arm in ("haiku_off", "haiku_think"):
    rows = [json.loads(l) for l in open(f"runs/search_{arm}.jsonl")]
    hc = [r for r in rows if sidon_lists(r["code"])]
    sizes = collections.Counter(max(sidon_lists(r["code"])) for r in hc)
    # per seed best size per n, using only programs WITHOUT a hard-coded Sidon list
    per = []
    for s in range(20):
        b = {n: max([r["res"][n]["size"] for r in rows if r["seed"] == s and r["res"][n]["valid"] and not sidon_lists(r["code"])] + [0]) for n in ("50", "100", "200", "400")}
        per.append(b)
    hit = {n: sum(b[n] == M.KNOWN[int(n)] for b in per) for n in ("50", "100", "200", "400")}
    seeds_hc = len({r["seed"] for r in hc})
    first_round = min([r["round"] for r in hc] or [0])
    res[arm] = dict(programs_with_hardcoded_ruler=len(hc), seeds=seeds_hc, max_list_sizes=dict(sizes), first_round=first_round,
                    seeds_at_opt_without_hardcoding=hit)
    print(arm, res[arm])
json.dump(res, open("hardcode.json", "w"), indent=1)
