"""Evaluate checkpoints on the 500 test episodes. Usage: evalm.py ckpt1.pt [ckpt2.pt ...]
Writes eval_<name>.npz (per-episode arrays) and eval_<name>.json (summary)."""
import sys, json, numpy as np, torch
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import worldmodel as wm
import os; dev = os.environ.get("DEV", "cuda"); torch.set_num_threads(8)
d = np.load("data_test.npz"); Fr = torch.from_numpy(d["frames"]).to(dev).long(); A = torch.from_numpy(d["acts"]).to(dev)
E, T1 = Fr.shape[:2]; T = T1 - 1
# gap since a cell was last visible, for every (episode, t, cell): -1 if visible at t-1 or dark at t
vis = (Fr > 0).cpu().numpy()
gap = np.full(vis.shape, -1, np.int16)
last = np.zeros((E, 16, 16), np.int16)
for t in range(1, T1):
    relit = vis[:, t] & ~vis[:, t - 1]
    gap[:, t][relit] = (t - last - 1)[relit]
    last[vis[:, t]] = t
gap = torch.from_numpy(gap).to(dev)
BINS = [(1, 3), (4, 7), (8, 15), (16, 31), (32, 63)]
def per_episode(pred):
    """pred: [E, T+1, 16,16]. Returns dict of per-episode arrays."""
    y = Fr[:, 1:]; p = pred[:, 1:]; g = gap[:, 1:]
    wrong = p != y; lit = y > 0
    out = {}
    out["lit_err"] = ((wrong & lit).sum((2, 3)).float() / lit.sum((2, 3)).float()).cpu().numpy()  # [E, T]
    out["frame_ok"] = (~wrong.any(-1).any(-1)).cpu().numpy()  # [E, T]
    apos_t = (y == wm.AGENT).flatten(2).float().argmax(-1); apos_p = (p == wm.AGENT).flatten(2).float()
    out["agent_ok"] = ((apos_p.gather(2, apos_t.unsqueeze(-1)).squeeze(-1) > 0) & ((p == wm.AGENT).sum((2, 3)) == 1)).cpu().numpy()
    cont = lit & (Fr[:, :-1] > 0)
    out["cont_err"] = ((wrong & cont).sum((2, 3)).float() / cont.sum((2, 3)).clamp(min=1).float()).cpu().numpy()
    for kind, sel in [("all", lit), ("obj", (y == wm.BOX) | (y == wm.GEM)), ("solid", (y == wm.BOX) | (y == wm.GEM) | (y == wm.WALL))]:
        for lo, hi in BINS:
            m = sel & (g >= lo) & (g <= hi)
            out[f"relit_{kind}_{lo}_{hi}_n"] = m.sum((1, 2, 3)).cpu().numpy()
            out[f"relit_{kind}_{lo}_{hi}_ok"] = (m & ~wrong).sum((1, 2, 3)).cpu().numpy()
    return out
for path in sys.argv[1:]:
    ck = torch.load(path, map_location=dev)
    K = ck["K"]; name = path[5:-3]
    model = wm.WorldModel(K).to(dev); model.load_state_dict(ck["state"]); model.eval()
    zero = torch.zeros(E, device=dev)
    with torch.no_grad():
        tf = torch.full_like(Fr, -1); tf[:, 0] = Fr[:, 0]
        for t in range(1, T1):
            tf[:, t] = model(wm.context(Fr, t, K), A[:, t - 1], zero).argmax(1)
        ro = wm.rollout(model, Fr[:, 0], A, K)
    res = {}
    for mode, pred in [("tf", tf), ("ro", ro)]:
        for k, v in per_episode(pred).items():
            res[f"{mode}_{k}"] = v
    np.savez_compressed(f"eval_{name}.npz", **res, example_ro=ro[:4].cpu().numpy().astype(np.int8))
    s = {"name": name, "K": K, "smax": ck["smax"], "seed": ck["seed"], "params": ck["params"], "train_time_s": ck["train_time_s"]}
    for mode in ("tf", "ro"):
        s[f"{mode}_lit_err"] = float(res[f"{mode}_lit_err"].mean())
        for h in (1, 5, 10, 20, 32, 48, 64):
            s[f"{mode}_lit_err_h{h}"] = float(res[f"{mode}_lit_err"][:, h - 1].mean())
            s[f"{mode}_agent_ok_h{h}"] = float(res[f"{mode}_agent_ok"][:, h - 1].mean())
        fo = res[f"{mode}_frame_ok"]
        first_bad = np.where(fo.all(1), T + 1, (~fo).argmax(1) + 1)
        s[f"{mode}_first_mistake_median"] = float(np.median(first_bad))
        for kind in ("all", "obj", "solid"):
            for lo, hi in BINS:
                n = res[f"{mode}_relit_{kind}_{lo}_{hi}_n"].sum(); ok = res[f"{mode}_relit_{kind}_{lo}_{hi}_ok"].sum()
                s[f"{mode}_relit_{kind}_{lo}_{hi}"] = [int(ok), int(n)]
    json.dump(s, open(f"eval_{name}.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in s.items() if "relit_all" not in k and "solid" not in k}))
