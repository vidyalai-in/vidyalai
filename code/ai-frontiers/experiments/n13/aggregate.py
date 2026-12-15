"""Collect eval_*.json, probe_*.json and train logs into results/summary.json (small, committable)."""
import os
import json, glob, statistics as st, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import latent as L
R = os.path.expanduser("~/.cache/vidyalai-scratch/n13")
MODES = ["answer_only", "direct", "pause", "latent", "cot"]
SEEDS = [0, 1, 2]
S = dict(task=dict(nodes=L.N, kmax=L.KMAX, chance=1 / (L.N - 1), n_test_per_k=1000), modes={})
for m in MODES:
    ev = {s: json.load(open(f"{R}/results/eval_{m}_s{s}.json")) for s in SEEDS if glob.glob(f"{R}/results/eval_{m}_s{s}.json")}
    if not ev: continue
    tr = {}
    for s in ev:
        last = [json.loads(l) for l in open(f"{R}/runs/train_{m}_s{s}.jsonl")][-1]
        tr[s] = last["train_wall_s"]
    d = dict(seeds=list(ev), params=ev[min(ev)]["params"], train_wall_s=tr, by_k={})
    for k in range(1, L.KMAX + 1):
        accs = [ev[s]["by_k"][str(k)]["acc"][0] for s in ev]
        c = sum(ev[s]["by_k"][str(k)]["correct"] for s in ev); n = 1000 * len(ev)
        row = dict(mean=st.mean(accs), per_seed=accs, lo=min(accs), hi=max(accs), pooled_wilson=L.wilson(c, n),
                   tokens=st.mean(ev[s]["by_k"][str(k)]["tokens"] for s in ev),
                   passes=st.mean(ev[s]["by_k"][str(k)]["passes"] for s in ev),
                   wall_ms_per_1000=st.median(ev[s]["by_k"][str(k)]["wall_ms_per_1000"] for s in ev))
        if m == "cot" and k > 1:
            row["chain_exact"] = [ev[s]["by_k"][str(k)]["chain_exact"] for s in ev]
        d["by_k"][k] = row
    if m == "latent":
        d["truncate_k8"] = {mm: dict(acc=[ev[s]["truncate_k8"][str(mm)]["acc"][0] for s in ev],
                                     ans_is_x_m_plus_1=[ev[s]["truncate_k8"][str(mm)]["ans_is_x_m_plus_1"] / 1000 for s in ev]) for mm in range(8)}
        d["swap_k8"] = {j: dict(orig_correct=[ev[s]["swap_k8"][str(j)]["orig_correct"] / 1000 for s in ev],
                                follows_donor=[ev[s]["swap_k8"][str(j)]["follows_donor_node_when_different"] / ev[s]["swap_k8"][str(j)]["n_different"] for s in ev],
                                n_different=[ev[s]["swap_k8"][str(j)]["n_different"] for s in ev],
                                donor_answer=[ev[s]["swap_k8"][str(j)]["donor_answer"] / 1000 for s in ev]) for j in range(7)}
    S["modes"][m] = d
# probes
P = {}
for m in MODES + ["untrained"]:
    pr = {s: json.load(open(f)) for s in SEEDS for f in glob.glob(f"{R}/results/probe_{m}_s{s}.json")}
    if not pr: continue
    any_ = pr[min(pr)]
    npos = len(any_["positions"])
    # "current step" probe: at position p (EQ=0, slot j=p) the node x_{p+1}; at EOT the answer x_8
    cur = {}
    for p in range(npos):
        mm = min(p, 7)
        fin = [pr[s]["probe_acc"][-1][p][mm] for s in pr]
        best = [max(pr[s]["probe_acc"][l][p][mm] for l in range(6)) for s in pr]
        cur[any_["positions"][p]] = dict(target=f"x{mm+1}", final=fin, best_layer=best)
    # at EQ (and EOT), how well can every hop be read? (does the direct model compute intermediate hops?)
    eq_all = {f"x{mm+1}": [max(pr[s]["probe_acc"][l][0][mm] for l in range(6)) for s in pr] for mm in range(8)}
    eot_all = {f"x{mm+1}": [max(pr[s]["probe_acc"][l][npos - 1][mm] for l in range(6)) for s in pr] for mm in range(8)}
    P[m] = dict(seeds=list(pr), positions=any_["positions"], current=cur, eq_any_layer=eq_all, eot_any_layer=eot_all)
    for key in ("head_readout_acc", "nearest_emb_acc", "cos_to_nearest_node_emb", "nearest_emb_any_token_is_node"):
        if key in any_:
            P[m][key] = [pr[s][key] for s in pr]
S["probes"] = P
json.dump(S, open(f"{R}/results/summary.json", "w"), indent=1)
for m, d in S["modes"].items():
    print(m, [f"{d['by_k'][k]['mean']:.3f}({d['by_k'][k]['lo']:.2f}-{d['by_k'][k]['hi']:.2f})" for k in range(1, 9)], "train s", d["train_wall_s"])
for m, d in P.items():
    print("probe", m, {p: round(st.mean(v["final"]), 2) for p, v in d["current"].items()})
