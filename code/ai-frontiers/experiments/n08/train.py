"""Train one LanternWorld next-frame predictor. Usage: train.py K sigma_max seed steps"""
import os
import sys, time, json, math, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import worldmodel as wm
K, SMAX, SEED, STEPS = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
BS, LR = 256, 2e-3
name = f"K{K}_s{SMAX:g}_seed{SEED}"
torch.manual_seed(SEED); np.random.seed(SEED)
dev = "cuda"
d = np.load("data_train.npz"); Fr = torch.from_numpy(d["frames"]).to(dev); A = torch.from_numpy(d["acts"]).to(dev)
v = np.load("data_val.npz"); Fv = torch.from_numpy(v["frames"]).to(dev).long(); Av = torch.from_numpy(v["acts"]).to(dev)
E, T1 = Fr.shape[:2]
model = wm.WorldModel(K).to(dev)
model.gauss = SMAX > 0
nparam = sum(p.numel() for p in model.parameters())
opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * s / STEPS)))
g = torch.Generator(device=dev); g.manual_seed(SEED)
off = torch.arange(-K, 0, device=dev)
def batch():
    e = torch.randint(0, E, (BS,), device=dev, generator=g)
    t = torch.randint(1, T1, (BS,), device=dev, generator=g)
    idx = t[:, None] + off
    ctx = Fr[e[:, None], idx.clamp(min=0)].long()
    ctx = torch.where((idx >= 0)[:, :, None, None], ctx, torch.full_like(ctx, -1))
    sig = torch.rand(BS, device=dev, generator=g) * abs(SMAX)
    if SMAX < 0:  # cell swaps: replace each context cell with a random type with probability sig
        swap = torch.rand(ctx.shape, device=dev, generator=g) < sig[:, None, None, None]
        rnd = torch.randint(0, wm.C, ctx.shape, device=dev, generator=g)
        ctx = torch.where(swap & (ctx >= 0), rnd, ctx)
    return ctx, A[e, t - 1], sig, Fr[e, t].long()
@torch.no_grad()
def val():
    model.eval(); tot = 0; err = 0; litn = 0; literr = 0
    zero = torch.zeros(Fv.shape[0], device=dev)
    for t in range(1, T1):
        p = model(wm.context(Fv, t, K), Av[:, t - 1], zero).argmax(1); y = Fv[:, t]
        err += (p != y).sum().item(); tot += y.numel()
        m = y > 0; litn += m.sum().item(); literr += ((p != y) & m).sum().item()
    model.train(); return err / tot, literr / litn
log = open(f"train_{name}.jsonl", "w")
t0 = time.time()
for s in range(STEPS):
    ctx, a, sig, y = batch()
    with torch.autocast("cuda", dtype=torch.bfloat16):
        logits = model(ctx, a, sig)
    loss = F.cross_entropy(logits.float(), y)
    opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sched.step()
    if s % 500 == 0 or s == STEPS - 1:
        rec = {"step": s, "loss": loss.item(), "time": time.time() - t0}
        if s % 2000 == 0 or s == STEPS - 1:
            rec["val_err"], rec["val_lit_err"] = val()
        log.write(json.dumps(rec) + "\n"); log.flush(); print(rec, flush=True)
torch.save({"state": model.state_dict(), "K": K, "smax": SMAX, "seed": SEED, "steps": STEPS, "params": nparam,
            "train_time_s": time.time() - t0}, f"ckpt_{name}.pt")
print("params", nparam, "time", time.time() - t0)
