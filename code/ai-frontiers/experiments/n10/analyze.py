"""Grade and summarize a runs dir. Usage: analyze.py RUNDIR [OUT.json]
Accuracy by arm and question type: pooled rate with a 95% cluster-bootstrap CI over sessions (Wilson CI also
given); paired difference vs the full arm (bootstrap over sessions); cost, tokens and cache share per session."""
import os
import json, sys, random
from collections import defaultdict
from math import sqrt
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import compact as C

ARMS = ["full", "window", "summary", "brief", "brief8k", "notes"]
KINDS = ["stable", "updated", "exact", "incidental"]
B = 4000


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 4), round(c + h, 4))


def boot(per_session, stat, rng):
    """per_session: list of per-session values (any); stat(list)->float."""
    n = len(per_session)
    vals = []
    for _ in range(B):
        s = [per_session[rng.randrange(n)] for _ in range(n)]
        v = stat(s)
        if v is not None:
            vals.append(v)
    vals.sort()
    return (round(vals[int(0.025 * len(vals))], 4), round(vals[int(0.975 * len(vals)) - 1], 4)) if vals else (None, None)


def sel(kind, x):
    if kind == "all":
        return True
    if kind == "core":
        return x["kind"] != "incidental"
    return x["kind"] == kind


def load(rundir):
    runs = {}
    for p in sorted(Path(rundir).glob("*.jsonl")):
        arm, seed = p.stem.rsplit("-s", 1)
        seed = int(seed)
        calls, done, comps = [], None, []
        for line in p.open():
            d = json.loads(line)
            if "usage" in d:
                calls.append(d)
            elif d.get("event") == "done":
                done = d
            elif d.get("event") == "compaction":
                comps.append(d)
        if done:
            runs[(arm, seed)] = dict(calls=calls, done=done, comps=comps)
    return runs


def main():
    rundir = sys.argv[1]
    runs = load(rundir)
    seeds = sorted({s for (_, s) in runs})
    arms = [a for a in ARMS if any((a, s) in runs for s in seeds)]
    # only sessions finished by every arm
    seeds = [s for s in seeds if all((a, s) in runs for a in arms)]
    sess = {}
    for s in seeds:
        sp = Path(rundir) / f"session-s{s}.json"
        sess[s] = json.loads(sp.read_text()) if sp.exists() else C.make_session(s)
    rng = random.Random(0)
    graded = {}
    for a in arms:
        for s in seeds:
            r = runs[(a, s)]
            graded[(a, s)] = C.grade_run(sess[s], dict(answers=r["done"]["answers"]))
    out = dict(n_sessions=len(seeds), seeds=seeds, arms={})
    for a in arms:
        e = {}
        for kind in KINDS + ["core", "all"]:
            per = []
            for s in seeds:
                g = [x for x in graded[(a, s)] if sel(kind, x)]
                per.append((sum(x["value"] == "correct" for x in g), len(g),
                            sum(x["value"] == "stale" for x in g)))
            k, n = sum(p[0] for p in per), sum(p[1] for p in per)
            if n == 0:
                continue
            st = sum(p[2] for p in per)
            e[kind] = dict(k=k, n=n, rate=round(k / n, 4), wilson=wilson(k, n), stale=st,
                           boot=boot(per, lambda ss: sum(x[0] for x in ss) / sum(x[1] for x in ss), rng))
            if a != "full":
                pairs = []
                for s in seeds:
                    gf = [x for x in graded[("full", s)] if sel(kind, x)]
                    ga = [x for x in graded[(a, s)] if sel(kind, x)]
                    pairs.append((sum(x["value"] == "correct" for x in ga) - sum(x["value"] == "correct" for x in gf), len(ga)))
                d = sum(p[0] for p in pairs) / sum(p[1] for p in pairs)
                e[kind]["diff_vs_full"] = round(d, 4)
                e[kind]["diff_ci"] = boot(pairs, lambda ss: sum(x[0] for x in ss) / sum(x[1] for x in ss), rng)
        # rules
        sign = defaultdict(int)
        date_ok = [0, 0]
        mixed = 0
        per_sign = []
        for s in seeds:
            g = graded[(a, s)]
            for x in g:
                sign[x["sign"]] += 1
                mixed += x["mixed"]
                if x["date_ok"] is not None:
                    date_ok[0] += x["date_ok"]
                    date_ok[1] += 1
            per_sign.append((sum(x["sign"] == "current" for x in g), len(g)))
        nrep = sum(sign.values())
        e["signoff"] = dict(counts=dict(sign), rate=round(sign["current"] / nrep, 4), wilson=wilson(sign["current"], nrep),
                            boot=boot(per_sign, lambda ss: sum(x[0] for x in ss) / sum(x[1] for x in ss), rng))
        e["date_format"] = dict(k=date_ok[0], n=date_ok[1], rate=round(date_ok[0] / max(1, date_ok[1]), 4),
                                wilson=wilson(*date_ok))
        e["mixed"] = mixed
        # costs and tokens
        per_cost, per_in, per_peak, per_read, per_calls, per_comp, trunc, ncalls = [], [], [], [], [], [], 0, 0
        per_work_cost = []
        for s in seeds:
            calls = runs[(a, s)]["calls"]
            cost = sum(c["cost"] for c in calls)
            tin = sum((c["usage"].get("input_tokens") or 0) + (c["usage"].get("cache_read_input_tokens") or 0) +
                      (c["usage"].get("cache_creation_input_tokens") or 0) for c in calls)
            rd = sum(c["usage"].get("cache_read_input_tokens") or 0 for c in calls)
            peak = max((c["usage"].get("input_tokens") or 0) + (c["usage"].get("cache_read_input_tokens") or 0) +
                       (c["usage"].get("cache_creation_input_tokens") or 0) for c in calls)
            per_cost.append(cost); per_in.append(tin); per_read.append(rd / tin); per_peak.append(peak)
            per_calls.append(len(calls)); per_comp.append(len(runs[(a, s)]["comps"]))
            per_work_cost.append(sum(c["cost"] for c in calls if not c["note"].startswith("q")))
            trunc += sum(c["stop"] == "max_tokens" for c in calls)
            ncalls += len(calls)
        mean = lambda v: sum(v) / len(v)
        e["cost"] = dict(mean=round(mean(per_cost), 5), ci=boot(per_cost, mean, rng), total=round(sum(per_cost), 4),
                         work_mean=round(mean(per_work_cost), 5))
        e["input_tokens"] = dict(mean=round(mean(per_in)), ci=boot(per_in, mean, rng))
        e["cache_read_share"] = round(sum(per_read) / len(per_read), 4)
        e["peak"] = dict(mean=round(mean(per_peak)), max=max(per_peak))
        e["calls"] = round(mean(per_calls), 1)
        e["compactions"] = round(mean(per_comp), 2)
        e["truncated"] = dict(k=trunc, n=ncalls)
        out["arms"][a] = e
    # per-item detail for the article: which keys fail where
    detail = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for a in arms:
        for s in seeds:
            for x in graded[(a, s)]:
                detail[a][x["key"]][0] += x["value"] == "correct"
                detail[a][x["key"]][1] += 1
    out["by_key"] = {a: dict(v) for a, v in detail.items()}
    js = json.dumps(out, indent=1)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(js)
    for a in arms:
        e = out["arms"][a]
        print(f"{a:8s} all {e['all']['rate']:.3f} {e['all']['boot']}  stable {e['stable']['rate']:.2f} upd {e['updated']['rate']:.2f} "
              f"exact {e['exact']['rate']:.2f}  stale {e['all']['stale']}  sign {e['signoff']['rate']:.2f} date {e['date_format']['rate']:.2f} "
              f"${e['cost']['mean']:.4f} {e['cost']['ci']}  in {e['input_tokens']['mean']} peak {e['peak']['mean']} read {e['cache_read_share']:.2f} "
              f"comp {e['compactions']} trunc {e['truncated']} diff {e['all'].get('diff_vs_full')} {e['all'].get('diff_ci')}")


if __name__ == "__main__":
    main()
