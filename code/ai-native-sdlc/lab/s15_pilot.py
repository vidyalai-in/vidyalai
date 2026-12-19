"""How much can a 30-day pilot show? Simulated pilots built from the Part 2 and 3 pull request data.
Input: prdata/*.json (hashed authors). Output: s15/pilot.json (aggregates only). Usage: python s15_pilot.py"""
import json, math, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy import stats
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from s03_flip import table, SPEED_DAYS, START
R = pathlib.Path(__file__).resolve().parents[1]
SEVEN = ["vscode", "uv", "pandas", "prometheus", "core", "runtime", "sqlglot"]; SEED = 20261219
TEAM30 = round(36.6 * 30 / 7)                    # merged PRs in 30 days for Part 2's simulated team of eight: 36.6 a week

# ---------- speed ----------
def ranksum_rejects(x, y):
    """Two-sided 5% rank-sum test for every row. Rows are independent simulated pilots."""
    n, m = x.shape[1], y.shape[1]; r = np.argsort(np.argsort(np.concatenate([x, y], 1), 1), 1) + 1
    return np.abs(r[:, :n].sum(1) - n * (n + m + 1) / 2) / math.sqrt(n * m * (n + m + 1) / 12) > 1.959964
def draw(rng, t, sims, n, factor=1.0): return t[rng.integers(0, len(t), (sims, n))] * factor * np.exp(rng.normal(0, 1e-7, (sims, n)))
def speed_power(t, n, ratio, factor, rng, sims, kind):
    """Share of pilots of n PRs (baseline ratio*n) that detect times multiplied by factor."""
    hit = done = 0; step = max(50, min(sims, int(4e6 // (n * (1 + ratio)))))
    if kind == "median":                          # critical value from simulated pilots with no change
        med = lambda f, s: np.concatenate([np.log(np.median(draw(rng, t, step, n, f), 1) / np.median(draw(rng, t, step, n * ratio), 1)) for _ in range(math.ceil(s / step))])
        lo, hi = np.percentile(med(1, sims), [2.5, 97.5]); d = med(factor, sims); return float(np.mean((d < lo) | (d > hi)))
    while done < sims: hit += ranksum_rejects(draw(rng, t, step, n, factor), draw(rng, t, step, n * ratio)).sum(); done += step
    return float(hit / done)
def needed(t, ratio, factor, seed, kind="rank"):
    rng = np.random.default_rng([SEED, seed]); grid = [int(round(25 * 2 ** (i / 2))) for i in range(22)]; prev = None
    for n in grid:
        p = speed_power(t, n, ratio, factor, rng, 2000, kind)
        if p >= .8:
            if prev is None: return n
            a = math.log(prev[0]) + (math.log(n) - math.log(prev[0])) * (.8 - prev[1]) / (p - prev[1]); return int(round(math.exp(a)))
        prev = (n, p)
    return None
def speed_job(a):
    r, i = a; d = table(r); t = d["ttm"][d["human"] & (d["ttm"] <= SPEED_DAYS * 24)]
    o = dict(n=len(t), median=round(float(np.median(t)), 2), sd_log=round(float(np.std(np.log(np.maximum(t, 1 / 60)))), 2))
    for name, ratio, f, kind in (("equal_25", 1, .75, "rank"), ("long_25", 3, .75, "rank"), ("equal_50", 1, .5, "rank"), ("long_50", 3, .5, "rank"), ("equal_25_median", 1, .75, "median"), ("long_25_median", 3, .75, "median")):
        o[name] = needed(t, ratio, f, 100 * i + len(name), kind)
    rng = np.random.default_rng([SEED, 7000 + i])
    o["check_power_at_equal_25"] = round(speed_power(t, o["equal_25"], 1, .75, rng, 6000, "rank"), 3); o["check_size"] = round(speed_power(t, o["equal_25"], 1, 1, rng, 6000, "rank"), 3)
    o["power_team30"] = round(speed_power(t, TEAM30, 3, .75, rng, 10000, "rank"), 3); o["power_team30_half"] = round(speed_power(t, TEAM30, 3, .5, rng, 10000, "rank"), 3)
    o["curve"] = {n: round(speed_power(t, n, 3, .75, rng, 4000, "rank"), 3) for n in (40, 80, 157, 314, 628, 1256, 2512)}
    return r, o

# ---------- ordinary month-to-month movement in the real history (no pilot known) ----------
def placebo_job(a):
    r, i = a; d = table(r); keep = d["human"] & (d["ttm"] <= SPEED_DAYS * 24); t, au = d["ttm"][keep], d["author"][keep]
    edges = [START + 24 * x for x in (0, 31, 62, 92, 123)]; mo = np.searchsorted(edges, d["created"][keep], "right") - 1
    whole = [round(float(np.median(t[mo == k + 1]) / np.median(t[mo == k]) - 1), 3) for k in range(3)]
    rng = np.random.default_rng([SEED, 8000 + i]); moves, sizes, same = [], [], []
    for k in range(3):                             # groups of eight people who merged at least two PRs in both months
        A = [x for x in np.unique(au) if (au[mo == k] == x).sum() >= 2 and (au[mo == k + 1] == x).sum() >= 2]
        idx = {x: (t[(au == x) & (mo == k)], t[(au == x) & (mo == k + 1)]) for x in A}
        if len(A) < 12: continue
        for _ in range(1000):
            g = rng.choice(len(A), 8, replace=False); b = np.concatenate([idx[A[j]][0] for j in g]); p = np.concatenate([idx[A[j]][1] for j in g])
            moves.append(np.median(p) / np.median(b) - 1); sizes.append(len(p)); pool = np.concatenate([b, p]); q = rng.permutation(pool); same.append(np.median(q[:len(p)]) / np.median(q[len(p):]) - 1)
    m, s = np.array(moves), np.array(same)
    f = lambda v: dict(down25=round(float(np.mean(v <= -.25)), 3), up25=round(float(np.mean(v >= .25)), 3)) if len(v) else None
    return r, dict(whole_repo=whole, groups=len(m), eligible_transitions=len(m) // 1000, median_prs=float(np.median(sizes)) if sizes else None, team=f(m), shuffled=f(s))

# ---------- reverts: exact power of the pooled two-proportion test ----------
def rate_power(n, p1, n0, p0, one_sided=False):
    z = 1.644854 if one_sided else 1.959964
    a, b = (np.arange(*[int(v) for v in (max(0, stats.binom.ppf(1e-9, k, p)), stats.binom.ppf(1 - 1e-9, k, p) + 2)]) for k, p in ((n, p1), (n0, p0)))
    A, B = np.meshgrid(a, b, indexing="ij"); q = (A + B) / (n + n0); se = np.sqrt(q * (1 - q) * (1 / n + 1 / n0)); Z = np.divide(A / n - B / n0, se, out=np.zeros_like(q), where=se > 0)
    return float((np.outer(stats.binom.pmf(a, n, p1), stats.binom.pmf(b, n0, p0)) * ((Z > z) if one_sided else (np.abs(Z) > z))).sum())
def rate_needed(p0, p1, ratio=1, one_sided=False):
    lo, hi = 10, 20
    while rate_power(hi, p1, hi * ratio, p0, one_sided) < .8: lo, hi = hi, hi * 2
    while hi - lo > 1:
        m = (lo + hi) // 2; lo, hi = (lo, m) if rate_power(m, p1, m * ratio, p0, one_sided) >= .8 else (m, hi)
    return hi

# ---------- decision rule on a 30-day pilot ----------
def rules(t, n, rng, speed, rev0, rev1, sims=40000):
    """Plain reading of '25% faster with no increase in reverts', and what noise does to it. Baseline: three months (3n PRs)."""
    ratio = np.concatenate([np.median(draw(rng, t, 2000, n, speed), 1) / np.median(draw(rng, t, 2000, 3 * n), 1) for _ in range(sims // 2000)])
    kp, kb = rng.binomial(n, rev1, sims), rng.binomial(3 * n, rev0, sims); worse = kp / n > kb / (3 * n)
    f = lambda m: round(float(np.mean(m)), 3)
    return dict(target_met=f((ratio <= .75) & ~worse), faster_by_target=f(ratio <= .75), slower_by_25=f(ratio >= 1.25), reverts_up=f(worse), no_reverts=f(kp == 0), looks_bad=f((ratio >= 1.25) | worse))
def rules_job(a):
    r, i = a; d = table(r); t = d["ttm"][d["human"] & (d["ttm"] <= SPEED_DAYS * 24)]; rng = np.random.default_rng([SEED, 9000 + i]); o = {}
    for n in (40, TEAM30, 4 * TEAM30):
        o[n] = dict(no_change=rules(t, n, rng, 1, .02, .02), real_25_faster=rules(t, n, rng, .75, .02, .02), faster_but_reverts_double=rules(t, n, rng, .75, .02, .04), half=rules(t, n, rng, .5, .02, .02))
    return r, o

# ---------- checking every week ----------
def stop_line(p0, p1, alpha=.05):
    """Reverts allowed after n merged PRs: stop at k >= a + s*n. A likelihood ratio that reaches 1/alpha."""
    g = math.log(p1 / p0) + math.log((1 - p0) / (1 - p1)); return math.log(1 / alpha) / g, math.log((1 - p0) / (1 - p1)) / g
def sequential(rng, p0=.02, p1=.04, weeks=52, per_week=37, sims=40000):
    a, s = stop_line(p0, p1); n = per_week * np.arange(1, weeks + 1); line = a + s * n; out = dict(a=a, s=s, per_week=per_week)
    crit = np.array([next(k for k in range(1, 10 ** 4) if stats.binom.sf(k - 1, int(m), p0) <= .05) for m in n])    # plain one-sided 5% test, repeated each week
    for true in (.02, .03, .04, .06, .10):
        k = np.cumsum(rng.binomial(per_week, true, (sims, weeks)), 1); hit, naive = k >= line, k >= crit
        first = np.where(hit.any(1), hit.argmax(1) + 1, 10 ** 6)
        out[f"{true:.2f}"] = dict(line={w: round(float(hit[:, :w].any(1).mean()), 3) for w in (4, 13, 26, 52)}, weekly_test={w: round(float(naive[:, :w].any(1).mean()), 3) for w in (4, 13, 26, 52)}, median_weeks=None if np.median(first) >= 10 ** 6 else float(np.median(first)))
    out["allowed"] = {int(m): math.ceil(a + s * m) for m in (25, 50, 100, 157, 200, 300, 500, 1000)}
    return out

if __name__ == "__main__":
    jobs = list(zip(SEVEN, range(7))); out = dict(team30=TEAM30)
    with ProcessPoolExecutor(6) as ex:
        sp, pl, ru = (ex.map(f, jobs) for f in (speed_job, placebo_job, rules_job)); out["speed"], out["placebo"], out["rules"] = dict(sp), dict(pl), dict(ru)
    R2 = {}
    for p0, p1 in ((.02, .03), (.02, .04), (.007, .0105), (.007, .014), (.05, .075), (.10, .15), (.20, .30), (.50, .75), (.6, .8)):
        R2[f"{p0}->{p1}"] = dict(equal=rate_needed(p0, p1), long=rate_needed(p0, p1, 3), equal_one_sided=rate_needed(p0, p1, 1, True), long_one_sided=rate_needed(p0, p1, 3, True))
    out["rates"] = R2
    out["rate_power"] = {f"{p0}->{p1}": {n: round(rate_power(n, p1, 3 * n, p0), 3) for n in (40, TEAM30, 628, 785, 1256, 2512, 3921, 10048)} for p0, p1 in ((.02, .02), (.02, .03), (.02, .04))}
    out["sequential"] = sequential(np.random.default_rng([SEED, 5]))
    (R / "s15" / "pilot.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=0))
