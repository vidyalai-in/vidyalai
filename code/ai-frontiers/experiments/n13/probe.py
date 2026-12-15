"""Linear probes on the residual stream at k = 8 (7 thought slots). For every layer (embeddings, 4 blocks,
final norm) and every position from EQ to EOT, train one multinomial logistic-regression probe per
intermediate node x_1..x_8 (12 classes, chance 8.3%) on 4,000 problems and test on 1,000 others.
Also two training-free readouts of each continuous thought: the model's own output head, and the
nearest token embedding by cosine similarity (HybridAgent's readout).
Usage: probe.py SEED [MODES...]  (mode 'untrained' = random-init model run in latent mode)"""
import os
import sys, json, torch, torch.nn.functional as F
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import latent as L

seed = int(sys.argv[1]); modes = sys.argv[2:] or L.MODES
R = os.path.expanduser("~/.cache/vidyalai-scratch/n13")
k = 8; NTR, NTE = 4000, 1000

def feats(model, mode, n, salt):
    g = torch.Generator(device="cuda").manual_seed(777 + salt)
    b = L.make_batch(n, torch.full((n,), k, device="cuda"), g, "cuda")
    return L.states(model, b, "latent" if mode == "untrained" else mode), b["chain"]

def fit(Xtr, ytr, Xte, yte, steps=400):
    """Xtr [G, n, d], ytr [G, n] -> test accuracy [G]. One linear probe per group, trained jointly."""
    mu, sd = Xtr.mean(1, keepdim=True), Xtr.std(1, keepdim=True) + 1e-5
    Xtr, Xte = (Xtr - mu) / sd, (Xte - mu) / sd
    G, n, d = Xtr.shape
    W = torch.zeros(G, d, L.N, device="cuda", requires_grad=True); bias = torch.zeros(G, 1, L.N, device="cuda", requires_grad=True)
    opt = torch.optim.Adam([W, bias], lr=0.05)
    for _ in range(steps):
        logits = Xtr @ W + bias
        loss = F.cross_entropy(logits.reshape(-1, L.N), ytr.reshape(-1)) + 1e-3 * (W ** 2).sum() / G
        opt.zero_grad(); loss.backward(); opt.step()
    with torch.no_grad():
        return ((Xte @ W + bias).argmax(-1) == yte).float().mean(1)

for mode in modes:
    model = L.TinyGPT().cuda()
    if mode != "untrained":
        model.load_state_dict(torch.load(f"{R}/ckpt/{mode}_s{seed}.pt"))
    else:
        torch.manual_seed(100 + seed); model = L.TinyGPT().cuda()
    model.eval()
    Str, ctr = feats(model, mode, NTR, 0)      # [Lyr, B, P, d]
    Ste, cte = feats(model, mode, NTE, 1)
    Lyr, _, P, d = Str.shape
    # groups: (layer, position, target m)
    Xtr = Str.permute(0, 2, 1, 3).reshape(Lyr * P, NTR, d).repeat_interleave(k, 0)
    Xte = Ste.permute(0, 2, 1, 3).reshape(Lyr * P, NTE, d).repeat_interleave(k, 0)
    ytr = ctr[:, 1:k + 1].T.repeat(Lyr * P, 1)
    yte = cte[:, 1:k + 1].T.repeat(Lyr * P, 1)
    acc = torch.cat([fit(Xtr[i:i + 96], ytr[i:i + 96], Xte[i:i + 96], yte[i:i + 96]) for i in range(0, Xtr.shape[0], 96)])
    acc = acc.view(Lyr, P, k).cpu().tolist()   # acc[layer][position][m-1]
    out = dict(mode=mode, seed=seed, k=k, n_train=NTR, n_test=NTE, layers=["embed", "block1", "block2", "block3", "block4", "final_norm"],
               positions=["EQ"] + [f"slot{j}" for j in range(1, P - 1)] + ["EOT"], probe_acc=acc)
    if mode in ("latent", "untrained"):
        # training-free readouts of each continuous thought h (final-normed state at EQ+j, fed to slot j+1)
        with torch.no_grad():
            H = Ste[-1][:, :k - 1]                                     # [B, 7, d]
            head = model.head(H)[..., :L.N].argmax(-1)                 # own output head, node tokens only
            E = F.normalize(model.emb.weight[:L.N], dim=-1)
            near = (F.normalize(H, dim=-1) @ E.T).argmax(-1)
            near_all = (F.normalize(H, dim=-1) @ F.normalize(model.emb.weight, dim=-1).T).argmax(-1)
            gold = cte[:, 1:k]
            out["head_readout_acc"] = (head == gold).float().mean(0).cpu().tolist()
            out["nearest_emb_acc"] = (near == gold).float().mean(0).cpu().tolist()
            out["nearest_emb_any_token_is_node"] = (near_all < L.N).float().mean(0).cpu().tolist()
            out["cos_to_nearest_node_emb"] = (F.normalize(H, dim=-1) @ E.T).max(-1).values.mean(0).cpu().tolist()
    json.dump(out, open(f"{R}/results/probe_{mode}_s{seed}.json", "w"))
    fin = [round(acc[-1][p][p], 2) if p < k else None for p in range(P)]
    print(mode, seed, "final-layer probe for x_{p+1} at position p:", fin, flush=True)
    if "head_readout_acc" in out:
        print("  head", [round(x, 2) for x in out["head_readout_acc"]], "nearest", [round(x, 2) for x in out["nearest_emb_acc"]])
