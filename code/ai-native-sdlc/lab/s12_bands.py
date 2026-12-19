"""Part 12, demo 1: how often three alert rules fire on clean hourly metrics, and what they catch.

    python s12_bands.py tune|main|normal [SEEDS]

Writes sdlc/s12/bands-<mode>.json. Tuning seeds and evaluation seeds never overlap. No model is called.
"""
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "s12"
HIST, EVAL = 42 * 24, 30 * 24
T = HIST + EVAL
HOUR = np.arange(T) % 24
DAY = (np.arange(T) // 24) % 7                      # 0 is Monday
WEEKEND = DAY >= 5
MIN = {"error_rate": 1e-9, "p95_ms": 1.0, "catalogue_calls": 0.01, "reminders": 5.0}   # smallest spread, metric units
FAULTS = {  # how much the metric is multiplied by
    "error_rate": dict(step=4, drift=4, spike=10), "p95_ms": dict(step=1.5, drift=1.5, spike=3),
    "catalogue_calls": dict(step=1.5, drift=1.5, spike=3), "reminders": dict(step=2, drift=2, spike=3)}
DRIFT_H, WINDOW = 168, dict(step=48, drift=168 + 48, spike=4)


def ar1(rng, S, phi, sd, heavy=False):
    e = rng.standard_t(3, (S, T)) / np.sqrt(3) if heavy else rng.standard_normal((S, T))
    x = np.empty((S, T)); x[:, 0] = e[:, 0]
    for t in range(1, T):
        x[:, t] = phi * x[:, t - 1] + np.sqrt(1 - phi * phi) * e[:, t]
    return sd * x


def load():
    """Share of peak traffic: quiet nights, a lunch and an evening bump, calmer weekends."""
    day = 0.08 + 0.75 * np.exp(-((HOUR - 13) / 3.5) ** 2) + 0.65 * np.exp(-((HOUR - 19) / 2.2) ** 2)
    return day / day.max() * np.where(DAY == 6, 0.45, np.where(DAY == 5, 0.75, 1.0))


def series(metric, seed, S, mult=None):
    """S clean series, or the same series with the fault multiplier applied to the underlying level."""
    rng = np.random.default_rng([seed, sorted(FAULTS).index(metric)])
    m = np.ones((S, T)) if mult is None else mult
    L = load()
    if metric == "error_rate":                      # share of requests that fail: few requests at night
        n = rng.poisson(600 * L, (S, T)); p = 0.004 * np.exp(ar1(rng, S, 0.5, 0.35))
        u = np.random.default_rng([seed, 99]).random((S, T))
        from scipy.stats import binom
        return binom.ppf(u, np.maximum(n, 1), np.minimum(p * m, 0.9)) / np.maximum(n, 1), n
    if metric == "p95_ms":                          # busier is slower, and some hours are much slower
        return 160 * (1 + 0.6 * L) * np.exp(ar1(rng, S, 0.4, 0.12, heavy=True)) * m, None
    if metric == "catalogue_calls":                 # calls per request: higher when people browse
        return (0.30 + 0.12 * L) * np.exp(ar1(rng, S, 0.3, 0.06)) * m, None
    lam = np.where(HOUR == 7, np.where(DAY == 6, 70, np.where(DAY == 5, 100, 120)), 0.0)
    g = np.exp(0.10 * rng.standard_normal((S, T)))  # one job a day, at 07:00
    u = rng.random((S, T))
    from scipy.stats import poisson
    return np.where(lam > 0, poisson.ppf(u, np.maximum(lam * g * m, 1e-9)), 0.0), None


def runs_at_least(flag, need, out_of):
    c = np.cumsum(np.pad(flag.astype(int), ((0, 0), (out_of, 0))), axis=1)
    return (c[:, out_of:] - c[:, :-out_of]) >= need


def rolling(x, hours=720):
    """Mean and standard deviation of the `hours` readings before each reading."""
    c = np.cumsum(np.pad(x, ((0, 0), (1, 0))), axis=1); c2 = np.cumsum(np.pad(x * x, ((0, 0), (1, 0))), axis=1)
    mean, sd = np.full_like(x, np.nan), np.full_like(x, np.nan)
    a, b = np.arange(hours, x.shape[1]) - hours, np.arange(hours, x.shape[1])
    s, s2 = c[:, b] - c[:, a], c2[:, b] - c2[:, a]
    mean[:, hours:] = s / hours
    sd[:, hours:] = np.sqrt(np.maximum(s2 - s * s / hours, 0) / (hours - 1))
    return mean, sd


def detect(data, rule, metric="", k=1.0):
    """Which evaluation hours each rule flags (high side only). k widens or narrows the band."""
    x, n = data
    if rule in ("sigma", "sigma_runs", "course2"):
        mean, sd = rolling(x)
        sd = np.maximum(sd, 1e-12)
        with np.errstate(invalid="ignore"):
            z = (x - mean) / sd
            one = z > 3 * k
            if rule == "sigma_runs":        # the four Western Electric rules
                one = one | runs_at_least(z > 2, 2, 3) | runs_at_least(z > 1, 4, 5) | runs_at_least(z > 0, 8, 8)
            if rule == "course2":           # everything at or above the course script's 2 sigma tier
                one = (z > 2) | runs_at_least(z > 1, 4, 5) | runs_at_least(z > 0, 8, 8)
        return one[:, HIST:]
    z = np.zeros_like(x)
    for t in range(HIST - 4, T):
        idx = [i for i in range(t - 24, max(t - HIST, 0) - 1, -24) if WEEKEND[i] == WEEKEND[t]]
        past = x[:, idx]
        med = np.median(past, axis=1)
        spread = 1.4826 * np.median(np.abs(past - med[:, None]), axis=1)
        chance = 0 * med if n is None else np.sqrt(x[:, max(t - HIST, 0):t].mean(axis=1) / np.maximum(n[:, t], 1))
        z[:, t] = (x[:, t] - med) / np.maximum.reduce([spread, 0.05 * med, chance, np.full_like(med, MIN[metric])])
    return ((z > 6 * k) | runs_at_least(z > 3 * k, 4, 4))[:, HIST:]


def alerts(flag, quiet=6):
    """Alerts per series: a new one opens only after `quiet` hours without a flagged reading."""
    before = runs_at_least(np.pad(flag, ((0, 0), (1, 0)))[:, :-1], 1, quiet)
    return (flag & ~before).sum(axis=1)


def boot(v, rng=np.random.default_rng(0), B=2000):
    v = np.asarray(v, float)
    m = v[rng.integers(0, len(v), (B, len(v)))].mean(axis=1)
    return [float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [p, m - h, m + h]


def multipliers(kind, factor, starts, S):
    t = np.arange(T)[None, :] - (HIST + starts[:, None])
    if kind == "step":
        return np.where(t >= 0, factor, 1.0)
    if kind == "drift":
        return 1 + (factor - 1) * np.clip(t / DRIFT_H, 0, 1)
    return np.where((t >= 0) & (t < 3), factor, 1.0)


def after_outage(metric, rule, seed, S):
    """Share of steps caught when an uncut 12-hour outage sits in the history, about ten days earlier."""
    rng = np.random.default_rng([seed, 8])
    starts = rng.integers(24, 19 * 24, S)
    if metric == "reminders":
        starts = starts // 24 * 24 + 7
    t = np.arange(T)[None, :] - (HIST + starts[:, None])
    out = {}
    for name in ("clean history", "outage in history"):
        old = np.where((t >= -240) & (t < -228 + (12 if metric == "reminders" else 0)),
                       {"error_rate": 60, "p95_ms": 10, "catalogue_calls": 6, "reminders": 10}[metric], 1.0) \
            if name != "clean history" else np.ones((S, T))
        step = np.where(t >= 0, FAULTS[metric]["step"], 1.0)
        clean = detect(series(metric, seed, S, old), rule, metric)
        new = detect(series(metric, seed, S, old * step), rule, metric) & ~clean
        e = np.arange(EVAL)[None, :] - starts[:, None]
        new &= (e >= 0) & (e < 48)
        out[name] = wilson(int(new.any(axis=1).sum()), S)
    return out


def evaluate(metric, rule, seed, S, k=1.0):
    clean = detect(series(metric, seed, S), rule, metric, k)
    out = {"flagged_hours": boot(clean.sum(axis=1)), "alerts": boot(alerts(clean))}
    rng = np.random.default_rng([seed, 7])
    for kind, factor in FAULTS[metric].items():
        starts = rng.integers(24, 19 * 24, S)
        if metric == "reminders":                       # one reading a day: the fault starts with a job run
            starts = starts // 24 * 24 + 7
        faulty = detect(series(metric, seed, S, multipliers(kind, factor, starts, S)), rule, metric, k)
        new = faulty & ~clean                           # only what the fault caused, not a lucky false alarm
        t = np.arange(EVAL)[None, :] - starts[:, None]
        new &= (t >= 0) & (t < WINDOW[kind])
        hit = new.any(axis=1)
        delay = np.where(hit, new.argmax(axis=1) - starts, np.nan)
        out[kind] = dict(rate=wilson(int(hit.sum()), S), delay_median=float(np.nanmedian(delay)) if hit.any() else None)
    return out


def budget(metric, rule, seed, S, target=1.0):
    """The band width k at which clean series raise about `target` alerts a month (tuning seeds)."""
    x = series(metric, seed, S)
    lo, hi = 0.2, 8.0
    for _ in range(18):
        k = (lo + hi) / 2
        lo, hi = (k, hi) if alerts(detect(x, rule, metric, k)).mean() > target else (lo, k)
    return hi


def normal(S):
    """The textbook arithmetic, on independent normal readings and on readings that break its assumptions."""
    rng = np.random.default_rng(1)
    kinds = {
        "normal, independent": rng.standard_normal((S, T)),
        "normal, each hour like the last (0.7)": ar1(rng, S, 0.7, 1.0),
        "normal plus a daily cycle": rng.standard_normal((S, T)) + 1.5 * np.sin(2 * np.pi * HOUR / 24),
        "lognormal (latency-like)": np.exp(0.5 * rng.standard_normal((S, T))),
        "counts, 2 an hour on average": rng.poisson(2, (S, T)).astype(float)}
    res = {}
    for name, x in kinds.items():
        mean, sd = rolling(x); z = ((x - mean) / sd)[:, HIST:]
        res[name] = {"above_1s": boot((z > 1).sum(1)), "above_2s": boot((z > 2).sum(1)), "above_3s": boot((z > 3).sum(1)),
                     "western_electric": boot(detect((x, None), "sigma_runs").sum(1)), "course_2s_tier": boot(detect((x, None), "course2").sum(1)),
                     "we_alerts": boot(alerts(detect((x, None), "sigma_runs")))}
    return res


if __name__ == "__main__":
    mode, S = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 500
    if mode == "normal":
        res = normal(S)
    else:
        seed = {"tune": 11, "main": 2026}[mode]
        res = {"seeds": S, "rules": {m: {r: evaluate(m, r, seed, S) for r in ("sigma", "sigma_runs", "seasonal")} for m in FAULTS}}
        res["outage"] = {m: {r: after_outage(m, r, seed, S) for r in ("sigma", "seasonal")} for m in FAULTS}
        ks = {m: {r: budget(m, r, 12, S) for r in ("sigma", "seasonal")} for m in FAULTS}
        res["budget_k"] = ks
        res["budget"] = {m: {r: evaluate(m, r, seed, S, ks[m][r]) for r in ("sigma", "seasonal")} for m in FAULTS}
    (OUT / f"bands-{mode}.json").write_text(json.dumps(res, indent=1))
    f = lambda v: f"{v[0]:.2f} ({v[1]:.2f}-{v[2]:.2f})"
    if mode == "normal":
        for k, v in res.items():
            print(k, {a: f(b) for a, b in v.items()})
    else:
        print(json.dumps(res["outage"]), json.dumps(ks))
        for part in ("rules", "budget"):
            for m, rs in res[part].items():
                for r, v in rs.items():
                    print(part, m, r, "flagged", f(v["flagged_hours"]), "alerts", f(v["alerts"]),
                          *[f"{kd} {v[kd]['rate'][0]:.0%}/{v[kd]['delay_median']}" for kd in ("step", "drift", "spike")])
