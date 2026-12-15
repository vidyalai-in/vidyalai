"""Evaluate trained checkpoints: accuracy by hop count (1,000 fresh problems per k, same problems for
every model), written tokens, forward positions, wall time, and for latent models two interventions:
fewer continuous thoughts than trained, and swapping one continuous thought with another problem's.
Usage: evaluate.py SEED [MODES...]  -> results/eval_<mode>_s<seed>.json"""
import os
import sys, json, time, statistics, torch
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import latent as L

seed = int(sys.argv[1]); modes = sys.argv[2:] or L.MODES
NT = 1000
R = os.path.expanduser("~/.cache/vidyalai-scratch/n13")

def problems(k, salt=0):
    g = torch.Generator(device="cuda").manual_seed(5000 + 17 * k + salt)  # fixed test set, never used in training
    return L.make_batch(NT, torch.full((NT,), k, device="cuda"), g, "cuda")

def timed(fn, reps=3):
    ts = []
    for _ in range(reps):
        torch.cuda.synchronize(); t = time.perf_counter(); o = fn(); torch.cuda.synchronize(); ts.append(time.perf_counter() - t)
    return o, statistics.median(ts)

for mode in modes:
    ck = f"{R}/ckpt/base.pt" if mode == "base" else f"{R}/ckpt/{mode}_s{seed}.pt"
    model = L.TinyGPT().cuda(); model.load_state_dict(torch.load(ck)); model.eval()
    res = dict(mode=mode, seed=seed, n_test=NT, params=L.n_params(model), by_k={})
    run_mode = "cot" if mode == "base" else mode
    for k in range(1, L.KMAX + 1):
        b = problems(k)
        o, wall = timed(lambda: L.run_problems(model, b, run_mode))
        corr = (o["ans"] == b["chain"][:, k])
        r = dict(correct=int(corr.sum()), acc=L.wilson(int(corr.sum()), NT), tokens=float(o["n_tok"].mean()),
                 passes=float(o["n_pass"].mean()), wall_ms_per_1000=round(1000 * wall, 2))
        if run_mode == "cot":
            W = o["written"][:, :k - 1]
            r["chain_exact"] = int(((W == b["chain"][:, 1:k]).all(1) & (o["written"][:, k - 1] == L.EOT)).sum()) if k > 1 else None
            r["n_tok_hist"] = {int(v): int(c) for v, c in zip(*torch.unique(o["n_tok"], return_counts=True))}
        res["by_k"][k] = r
    if mode == "latent":
        k = 8; b = problems(k)
        res["truncate_k8"] = {}
        for m in range(0, k):
            o = L.run_problems(model, b, mode, n_think=m)
            c = int((o["ans"] == b["chain"][:, k]).sum())
            # also: does the answer equal the node m+1 hops from the start (what m thoughts would reach in one more step)?
            res["truncate_k8"][m] = dict(correct=c, acc=L.wilson(c, NT),
                                       ans_is_x_m_plus_1=int((o["ans"] == b["chain"][:, m + 1]).sum()))
        # swap continuous thought j with the same slot from a different problem (donor = next problem in the batch)
        base = L.run_problems(model, b, mode)
        donor_b = problems(k, salt=1)
        donor = L.run_problems(model, donor_b, mode)
        res["swap_k8"] = {}
        perm = b["perm"]
        for j in range(k - 1):
            o = L.run_problems(model, b, mode, swap=(j, donor["lat"][:, j]))
            # if thought j is read as "the current node", the answer becomes f^(k-1-j) of the donor's node x'_{j+1}
            x = donor_b["chain"][:, j + 1]
            for _ in range(k - 1 - j):
                x = perm.gather(1, x[:, None])[:, 0]
            same_node = donor_b["chain"][:, j + 1] == b["chain"][:, j + 1]
            res["swap_k8"][j] = dict(orig_correct=int((o["ans"] == b["chain"][:, k]).sum()),
                                     follows_donor_node=int((o["ans"] == x).sum()),
                                     follows_donor_node_when_different=int(((o["ans"] == x) & ~same_node).sum()),
                                     n_different=int((~same_node).sum()),
                                     donor_answer=int((o["ans"] == donor_b["chain"][:, k]).sum()))
    json.dump(res, open(f"{R}/results/eval_{mode}_s{seed}.json", "w"), indent=1)
    print(mode, seed, {k: round(v["acc"][0], 3) for k, v in res["by_k"].items()}, flush=True)
    if mode == "latent":
        print(" truncate", {m: round(v["acc"][0], 3) for m, v in res["truncate_k8"].items()})
        print(" swap", {j: (v["orig_correct"], v["follows_donor_node_when_different"], v["n_different"]) for j, v in res["swap_k8"].items()})
