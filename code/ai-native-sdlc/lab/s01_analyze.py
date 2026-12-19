"""Summarize the Part 1 baseline. Reads s01/results.jsonl (and s01/labels.json if present), writes s01/summary.json.

Facts are nested in change requests, so every interval resamples the 12 requests with replacement.
"""
import json
import random
import statistics as st

import sdlc_lab as L

KINDS = ("ticket", "policy", "requester")
B = 10_000


def boot(per_cr, stat, seed=1):
    """95% percentile interval of stat(list of per-request values), resampling requests."""
    rng = random.Random(seed)
    v = list(per_cr.values())
    s = sorted(stat([rng.choice(v) for _ in v]) for _ in range(B))
    return [s[int(B * 0.025)], s[int(B * 0.975) - 1]]


def ratio(pairs):
    return sum(a for a, _ in pairs) / sum(b for _, b in pairs)


def mean(xs):
    return sum(xs) / len(xs)


def summarize(rows):
    crs = sorted({r["task"] for r in rows})
    out = dict(runs=len(rows), requests=len(crs), cc_version=sorted({r["cc_version"] for r in rows}),
               sandbox=all(r["sandbox_enabled"] for r in rows), errors=sum(bool(r["is_error"]) for r in rows), kinds={})
    for k in KINDS + ("all",):
        per = {}
        for cr in crs:
            a = b = 0
            for r in rows:
                if r["task"] == cr:
                    for f in L.facts(cr):
                        if k in ("all", f["kind"]):
                            a += r["grade"]["facts"][f["id"]]; b += 1
            per[cr] = (a, b)
        per = {c: v for c, v in per.items() if v[1]}
        out["kinds"][k] = dict(passed=sum(v[0] for v in per.values()), total=sum(v[1] for v in per.values()),
                               rate=ratio(per.values()), ci=boot(per, ratio), per_cr={c: list(v) for c, v in per.items()})
    n = len(rows)
    full, old = sum(r["grade"]["all"] for r in rows), sum(r["grade"]["old_ok"] for r in rows)
    out["all_facts_passed"] = dict(k=full, n=n, full_crs=sorted({r["task"] for r in rows if r["grade"]["all"]}))
    out["old_tests_ok"] = dict(k=old, n=n)
    for key in ("run_cost_usd", "wall_s", "num_turns", "input_tokens", "output_tokens", "cache_read", "cache_write"):
        per = {c: mean([r[key] for r in rows if r["task"] == c]) for c in crs}
        out[key] = dict(mean=mean([r[key] for r in rows]), median=st.median(r[key] for r in rows),
                        ci=boot(per, mean), total=sum(r[key] for r in rows))
    return out


def stability(rows):
    """For each requester fact with 3 repeats: how many of the 3 passed."""
    c = {}
    for cr in sorted({r["task"] for r in rows}):
        rr = [r for r in rows if r["task"] == cr]
        for f in L.facts(cr):
            if f["kind"] == "requester" and len(rr) == 3:
                c[f"{cr} {f['id']}"] = sum(r["grade"]["facts"][f["id"]] for r in rr)
    return c


if __name__ == "__main__":
    rows = [r for r in L.results("s01") if r["arm"] == "ticket" and not r["is_error"]]
    out = {}
    for name, model in (("haiku", "claude-haiku-5-5"), ("sonnet", "claude-sonnet-5-5")):
        rr = [r for r in rows if r["model"] == model]
        if rr:
            out[name] = summarize(rr)
    hk = [r for r in rows if r["model"] == "claude-haiku-5-5"]
    s = stability(hk)
    out["haiku_requester_repeats"] = dict(dist={k: sum(v == k for v in s.values()) for k in range(4)}, facts=s)
    if "sonnet" in out and "haiku" in out:
        # paired difference by request, requester facts
        h, t = out["haiku"]["kinds"]["requester"]["per_cr"], out["sonnet"]["kinds"]["requester"]["per_cr"]
        d = {c: (h[c], t[c]) for c in h}
        diff = lambda ps: ratio([p[1] for p in ps]) - ratio([p[0] for p in ps])
        out["sonnet_minus_haiku_requester"] = dict(diff=diff(list(d.values())), ci=boot(d, diff))
    p = L.SDLC / "s01/labels.json"
    if p.exists():
        lab = json.loads(p.read_text())
        kind_of = {(c, f["id"]): f["kind"] for c in L.DEV for f in L.facts(c)}
        for name, model in (("haiku", "claude-haiku-5-5"), ("sonnet", "claude-sonnet-5-5")):
            per, cnt = {}, {}
            for r in rows:
                if r["model"] != model:
                    continue
                stem = r["patch"][:-5]
                for fid, ok in r["grade"]["facts"].items():
                    if ok or kind_of[(r["task"], fid)] != "requester":
                        continue
                    v = lab[stem][fid]
                    cnt[v] = cnt.get(v, 0) + 1
                    a, b = per.get(r["task"], (0, 0))
                    per[r["task"]] = (a + (v != "silent"), b + 1)
            if per:
                out[name]["missed_requester"] = dict(counts=cnt, total=sum(cnt.values()), surfaced=ratio(per.values()),
                                                     ci=boot(per, ratio), per_cr={c: list(v) for c, v in per.items()})
    (L.SDLC / "s01/summary.json").write_text(json.dumps(out, indent=1))
    for m in ("haiku", "sonnet"):
        if m not in out:
            continue
        o = out[m]
        print(f"\n{m}: {o['runs']} runs, {o['requests']} requests, {o['cc_version']}, sandbox {o['sandbox']}, errors {o['errors']}")
        for k, v in o["kinds"].items():
            print(f"  {k:10s} {v['passed']}/{v['total']} = {v['rate']:.1%}  CI {v['ci'][0]:.1%}-{v['ci'][1]:.1%}")
        a = o["all_facts_passed"]; b = o["old_tests_ok"]
        print("  every fact passed:", a, "wilson", L.wilson(a["k"], a["n"]), "| old tests ok:", b, L.wilson(b["k"], b["n"]))
        for k in ("run_cost_usd", "wall_s", "num_turns", "input_tokens", "output_tokens", "cache_read", "cache_write"):
            v = o[k]; print(f"  {k:14s} mean {v['mean']:.4f} median {v['median']:.4f} CI {v['ci'][0]:.4f}-{v['ci'][1]:.4f} total {v['total']:.3f}")
        print("  requester per request:", o["kinds"]["requester"]["per_cr"])
        if "missed_requester" in o:
            print("  missed requester facts:", {k: v for k, v in o["missed_requester"].items()})
    print("\nhaiku requester facts by passes out of 3:", out["haiku_requester_repeats"]["dist"])
    print("sonnet - haiku, requester:", out.get("sonnet_minus_haiku_requester"))
