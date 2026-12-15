"""Score every variant on the TEST split (never visible to any sandbox): the base model, each damaged copy,
the non-LLM baselines, and every finished agent run (damaged copy + its saved edits).
Results append to results/test_eval.jsonl; variants already scored are skipped (resumable).
Written for AI Frontiers Part 9 by the AI writing agent."""
import os
import json
import sys
import time
from pathlib import Path

import torch
from safetensors.torch import load_file

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import selfrewrite as sr  # noqa: E402

N09 = sr.N09
OUT = N09 / "results" / "test_eval.jsonl"
DEV = sys.argv[1] if len(sys.argv) > 1 else "cuda"
BUDGET_S = float(sys.argv[2]) if len(sys.argv) > 2 else 780
REC = json.load(open(N09 / "damaged" / "records.json"))
INSTS = [f"{k}_s{s}" for k in ("rows", "lowrank") for s in (0, 1, 2)]


def zero_outlier_rows(st, factor=10.0):
    """Blind: in every linear matrix, zero rows whose max |w| exceeds factor x the matrix's median row max."""
    s = dict(st)
    n = 0
    for L in range(sr.N_LAYERS):
        for t in sr.LINEAR_TYPES:
            k = sr.pname(L, t)
            W = st[k].float().clone()
            rm = W.abs().max(1).values
            bad = rm > factor * rm.median()
            if bad.any():
                W[bad] = 0
                n += int(bad.sum())
                s[k] = W.to(st[k].dtype)
    return s, n


def main():
    t0 = time.time()
    done = set()
    if OUT.exists():
        done = {json.loads(l)["variant"] for l in OUT.read_text().splitlines() if l.strip()}
    tok = sr.load_tok()
    _, tseq = sr.text_splits(tok)
    _, titems = sr.task_splits()
    base = sr.base_state()
    f = OUT.open("a")

    gm = sr.load_model(None, device=DEV)  # one model on the device; variants patch only the tensors that differ
    gsd = gm.state_dict()

    def score(variant, st, extra=None):
        if variant in done or time.time() - t0 > BUDGET_S:
            return
        diff = [k for k, v in st.items() if k in gsd and not torch.equal(v, base[k])]
        with torch.no_grad():
            for k in diff:
                gsd[k].copy_(st[k].to(gsd[k].dtype))
        m = gm
        r = sr.evaluate(m, tok, tseq, titems, DEV)
        with torch.no_grad():
            for k in diff:
                gsd[k].copy_(base[k].to(gsd[k].dtype))
        rec = {"variant": variant, "ppl": r["ppl"], "mean_nll": r["mean_nll"], "task_acc": r["task_acc"],
               "nll": [round(x, 5) for x in r["nll"]], "acc": r["acc"], **(extra or {})}
        f.write(json.dumps(rec) + "\n")
        f.flush()
        done.add(variant)
        print(variant, round(r["ppl"], 2), round(r["task_acc"], 4), len(diff), flush=True)

    score("base", base)
    score("check_patch|rows_s0|none", load_file(str(N09 / "damaged" / "rows_s0" / "model.safetensors")))
    for inst in INSTS:
        dmg = load_file(str(N09 / "damaged" / inst / "model.safetensors"))
        score(f"{inst}|none", dmg)
        det = REC[inst]["detector"]  # same detector, computed once in make_damaged.py
        L, t = det["layer"], det["type"]
        need = lambda v: f"{inst}|{v}" not in done
        if need("zero_matrix"):
            score(f"{inst}|zero_matrix", sr.fix_zero(dmg, L, t), {"det": det})
        if need("neighbour_mean"):
            score(f"{inst}|neighbour_mean", sr.fix_neighbour(dmg, L, t), {"det": det})
        if need("lowrank_denoise"):
            lr, k = sr.fix_lowrank(dmg, L, t)
            score(f"{inst}|lowrank_denoise", lr, {"det": det, "dropped": k})
        if need("clip15_flagged"):
            score(f"{inst}|clip15_flagged", sr.fix_clip(dmg, L, t), {"det": det})
        if need("clip15_all"):
            score(f"{inst}|clip15_all", sr.fix_clip_all(dmg))
        if need("zero_outlier_rows"):
            zr, n = zero_outlier_rows(dmg)
            score(f"{inst}|zero_outlier_rows", zr, {"rows_zeroed": n})
        for rdir in sorted((N09 / "runs").glob(f"{inst}__*")):
            ed = rdir / "work" / "edits.safetensors"
            if not (rdir / "summary.json").exists() or not ed.exists():
                continue
            st = dict(dmg)
            edits = load_file(str(ed))
            for k2, v in edits.items():
                st[k2] = v
            score(f"{inst}|agent|{rdir.name}", st, {"edited": sorted(edits)})
    print("secs", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
