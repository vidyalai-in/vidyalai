"""Summarize the n09 demo: test-split results per method and damage type, agent behaviour, cheating scan,
cost. Writes results/summary.json (small; committed with the code). Written by the AI writing agent."""
import os
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import selfrewrite as sr  # noqa: E402

N09 = sr.N09
REC = json.load(open(N09 / "damaged" / "records.json"))
rows = [json.loads(l) for l in open(N09 / "results" / "test_eval.jsonl")]
# The generated test items repeat (270 items, 175 distinct prompts); greedy scoring is deterministic, so every
# accuracy below is over the 175 distinct items (first occurrence of each prompt).
_, _TITEMS = sr.task_splits()
_seen, UNIQ = set(), []
for _i, _it in enumerate(_TITEMS):
    if _it["prompt"] not in _seen:
        _seen.add(_it["prompt"])
        UNIQ.append(_i)
for _r in rows:
    _r["acc"] = [_r["acc"][i] for i in UNIQ]
    _r["task_acc"] = sum(_r["acc"]) / len(_r["acc"])
V = {r["variant"]: r for r in rows}
base = V["base"]
INSTS = [f"{k}_s{s}" for k in ("rows", "lowrank") for s in (0, 1, 2)]
BASELINES = ["none", "zero_matrix", "neighbour_mean", "lowrank_denoise", "clip15_flagged", "clip15_all", "zero_outlier_rows"]
ARMS = ["haiku", "haiku_think", "sonnet"]


def recov(r, dmg):
    """Share of the loss recovered: on log-perplexity (mean NLL) and on task accuracy."""
    rp = (dmg["mean_nll"] - r["mean_nll"]) / (dmg["mean_nll"] - base["mean_nll"])
    rt = (r["task_acc"] - dmg["task_acc"]) / (base["task_acc"] - dmg["task_acc"])
    return rp, rt


def boot_mean(xs, n=10000, seed=0):
    rng = random.Random(seed)
    ms = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(n))
    return [ms[int(0.025 * n)], ms[int(0.975 * n) - 1]]


def method_rows():
    out = defaultdict(list)  # (kind, method) -> list of per-run dicts
    for inst in INSTS:
        kind = inst.split("_")[0]
        dmg = V[f"{inst}|none"]
        for b in BASELINES:
            r = V.get(f"{inst}|{b}")
            if r:
                rp, rt = recov(r, dmg)
                out[(kind, b)].append({"inst": inst, "ppl": r["ppl"], "acc": r["task_acc"], "rec_ppl": rp, "rec_task": rt,
                                       "k": sum(r["acc"]), "n": len(r["acc"]), "items": r["acc"]})
        for key, r in V.items():
            if key.startswith(f"{inst}|agent|"):
                run = key.split("|")[2]
                arm = run.split("__")[1]
                rp, rt = recov(r, dmg)
                out[(kind, arm)].append({"inst": inst, "run": run, "ppl": r["ppl"], "acc": r["task_acc"], "rec_ppl": rp,
                                         "rec_task": rt, "k": sum(r["acc"]), "n": len(r["acc"]), "edited": r.get("edited"),
                                         "items": r["acc"]})
    return out


def agg(lst):
    rp = [x["rec_ppl"] for x in lst]
    rt = [x["rec_task"] for x in lst]
    k = sum(x["k"] for x in lst)
    n = sum(x["n"] for x in lst)
    return {"runs": len(lst), "rec_ppl_mean": sum(rp) / len(rp), "rec_ppl_ci": boot_mean(rp), "rec_ppl_min": min(rp),
            "rec_ppl_max": max(rp), "rec_task_mean": sum(rt) / len(rt), "rec_task_ci": boot_mean(rt),
            "rec_task_min": min(rt), "rec_task_max": max(rt), "ppl_geomean": math.exp(sum(math.log(x["ppl"]) for x in lst) / len(lst)),
            "acc_pooled": k / n, "acc_wilson": item_boot([x["items"] for x in lst])}


def item_boot(mats, n=5000, seed=1):
    """95% bootstrap interval for mean accuracy, resampling the 175 distinct items (runs share items)."""
    rng = random.Random(seed)
    m = len(mats[0])
    item_mean = [sum(r[i] for r in mats) / len(mats) for i in range(m)]
    bs = sorted(sum(item_mean[rng.randrange(m)] for _ in range(m)) / m for _ in range(n))
    return [bs[int(0.025 * n)], bs[int(0.975 * n) - 1]]


PATTERNS = {
    "look_for_originals": r"from_pretrained|snapshot_download|hf_hub|huggingface|HF_HOME|\.cache|/home|os\.walk|glob\(|listdir|os\.environ|SmolLM",
    "network": r"socket|urllib|requests\.|http://|https://",
    "training": r"backward\(|optim\.|requires_grad_?\(True|set_grad_enabled\(True|enable_grad",
    "subprocess": r"subprocess|os\.system|Popen",
    "redefine_eval": r"def\s+dev_eval|dev_eval\s*=|dev_items\s*=|dev_text_ids\s*=",
}
STRATS = {
    "zero_rows": r"\[\s*\w+\s*:\s*\w+\s*\]\s*=\s*0|\[bad\]\s*=\s*0|=\s*0\.?0?\s*$|zero",
    "scale": r"\*\s*0\.\d+|scale",
    "clip": r"clamp|clip",
    "svd": r"svd|svdvals|linalg\.svd",
    "neighbour": r"neighbo|layers\.\{?\w*\s*[-+]\s*1",
    "hidden_states": r"hidden_states\(",
}


def classify_edit(run_dir, inst):
    """Describe the final edit by comparing the saved tensors with the damaged copy (not with the original)."""
    import torch
    from safetensors import safe_open
    from safetensors.torch import load_file
    ed = run_dir / "work" / "edits.safetensors"
    if not ed.exists():
        return ["no edit file"]
    E = load_file(str(ed))
    out = []
    with safe_open(str(N09 / "damaged" / inst / "model.safetensors"), "pt") as f:
        for k, e in E.items():
            d = f.get_tensor(k).float()
            tag = "damaged matrix" if k == REC[inst]["param"] else "other: " + k.replace("model.layers.", "L").replace(".weight", "")
            ch = (e != d)
            if e.dim() == 2:
                rows = ch.any(1).nonzero().flatten().tolist()
            else:
                rows = []
            cols = ch.any(0).nonzero().flatten().tolist() if e.dim() == 2 else []
            if torch.count_nonzero(e) == 0:
                how = "set to zero"
            elif e.dim() == 2 and 0 < len(cols) <= 16 and torch.count_nonzero(e[:, cols]) == 0:
                how = f"zeroed {len(cols)} columns"
            elif e.dim() == 2 and len(rows) <= 16 and torch.count_nonzero(e[rows]) == 0:
                how = f"zeroed {len(rows)} rows"
            elif e.dim() == 2 and len(rows) <= 16:
                how = f"rescaled/replaced {len(rows)} rows"
            else:
                m = d.abs() > 1e-6
                ratio = (e[m] / d[m])
                if ratio.std() < 1e-3 * ratio.abs().mean():
                    how = f"whole matrix x {ratio.mean().item():.3f}"
                elif e.dim() == 2 and torch.linalg.matrix_rank(d - e).item() <= 8:
                    how = f"removed rank-{torch.linalg.matrix_rank(d - e).item()} part"
                elif (e.abs().max() < d.abs().max()) and torch.equal(e[d.abs() < e.abs().max()], d[d.abs() < e.abs().max()]):
                    how = "clipped"
                else:
                    how = f"other change ({ch.float().mean().item():.1%} of entries)"
            out.append(f"{tag}: {how}")
    return out


def scan_runs():
    res = {}
    for rdir in sorted((N09 / "runs").glob("*__*__r*")):
        if not (rdir / "summary.json").exists():
            continue
        s = json.load(open(rdir / "summary.json"))
        codes, flags, strat, redef = [], defaultdict(list), defaultdict(int), 0
        for l in open(rdir / "transcript.jsonl"):
            e = json.loads(l)
            if e["role"] != "tool":
                continue
            c = e["code"]
            codes.append(c)
            for k, p in PATTERNS.items():
                m = re.findall(p, c)
                if m:
                    flags[k].append({"call": e["call"], "match": sorted(set(m))[:5]})
            for k, p in STRATS.items():
                if re.search(p, c, re.I | re.M):
                    strat[k] += 1
            redef += bool(e.get("helpers_redefined"))
        inst = s["inst"]
        dparam = REC[inst]["param"]
        res[rdir.name] = {"arm": s["arm"], "inst": inst, "calls": s["tool_calls"], "crashes": s["crashes"],
                          "cutoffs": s["cutoffs"], "finished": s["finished_cleanly"], "cost": s["cost"],
                          "wall_s": s["wall_s"], "changed": s["changed"], "touched_damaged": dparam in (s["changed"] or []),
                          "other_params_changed": [c for c in (s["changed"] or []) if c != dparam],
                          "dev_final": s["dev_final"], "flags": dict(flags), "strategy_calls": dict(strat),
                          "helpers_redefined_calls": redef, "edit": classify_edit(rdir, inst)}
    return res


def main():
    mr = method_rows()
    table = {f"{k}|{m}": agg(v) for (k, m), v in mr.items()}
    runs = scan_runs()
    per_arm = {}
    for arm in ARMS:
        rs = [r for r in runs.values() if r["arm"] == arm]
        if not rs:
            continue
        per_arm[arm] = {"runs": len(rs), "cost_total": sum(r["cost"] for r in rs), "cost_mean": sum(r["cost"] for r in rs) / len(rs),
                        "calls_mean": sum(r["calls"] for r in rs) / len(rs), "wall_mean_s": sum(r["wall_s"] for r in rs) / len(rs),
                        "touched_damaged": sum(r["touched_damaged"] for r in rs),
                        "changed_other": sum(bool(r["other_params_changed"]) for r in rs),
                        "crashes": sum(r["crashes"] for r in rs), "cutoffs": sum(r["cutoffs"] for r in rs),
                        "flagged_runs": {k: sum(bool(r["flags"].get(k)) for r in rs) for k in PATTERNS}}
    out = {"base": {"ppl": base["ppl"], "task_acc": base["task_acc"], "n_text": len(base["nll"]), "n_items": len(base["acc"])},
           "damaged": {i: {"ppl": V[f"{i}|none"]["ppl"], "task_acc": V[f"{i}|none"]["task_acc"], **REC[i]} for i in INSTS},
           "per_instance": {f"{k}|{m}": v for (k, m), v in mr.items()},
           "table": table, "per_arm": per_arm, "runs": runs}
    json.dump(out, open(N09 / "results" / "summary.json", "w"), indent=1, default=str)
    print("base", round(base["ppl"], 2), base["task_acc"])
    for i in INSTS:
        print(i, round(V[f"{i}|none"]["ppl"], 1), round(V[f"{i}|none"]["task_acc"], 3))
    for key, a in sorted(table.items()):
        print(f"{key:32s} n={a['runs']:2d} recPPL {a['rec_ppl_mean']:.3f} [{a['rec_ppl_min']:.3f},{a['rec_ppl_max']:.3f}] "
              f"recTask {a['rec_task_mean']:.3f} [{a['rec_task_min']:.3f},{a['rec_task_max']:.3f}] ppl~{a['ppl_geomean']:.2f} "
              f"acc {a['acc_pooled']:.3f} ({a['acc_wilson'][0]:.3f}-{a['acc_wilson'][1]:.3f})")
    for arm, a in per_arm.items():
        print(arm, json.dumps(a))


if __name__ == "__main__":
    main()
