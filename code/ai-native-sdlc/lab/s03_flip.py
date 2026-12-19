"""Rank the same repos under several defensible definitions of speed and quality; count how often the answer flips.
Input: prdata/*.json (made by s02_collect.py and s02_history.py). Output: s03/flip.json (aggregates only)."""
import itertools, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from s02_stages import REPOS, load, T, wilson
R = pathlib.Path(__file__).resolve().parents[1]; rng = np.random.default_rng(20261219)
UNSHIPPED = 1e6      # hours; merged but in no stable release when the data was read: ranks last, ties with other unshipped
MID = T("2026-09-01T00:00:00Z"); START = T("2026-07-01T00:00:00Z"); END = T("2026-11-01T00:00:00Z")   # two halves of about two months

SPEED_DAYS, QUALITY_DAYS = 49, 19     # data read 2026-12-19: 49 days after the last opening; 19 + 30 days to see a revert

def table(r):
    """One row per merged PR on the default branch, as numpy columns."""
    P, E, H, M = load(r); rows = []
    for p in P["prs"]:
        if not p["mergedAt"] or p["baseRefName"] != M["branch"]: continue
        h = H[p["number"]]; c, m = T(p["createdAt"]), T(p["mergedAt"])
        inf = lambda v: np.inf if v is None else v
        ship = lambda v: UNSHIPPED if v is None else v
        rows.append((c, m, m - c, p["author_kind"] == "human", p["author"] or "ghost", p["additions"] + p["deletions"],
                     inf(h["reverted_h"]), inf(h["blamed_h"]), inf(h["refix_h"]), p["revert_title"], ship(h["stable_h"]), ship(h["ship_h"])))
    c = list(zip(*rows)); f = lambda i, t=float: np.array(c[i], dtype=t)
    return dict(created=f(0), merged=f(1), ttm=f(2), human=f(3, bool), author=np.array(c[4]), size=f(5), rev=f(6), blame=f(7), refix=f(8), is_revert=f(9, bool), stable=f(10), ship=f(11))

def sub(d, mask): return {k: v[mask] for k, v in d.items() if k != "_span"}
fin = lambda x: x[np.isfinite(x)]
weeks = lambda d: max(1e-9, (d["_span"]) / 168)
hum = lambda d: sub2(d, d["human"])
def sub2(d, mask): o = {k: v[mask] for k, v in d.items() if k != "_span"}; o["_span"] = d["_span"]; return o
def safe(f): return lambda d: f(d) if len(d["ttm"]) else np.nan

# every function returns "bigger is better" after the sign in SIGN is applied
SPEED = {
 "median hours open to merge, humans": (-1, lambda d: np.median(hum(d)["ttm"])),
 "median hours open to merge, all PRs": (-1, lambda d: np.median(d["ttm"])),
 "mean hours open to merge, humans": (-1, lambda d: np.mean(hum(d)["ttm"])),
 "p90 hours open to merge, humans": (-1, lambda d: np.percentile(hum(d)["ttm"], 90)),
 "median hours open to release": (-1, lambda d: np.median(np.minimum(hum(d)["ttm"] + hum(d)["stable"], SPEED_DAYS * 24))),
 "merged PRs per week, humans": (1, lambda d: len(hum(d)["ttm"]) / weeks(d)),
 "merged PRs per active author per week": (1, lambda d: len(hum(d)["ttm"]) / weeks(d) / max(1, len(set(hum(d)["author"])))),
 "lines changed per active author per week": (1, lambda d: hum(d)["size"].sum() / weeks(d) / max(1, len(set(hum(d)["author"])))),
}
within = lambda k, days: (lambda d: np.mean(d[k] <= days * 24))
QUALITY = {
 "merged PRs later reverted, 7 days": (-1, within("rev", 7)),
 "merged PRs later reverted, 30 days": (-1, within("rev", 30)),
 "merged PRs later reverted, 30 days, humans": (-1, lambda d: within("rev", 30)(hum(d))),
 "revert PRs / merged PRs": (-1, lambda d: np.mean(d["is_revert"])),
 "reverted lines / merged lines, 30 days": (-1, lambda d: d["size"][d["rev"] <= 720].sum() / d["size"].sum()),
 "reverted or named as a regression, 30 days": (-1, lambda d: np.mean((d["rev"] <= 720) | (d["blame"] <= 720))),
 "reverts per week": (-1, lambda d: (d["rev"] <= 720).sum() / weeks(d)),
 "files touched again by a fix, 14 days": (-1, within("refix", 14)),
}
def spearman(a, b):
    def rk(x): x = np.asarray(x, float); return np.array([(x < v).sum() + ((x == v).sum() + 1) / 2 for v in x])
    a, b = rk(a), rk(b)
    return float(np.corrcoef(a, b)[0, 1]) if a.std() and b.std() else 0.0

RATES = {"merged PRs later reverted, 7 days": "all", "merged PRs later reverted, 30 days": "all", "merged PRs later reverted, 30 days, humans": "humans",
         "revert PRs / merged PRs": "all", "reverted or named as a regression, 30 days": "all", "files touched again by a fix, 14 days": "all"}
def draws(D, d, seed, B=2000):
    """Uncertainty of every definition for one set of PRs, already signed so that bigger is better. Speed: bootstrap over PRs.
    Rates and counts of rare events: Beta and Gamma draws with a Jeffreys prior, so that zero reverts is not treated as certainty."""
    rng = np.random.default_rng([20261219, *seed.encode()]); out = {}; n = len(d["ttm"]); boot = [k for k in D if k not in RATES and k != "reverts per week"]
    for k in D:
        s, f = D[k]
        if k in RATES: m = n if RATES[k] == "all" else int(d["human"].sum()); c = round(float(f(d)) * m); out[k] = s * rng.beta(c + .5, m - c + .5, B)
        elif k == "reverts per week": out[k] = s * rng.gamma(round(float(f(d)) * weeks(d)) + .5, 1, B) / weeks(d)
        elif k.startswith("reverted lines") and (d["rev"] <= 720).sum() < 5: out[k] = np.full(B, np.nan)      # too few reverts for a verdict
    todo = [k for k in boot if k not in out]; got = {k: [] for k in todo}
    for _ in range(B if todo else 0):
        i = rng.integers(0, n, n); x = {**{q: v[i] for q, v in d.items() if q != "_span"}, "_span": d["_span"]}
        for k in todo: got[k].append(D[k][0] * float(D[k][1](x)))
    return {**out, **{k: np.array(v) for k, v in got.items()}}
def boots(a): return {**draws(SPEED, a[0], a[2] + " speed"), **draws(QUALITY, a[1], a[2] + " quality")}      # independent draws per repo

def compare(defs, data, bt):
    V = {k: {r: float(f(data[r])) for r in data} for k, (s, f) in defs.items()}; S = {k: s for k, (s, _) in defs.items()}
    names = list(defs); rs = list(data); flips = decided = cflips = cdecided = 0; pair_flip = {}
    clear = {}
    for k in names:
        for x, y in itertools.combinations(rs, 2):
            lo, hi = np.percentile(bt[x][k] - bt[y][k], [2.5, 97.5]); clear[k, x, y] = int(lo > 0) - int(hi < 0)
            assert not clear[k, x, y] or clear[k, x, y] == np.sign(S[k] * (V[k][x] - V[k][y])), (k, x, y, lo, hi)
    corr = {a: {b: round(spearman([S[a] * V[a][r] for r in rs], [S[b] * V[b][r] for r in rs]), 2) for b in names} for a in names}
    per = {}
    for a, b in itertools.combinations(names, 2):
        f = n = 0
        for x, y in itertools.combinations(rs, 2):
            u, v = S[a] * (V[a][x] - V[a][y]), S[b] * (V[b][x] - V[b][y])
            if u and v: n += 1; f += (u > 0) != (v > 0)
            cu, cv = clear[a, x, y], clear[b, x, y]
            if cu and cv: cdecided += 1; cflips += cu != cv
        per[f"{a} | {b}"] = [f, n]; flips += f; decided += n
    for x, y in itertools.combinations(rs, 2):
        votes = [np.sign(S[k] * (V[k][x] - V[k][y])) for k in names]; pair_flip[f"{x} vs {y}"] = [votes.count(1), votes.count(-1)]
    rank = {k: sorted(rs, key=lambda r: -S[k] * V[k][r]) for k in names}
    return dict(values=V, rank=rank, spearman=corr, flips=[flips, decided], clear_flips=[cflips, cdecided], clear_share=[sum(v != 0 for v in clear.values()), len(clear)],
                contradicted=sum(len({clear[k, x, y] for k in names} - {0}) == 2 for x, y in itertools.combinations(rs, 2)), per_definition_pair=per, votes=pair_flip,
                unanimous=sum(min(v) == 0 for v in pair_flip.values()), pairs=len(pair_flip))

def halves(defs, d, seed):
    """PRs opened in the second half of the window against the first half, inside one repo."""
    res = {}; h1, h2 = sub(d, d["created"] < MID), sub(d, d["created"] >= MID); h1["_span"], h2["_span"] = MID - START, END - MID
    if min(h["human"].sum() for h in (h1, h2)) < 20: return {k: dict(first=None, second=None, direction=None, clear=None) for k in defs}
    r1, r2 = draws(defs, h1, seed + " first"), draws(defs, h2, seed + " second")
    for k, (s, f) in defs.items():
        x, y = float(f(h1)), float(f(h2)); lo, hi = np.percentile(r2[k] - r1[k], [2.5, 97.5])
        assert not (lo > 0 or hi < 0) or np.sign(s * (y - x)) == np.sign(lo + hi), (seed, k, x, y, lo, hi)      # a clear verdict must match the data
        res[k] = dict(first=round(x, 4), second=round(y, 4), direction=int(np.sign(s * (y - x))), clear=int(lo > 0) - int(hi < 0))
    return res

def both(a): return dict(speed=halves(SPEED, a[0], a[2] + " s"), quality=halves(QUALITY, a[1], a[2] + " q"))

if __name__ == "__main__":
    data, qdata = {}, {}                  # PRs opened in the window; same follow-up for every PR, however late it was opened
    for r in (sys.argv[1:] or REPOS):
        d = table(r); d["_span"] = END - START; d["stable"] = np.minimum(d["stable"], UNSHIPPED)
        data[r] = sub2(d, d["ttm"] <= SPEED_DAYS * 24); qdata[r] = sub2(d, d["ttm"] <= QUALITY_DAYS * 24)
    out = dict(n={r: len(data[r]["ttm"]) for r in data}, n_quality={r: len(qdata[r]["ttm"]) for r in data}, reverted30={r: int((qdata[r]["rev"] <= 720).sum()) for r in data},
               sets={}, halves={})
    with ProcessPoolExecutor(6) as ex: bt = dict(zip(data, ex.map(boots, [(data[r], qdata[r], r) for r in data])))
    valid = {r: 1 for r in data if r != "codex"}          # codex: PRs by people stop on 2026-07-10, a bot mirror after that
    for label, ds in (("seven repos", valid), ("with codex", data)): out["sets"][label] = dict(speed=compare(SPEED, {r: data[r] for r in ds}, bt), quality=compare(QUALITY, {r: qdata[r] for r in ds}, bt))
    with ProcessPoolExecutor(6) as ex:
        for r, h in zip(data, ex.map(both, [(data[r], qdata[r], r) for r in data])): out["halves"][r] = h
    for label, side, D in [(l, n, d) for l in out["sets"] for n, d in (("speed", SPEED), ("quality", QUALITY))]:
        q = out["sets"][label][side]; F, C, K = q["flips"], q["clear_flips"], q["clear_share"]
        print(f"\n[{label}] {side}: flips {F[0]}/{F[1]} = {F[0]/F[1]:.1%}; where both verdicts are clear {C[0]}/{C[1]} = {C[0]/max(1, C[1]):.1%}; clear verdicts {K[0]}/{K[1]}; "
              f"repo pairs with no disagreement {q['unanimous']}/{q['pairs']}; pairs with two clear, opposite verdicts {q['contradicted']}/{q['pairs']}")
        if label != "seven repos": continue
        for k in D: print(f"  {k:46}", " > ".join(f"{r}({q['values'][k][r]:.3g})" for r in q["rank"][k]))
        up = [[out["halves"][r][side][k]["direction"] for k in D] for r in data]; cl = [[out["halves"][r][side][k]["clear"] for k in D] for r in data]
        for r, a, c in zip(data, up, cl):
            if None in a: print(f"    {r:10} not computable: under 20 merged PRs by people in one half"); continue
            print(f"    {r:10} better/worse {a.count(1)}/{a.count(-1)}   clear better/worse {c.count(1)}/{c.count(-1)}")
    print("merged PRs, speed", out["n"], "| quality", out["n_quality"], "| reverted within 30 days", out["reverted30"]); (R / "s03" / "flip.json").write_text(json.dumps(out, indent=1))
