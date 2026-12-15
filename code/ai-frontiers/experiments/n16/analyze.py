"""Compare replay scores with live results. Writes results/summary.json."""
import sys, os, json
sys.path.insert(0, os.environ.get("LAB", os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab")))
import numpy as np
from scipy.stats import spearmanr
import dreamreplay as d
Z = np.load("runs/outcomes.npz"); R, L = Z["replay"], Z["live"]      # [policy, tree|draw, rho, (calls, best, rounds)]
S = np.load("runs/bank.npz")["scores"]
NP, NT, ND = R.shape[0], R.shape[1], L.shape[1]
BEST_TREE = S[:2000, :11].reshape(200, 110).max(1)
MID = 2                                                              # live runs use rho = 0.5
base_best = L[0, :, MID, 1]
TARGET = float(np.median(base_best))                                 # set from the fixed policy only
SREF = float(base_best.mean())
out = dict(bank_max=float(S.max()), branches_at_best_known=int((S.max(1) >= 2.635982).sum()), target=TARGET,
           base_mean_best=SREF, start=d.START, n_policies=NP - 1, n_trees=NT, n_live=ND)
calls = L[:, :, MID, 0].mean(1); best = L[:, :, MID, 1].mean(1)
hit = (L[:, :, MID, 1] >= TARGET).mean(1)
per_hit = calls / np.maximum(hit, 1e-9)                              # expected calls per round that reaches TARGET
per_hit[hit == 0] = np.inf
out["baseline"] = dict(calls=float(calls[0]), best=float(best[0]), hit=float(hit[0]), calls_per_hit=float(per_hit[0]))
def q(x, p=(5, 50, 95)): return [float(v) for v in np.percentile(x, p)]
out["policies"] = dict(calls=q(calls[1:]), best=q(best[1:]), calls_per_hit_median=float(np.median(per_hit[1:])),
    calls_per_hit_min=float(per_hit[1:].min()), n_better_calls_per_hit=int((per_hit[1:] < per_hit[0]).sum()),
    n_better_best=int((best[1:] > best[0]).sum()))
for name, f in (("raw", d.raw), ("progress", d.progress)):
    VR = np.array([[d.eq1(R[p, t], 110, BEST_TREE[t], f) for t in range(NT)] for p in range(NP)])
    VL = np.array([np.mean([d.eq1(L[p, j], 110, SREF, f, clip=False) for j in range(ND)]) for p in range(NP)])
    o = out[name] = dict(baseline_replay=float(VR[0].mean()), replay_all=q(VR[1:].mean(1)), live_all=q(VL[1:]),
        policies_below_baseline_replay=int((VR[1:].mean(1) < VR[0].mean()).sum()))
    rng = np.random.default_rng(7)
    o["by_worlds"] = {}
    for t in (1, 3, 9, 200):
        rho_v, rho_h, rho_b, sel = [], [], [], {"4": [], "301": []}
        for _ in range(1000 if t < 200 else 1):
            m = VR[:, rng.choice(NT, t, replace=False)].mean(1)
            rho_v.append(spearmanr(m[1:], VL[1:])[0]); rho_h.append(spearmanr(m[1:], -np.minimum(per_hit[1:], 1e9))[0])
            rho_b.append(spearmanr(m[1:], best[1:])[0])
            for k, c in () if t == 200 else (("4", np.r_[0, rng.choice(np.arange(1, NP), 3, replace=False)]), ("301", np.arange(NP))):
                s = c[np.argmax(m[c])]; sel[k].append((s, m[s]))
        e = dict(spearman_own_score=q(rho_v), spearman_calls_per_hit=q(rho_h), spearman_best=q(rho_b))
        for k, v in sel.items():
            if not v: continue
            s = np.array([x[0] for x in v]); mv = np.array([x[1] for x in v])
            e["pick" + k] = dict(kept_baseline=float((s == 0).mean()), worse_best=float((best[s] < best[0]).mean()),
                worse_calls_per_hit=float((per_hit[s] > per_hit[0]).mean()), calls=float(calls[s].mean()), best=float(best[s].mean()),
                calls_per_hit_median=float(np.median(per_hit[s])), replay_score=float(mv.mean()), live_score=float(VL[s].mean()))
        o["by_worlds"][str(t)] = e
    # an incumbent that is itself a policy from the family: how often is the "never worse" pick worse live?
    inc = {}
    for t in (1, 3, 9):
        w_v = w_h = w_b = sw = 0; n = 4000
        for _ in range(n):
            c = rng.choice(np.arange(1, NP), 4, replace=False); m = VR[np.ix_(c, rng.choice(NT, t, replace=False))].mean(1)
            s = c[np.argmax(m)]
            if s != c[0]:
                sw += 1; w_v += VL[s] < VL[c[0]]; w_h += per_hit[s] > per_hit[c[0]]; w_b += best[s] < best[c[0]]
        inc[str(t)] = dict(switched=sw / n, worse_own_score=w_v / sw, worse_calls_per_hit=w_h / sw, worse_best=w_b / sw)
    o["random_incumbent"] = inc
    o["points"] = [[round(float(a), 4), round(float(b), 4)] for a, b in zip(VR.mean(1), VL)]
# sensitivity: other targets and other live rho, picking from 4 (incumbent = fixed policy) on 3 worlds, progress and raw scores
out["sensitivity"] = {}
for name, f in (("raw", d.raw), ("progress", d.progress)):
    VR = np.array([[d.eq1(R[p, t], 110, BEST_TREE[t], f) for t in range(NT)] for p in range(NP)])
    rng = np.random.default_rng(8)
    picks = []
    for _ in range(2000):
        c = np.r_[0, rng.choice(np.arange(1, NP), 3, replace=False)]
        picks.append(c[np.argmax(VR[np.ix_(c, rng.choice(NT, 3, replace=False))].mean(1))])
    picks = np.array(picks)
    for ri in (2, 4):
        for T in (2.61, 2.62, TARGET, 2.635):
            h = (L[:, :, ri, 1] >= T).mean(1); cph = L[:, :, ri, 0].mean(1) / np.maximum(h, 1e-9)
            out["sensitivity"][f"{name} rho={d.RHOS[ri]} target={T:.4f}"] = dict(baseline_calls_per_hit=float(cph[0]), baseline_hit=float(h[0]),
                pick_calls=float(L[picks, :, ri, 0].mean()), pick_calls_per_hit_median=float(np.median(cph[picks])), pick_calls_per_hit_iqr=q(cph[picks], (25, 75)), pick_best=float(L[picks, :, ri, 1].mean()),
                 pick_worse=float((cph[picks] > cph[0]).mean()),
                spearman=float(spearmanr(VR.mean(1)[1:], -cph[1:])[0]))
# best policy by live calls-per-hit, chosen on the first 250 draws, checked on the other 250
h1 = (L[:, :250, MID, 1] >= TARGET).mean(1); c1 = L[:, :250, MID, 0].mean(1) / np.maximum(h1, 1e-9); w = int(np.argmin(c1))
h2 = (L[:, 250:, MID, 1] >= TARGET).mean(1); c2 = L[:, 250:, MID, 0].mean(1) / np.maximum(h2, 1e-9)
out["live_search"] = dict(policy=w, chosen_on=float(c1[w]), checked=float(c2[w]), baseline_checked=float(c2[0]), hit=float(h2[w]), calls=float(L[w, 250:, MID, 0].mean()),
                          agent_calls_spent=float(L[:, :250, MID, 0].sum()))
out["live_calls"] = [round(float(x), 2) for x in calls]; out["live_best"] = [round(float(x), 5) for x in best]
out["calls_per_hit"] = [None if not np.isfinite(x) else round(float(x), 1) for x in per_hit]; out["hit"] = [float(x) for x in hit]
json.dump(out, open("results/summary.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ("live_calls", "live_best", "calls_per_hit", "hit")},
                 default=str, indent=1).replace('"points"', '"pts"')[:200])
def rnd(x): return {k: rnd(v) for k, v in x.items()} if isinstance(x, dict) else [round(v, 3) for v in x] if isinstance(x, list) and x and not isinstance(x[0], list) else (round(x, 4) if isinstance(x, float) else x)
for k, v in out.items():
    if k in ("live_calls", "live_best", "calls_per_hit", "hit"): continue
    if isinstance(v, dict) and "points" in v: v = {a: b for a, b in v.items() if a != "points"}
    if isinstance(v, dict) and "by_worlds" in v:
        print(k, {a: rnd(b) for a, b in v.items() if a not in ("by_worlds",)})
        for t, e in v["by_worlds"].items(): print("  worlds", t); [print("    ", a, rnd(b)) for a, b in e.items()]
    else: print(k, rnd(v) if isinstance(v, dict) else v)
