"""Aggregate eval_*.npz into results.json: per arm (K, sigma_max), means over 3 seeds and 500 test
episodes, 95% bootstrap intervals over episodes (seed-averaged per episode), and per-seed values."""
import glob, json, re, numpy as np
rng = np.random.default_rng(0)
BINS = [(1, 3), (4, 7), (8, 15), (16, 31), (32, 63)]
def boot(x, stat=np.mean, B=2000):
    n = len(x); idx = rng.integers(0, n, (B, n))
    v = np.array([stat(x[i]) for i in idx]); return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
def boot_ratio(ok, n, B=2000):
    idx = rng.integers(0, len(n), (B, len(n)))
    v = ok[idx].sum(1) / np.maximum(n[idx].sum(1), 1); return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]
runs = {}
for p in sorted(glob.glob("eval_K*_s*_seed*.npz")):
    m = re.match(r"eval_K(\d+)_s([-\d.]+)_seed(\d+)\.npz", p); K, s, seed = int(m[1]), float(m[2]), int(m[3])
    runs.setdefault((K, s), {})[seed] = dict(np.load(p))
out = {"test_episodes": 500, "horizon": 64, "arms": {}}
for (K, s), seeds in sorted(runs.items()):
    arm = f"K{K}_s{s:g}"; S = sorted(seeds); d = {"K": K, "sigma_max": s, "seeds": S}
    for mode in ("tf", "ro"):
        le = np.mean([seeds[k][f"{mode}_lit_err"] for k in S], 0)  # [E, T] seed-averaged
        ag = np.mean([seeds[k][f"{mode}_agent_ok"] for k in S], 0)
        ce = np.mean([seeds[k][f"{mode}_cont_err"] for k in S], 0)
        d[f"{mode}_lit_err_curve"] = le.mean(0).round(5).tolist()
        d[f"{mode}_agent_ok_curve"] = ag.mean(0).round(4).tolist()
        d[f"{mode}_cont_err_curve"] = ce.mean(0).round(5).tolist()
        hs = [1, 5, 10, 16, 20, 32, 48, 64]
        d[f"{mode}_lit_err_at"] = {h: {"mean": float(le[:, h-1].mean()), "ci": boot(le[:, h-1]),
                                       "seeds": [float(seeds[k][f"{mode}_lit_err"][:, h-1].mean()) for k in S]} for h in hs}
        d[f"{mode}_lit_err_ci_curve"] = [boot(le[:, h], B=400) for h in range(64)]
        d[f"{mode}_agent_ok_at"] = {h: {"mean": float(ag[:, h-1].mean()), "ci": boot(ag[:, h-1]),
                                        "seeds": [float(seeds[k][f"{mode}_agent_ok"][:, h-1].mean()) for k in S]} for h in hs}
        d[f"{mode}_lit_err_mean"] = {"mean": float(le.mean()), "ci": boot(le.mean(1)),
                                    "seeds": [float(seeds[k][f"{mode}_lit_err"].mean()) for k in S]}
        fm = []
        for k in S:
            fo = seeds[k][f"{mode}_frame_ok"]; fm.append(np.where(fo.all(1), 65, (~fo).argmax(1) + 1))
        fm = np.array(fm)  # [seeds, E]
        d[f"{mode}_first_mistake"] = {"median": float(np.median(fm)), "seed_medians": [float(np.median(x)) for x in fm],
                                      "share_perfect_64": float((fm == 65).mean()), "mean": float(fm.mean()),
                                      "ci_mean": boot(fm.mean(0))}
        for kind in ("all", "obj", "solid"):
            for lo, hi in BINS:
                key = f"{mode}_relit_{kind}_{lo}_{hi}"
                ok = np.sum([seeds[k][key + "_ok"] for k in S], 0).astype(float); n = np.sum([seeds[k][key + "_n"] for k in S], 0).astype(float)
                d[key] = {"acc": float(ok.sum() / n.sum()), "ci": boot_ratio(ok, n), "cells_per_seed": int(n.sum() / len(S)),
                          "seeds": [float(seeds[k][key + "_ok"].sum() / seeds[k][key + "_n"].sum()) for k in S]}
    out["arms"][arm] = d
for p in glob.glob("eval_K*_seed*.json"):
    j = json.load(open(p)); out.setdefault("runs", {})[j["name"]] = {"params": j["params"], "train_time_s": round(j["train_time_s"], 1)}
json.dump(out, open("results.json", "w"))
for arm, d in out["arms"].items():
    print(arm, d["seeds"], "tf mean", round(d["tf_lit_err_mean"]["mean"], 4), "ro h10/32/64",
          [round(d["ro_lit_err_at"][h]["mean"], 3) for h in (10, 32, 64)], "agent h64", round(d["ro_agent_ok_at"][64]["mean"], 3),
          "first mistake", d["ro_first_mistake"]["median"], d["ro_first_mistake"]["seed_medians"],
          "obj relit tf", [round(d[f"tf_relit_obj_{lo}_{hi}"]["acc"], 2) for lo, hi in BINS],
          "obj relit ro", [round(d[f"ro_relit_obj_{lo}_{hi}"]["acc"], 2) for lo, hi in BINS])
