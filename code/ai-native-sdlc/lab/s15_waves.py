"""Follow-ups to s15_pilot.py: month-to-month moves against chance, a comparison group, and a pilot that grows in month two.
Output: s15/waves.json (aggregates only)."""
import json, math
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from s15_pilot import R, SEVEN, SEED, TEAM30, START, SPEED_DAYS, table, draw, speed_power, rate_power, stop_line
TWO = 5 * TEAM30                                  # month 1: one team of eight. Month 2: four teams. Pilot PRs by day 60

def months(a):
    r, i = a; d = table(r); keep = d["human"] & (d["ttm"] <= SPEED_DAYS * 24); t, au = d["ttm"][keep], d["author"][keep]
    edges = [START + 24 * x for x in (0, 31, 62, 92, 123)]; mo = np.searchsorted(edges, d["created"][keep], "right") - 1; rng = np.random.default_rng([SEED, 500 + i])
    steps = []
    for k in range(3):                             # is the move bigger than reshuffling the two months' PRs would give?
        b, p = t[mo == k], t[mo == k + 1]; pool = np.concatenate([b, p]); real = math.log(np.median(p) / np.median(b)); fake = []
        for _ in range(2000): q = rng.permutation(pool); fake.append(math.log(np.median(q[:len(p)]) / np.median(q[len(p):])))
        steps.append(dict(prs=[len(b), len(p)], change=round(math.exp(real) - 1, 3), beyond_chance=bool(np.mean(np.abs(fake) >= abs(real)) < .05)))
    out = dict(steps=steps); g0, g1 = [], []
    for k in range(3):
        A = [x for x in np.unique(au) if (au[mo == k] == x).sum() >= 2 and (au[mo == k + 1] == x).sum() >= 2]
        if len(A) < 24: continue
        idx = {x: (t[(au == x) & (mo == k)], t[(au == x) & (mo == k + 1)]) for x in A}; mv = lambda g: math.log(np.median(np.concatenate([idx[A[j]][1] for j in g])) / np.median(np.concatenate([idx[A[j]][0] for j in g])))
        for _ in range(1000): g = rng.permutation(len(A)); x, y = mv(g[:8]), mv(g[8:]); g0.append(x); g1.append(x - y)      # everyone else in the repo is the comparison group
    f = lambda v: dict(n=len(v), down25=round(float(np.mean(np.array(v) <= math.log(.75))), 3), up25=round(float(np.mean(np.array(v) >= -math.log(.75))), 3)) if v else None
    return r, {**out, "group_alone": f(g0), "minus_comparison": f(g1)}

def waves(a):
    """Rule written before the start. Day 30: expand if the median is at least 12.5% down and the stop line was never crossed. Day 60: the same on all PRs so far."""
    r, i = a; d = table(r); t = d["ttm"][d["human"] & (d["ttm"] <= SPEED_DAYS * 24)]; rng = np.random.default_rng([SEED, 600 + i]); A, S = stop_line(.02, .04); sims = 10000; o = {}
    weeks = [37, 37, 37, 46, 157, 157, 157, 157]; n = np.cumsum(weeks); assert n[3] == TEAM30 and n[-1] == TWO
    for name, f, rev in (("no change", 1, .02), ("25% faster", .75, .02), ("50% faster", .5, .02), ("25% faster, reverts double", .75, .04), ("25% faster, reverts x5", .75, .10)):
        x = []
        for _ in range(sims // 500): b, p = draw(rng, t, 500, 3 * TWO), draw(rng, t, 500, TWO, f); x.append((np.median(p[:, :TEAM30], 1) / np.median(b[:, :3 * TEAM30], 1), np.median(p, 1) / np.median(b, 1)))
        r30, r60 = (np.concatenate([q[j] for q in x]) for j in (0, 1)); over = np.cumsum(np.stack([rng.binomial(w, rev, sims) for w in weeks], 1), 1) >= A + S * n
        s30, s60 = over[:, :4].any(1), over.any(1); go30 = (r30 <= .875) & ~s30; go60 = (r60 <= .875) & ~s60; m = lambda v: round(float(np.mean(v)), 3)
        o[name] = dict(expand30=m(go30), hold30=m(~go30 & ~s30), stop30=m(s30), pass60=m(go60), hold60=m(~go60 & ~s60), stop60=m(s60))
    o["speed_power_day60"] = round(speed_power(t, TWO, 3, .75, rng, 4000, "rank"), 3)
    return r, o

if __name__ == "__main__":
    jobs = list(zip(SEVEN, range(7)))
    with ProcessPoolExecutor(6) as ex: M, W = ex.map(months, jobs), ex.map(waves, jobs); out = dict(two=TWO, months=dict(M), waves=dict(W))
    out["sawtooth"] = {f"{p}": min(rate_power(int(n * f), p, int(n * f) * k, .02) for f in (1.01, 1.02, 1.03, 1.05, 1.1)) for p, n, k in ((.03, 3798, 1), (.04, 1115, 1), (.0300001, 2438, 3), (.0400001, 701, 3))}
    out["size_check"] = {n: round(rate_power(n, .02, n, .02), 4) for n in (1115, 3798)}
    (R / "s15" / "waves.json").write_text(json.dumps(out, indent=1))
    for r, v in out["months"].items(): print(r, v)
    for r, v in out["waves"].items():
        for k, x in v.items(): print(r, k, x)
    print(out["sawtooth"], out["size_check"])
