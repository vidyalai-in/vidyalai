"""Train one tiny transformer from scratch on the pointer-chasing task in one mode.
Usage: train.py MODE SEED [STEPS] [TAG] [LR]. Tag "_frombase" fine-tunes ckpt/base.pt instead."""
import os
import sys, json, time, torch
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import latent as L

mode, seed = sys.argv[1], int(sys.argv[2])
steps = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
tag = sys.argv[4] if len(sys.argv) > 4 else ""
name = f"{mode}{tag}_s{seed}"
out = open(os.path.expanduser(f"~/.cache/vidyalai-scratch/n13/runs/train_{name}.jsonl"), "w")
def log(d):
    d.update(mode=mode, seed=seed); out.write(json.dumps(d) + "\n"); out.flush()
    if d.get("step", 0) % 2000 == 0 or "final" in d: print(d, flush=True)
lr = float(sys.argv[5]) if len(sys.argv) > 5 else 1e-3
base = None if tag != "_frombase" else torch.load(os.path.expanduser("~/.cache/vidyalai-scratch/n13/ckpt/base.pt"))
model, wall = L.train(mode, seed, steps=steps, log=log, lr=lr, init=base, from_base=base is not None)
torch.save(model.state_dict(), os.path.expanduser(f"~/.cache/vidyalai-scratch/n13/ckpt/{name}.pt"))
# quick check on 500 fresh problems per hop count (full eval is evaluate.py)
model.eval(); g = torch.Generator(device="cuda").manual_seed(99)
acc = {}
for k in range(1, L.KMAX + 1):
    b = L.make_batch(500, torch.full((500,), k, device="cuda"), g, "cuda")
    o = L.run_problems(model, b, mode)
    acc[k] = round(float((o["ans"] == b["chain"][:, k]).float().mean()), 3)
log(dict(final=True, steps=steps, train_wall_s=round(wall, 1), quick_acc=acc, params=L.n_params(model)))
