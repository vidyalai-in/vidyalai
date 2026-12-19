"""Stage times per repo with bootstrap 95% CIs. Input: *.prs.json, *.detail.json, *.hist.json. Output: s02/stages.json (aggregates only)."""
import json, pathlib, sys
import numpy as np
from datetime import datetime
R = pathlib.Path(__file__).resolve().parents[1]; D = R / "prdata"
REPOS = ["vscode", "uv", "pandas", "prometheus", "core", "runtime", "codex", "sqlglot"]
T = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() / 3600 if s else None
rng = np.random.default_rng(20261219)
NOT_YET = 1e6       # merged but in no release when the data was read; keeps unshipped work in the median
def boot(x, f, B=2000):
    x = np.asarray(x, float)
    if len(x) < 20: return None
    s = f(x[rng.integers(0, len(x), (B, len(x)))], axis=1)
    return [round(float(v), 3) for v in (f(x), *np.percentile(s, [2.5, 97.5]))]
med = lambda a, axis=None: np.median(a, axis=axis); p90 = lambda a, axis=None: np.percentile(a, 90, axis=axis)
def wilson(k, n, z=1.96):
    if not n: return None
    p = k / n; c = (p + z*z/(2*n)) / (1 + z*z/n); h = z * ((p*(1-p)/n + z*z/(4*n*n))**.5) / (1 + z*z/n); return [round(v, 4) for v in (p, c-h, c+h)]
def load(r):
    P = json.loads((D / f"{r}.prs.json").read_text()); E = json.loads((D / f"{r}.detail.json").read_text()); H = json.loads((D / f"{r}.hist.json").read_text())
    return P, E, {int(k): v for k, v in H["prs"].items()}, H["meta"]
def stages(p, e, h):
    """Hours in each stage for one merged PR; None when the timestamps can't give it."""
    c, m = T(p["createdAt"]), T(p["mergedAt"]); ev = [(k, T(t)) for k, t in e["events"] if k != "ReviewRequestedEvent"]
    ready = ev[0][1] if ev and ev[0][0] == "ReadyForReviewEvent" and ev[0][1] < m else c      # first event "ready" means it was opened as a draft
    hum = sorted((T(t), s) for t, s, w, k in e["reviews"] if t and k == "human" and w != p["author"] and s != "PENDING" and T(t) <= m)
    fa = T(e["first_authored"]); first = hum[0][0] if hum else None; app = [t for t, s in hum if s == "APPROVED"]
    o = dict(build=ready - fa if fa and fa <= c else None, total=m - min(fa, c) if fa else None, open_merge=m - ready,
             pickup=max(0, first - ready) if hum else None, review=max(0, app[-1] - max(first, ready)) if app else None,
             land=m - max(app[-1], ready) if app else None, ci=T(e["ci_end"]) - T(e["ci_start"]) if e["ci_start"] else None,
             release=NOT_YET if h["stable_h"] is None else h["stable_h"], release_any=NOT_YET if h["ship_h"] is None else h["ship_h"], draft=ready > c, human=bool(hum), approved=bool(app),
             changes=any(s == "CHANGES_REQUESTED" for _, s in hum), botrev=any(k in ("bot", "agent") for *_, k in e["reviews"]),
             size=p["additions"] + p["deletions"], self_merge=p["merged_by"] == p["author"])
    return o
if __name__ == "__main__":
    out = {}
    for r in [x for x in REPOS if all((D / f"{x}.{s}.json").exists() for s in ("prs", "detail", "hist"))]:
        P, E, H, M = load(r); by = {p["number"]: p for p in P["prs"]}; base = M["branch"]
        S = [(by[e["number"]], e) for e in E["prs"]]
        S = [(p, e) for p, e in S if p["mergedAt"] and p["baseRefName"] == base and p["author_kind"] == "human"]
        X = [stages(p, e, H[p["number"]]) for p, e in S]; n = len(X)
        g = lambda k: [x[k] for x in X if x[k] is not None]
        o = dict(sample=len(E["prs"]), n=n, prs_window=len(P["prs"]), merged_window=sum(bool(p["mergedAt"]) for p in P["prs"]),
                 kinds={k: sum(p["author_kind"] == k for p in P["prs"]) for k in ("human", "bot", "agent", "ghost")})
        for k in ("build", "pickup", "review", "land", "ci", "open_merge", "total", "release", "release_any"):
            v = g(k); o[k] = dict(n=len(v), median=boot(v, med), p90=boot(v, p90), mean=round(float(np.mean(v)), 2) if v else None)
            if k.startswith("release"):
                o[k]["unshipped"] = sum(x == NOT_YET for x in v); o[k]["mean"] = None
                for q in ("median", "p90"):                          # a quantile that falls among unshipped merges is unknown
                    if o[k][q] and max(o[k][q]) >= NOT_YET / 10: o[k][q] = None
        for k in ("human", "approved", "changes", "draft", "botrev", "self_merge"): o["share_" + k] = wilson(sum(x[k] for x in X), n)
        # where the hours of a typical approved PR go: share of open-to-merge time spent in each stage, averaged over PRs
        A = [x for x in X if x["approved"] and x["open_merge"] > 0]
        o["share_time"] = {k: round(float(np.sum([x[k] for x in A]) / np.sum([x["pickup"] + x["review"] + x["land"] for x in A])), 3) for k in ("pickup", "review", "land")} if A else None
        o["size_median"] = float(np.median(g("size"))); out[r] = o
        f = lambda k: "  -  " if not o[k]["median"] else f"{o[k]['median'][0]:.1f}/" + (f"{o[k]['p90'][0]:.0f}" if o[k]["p90"] else "?") + f"(n{o[k]['n']})"
        print(f"{r:10} n={n} " + " ".join(f"{k}={f(k)}" for k in ("build", "pickup", "review", "land", "ci", "open_merge", "release", "release_any")), {k: o["share_" + k][0] for k in ("human", "approved", "changes", "botrev", "self_merge")}, o["share_time"], o["size_median"], o["kinds"])
    (R / "s02" / "stages.json").write_text(json.dumps(out, indent=1))
