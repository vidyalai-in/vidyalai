"""selfrewrite: shared helpers for AI Frontiers Part 9 (n09), "Language models can rewrite their own weights".

A small open model (SmolLM2-135M, Apache-2.0) is damaged reproducibly, then repaired either by simple
non-LLM baselines written for this article or by a Claude agent working in a sandboxed Python session
that only ever sees the damaged weights and a dev split. Everything here is written for this article by
the AI writing agent.

Damage types (one matrix per damaged copy):
  rows    8 consecutive rows of one layer's MLP down_proj overwritten with N(0, (lam*sigma)^2), sigma the
          matrix's own std (the paper's construction, arXiv 2611.21885 Eq. 4, at a smaller lam).
  lowrank a rank-4 perturbation added to one layer's attention o_proj, scaled to a multiple of the
          matrix's own spectral norm: no outlier entries, but 4 outlier singular values.

Evaluation: perplexity on held-out FineWeb text (ODC-By 1.0) and a script-graded pattern task
(continue a count, a weekday/month/letter sequence, or copy a word list), scored by teacher forcing:
an item is right if the greedy (argmax) token at every answer position is the answer token.
"""
import os
import json
import math
import random
from pathlib import Path

import torch

N09 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n09"))
MODEL_ID = "HuggingFaceTB/SmolLM2-135M"
MODEL_DIR = next(Path(os.path.expanduser("~/.cache/vidyalai-scratch/hf/hub/models--HuggingFaceTB--SmolLM2-135M/snapshots")).iterdir())
FINEWEB = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n03/data/fineweb_sample.jsonl"))

LINEAR_TYPES = ["self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj",
                "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"]
N_LAYERS = 30

# ---------------------------------------------------------------- task items
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
LETTERS = [chr(ord("A") + i) for i in range(26)]
WORDS = ("apple river stone cloud green table window yellow tiger music paper silver garden horse "
         "candle forest orange bridge winter pencil rocket ocean basket mirror planet thunder violet "
         "castle ladder copper desert falcon lemon marble needle pepper rabbit saddle tunnel velvet").split()


def make_items(seed, n):
    """n task items {family, prompt, answer}; answer starts with a space."""
    rng = random.Random(seed)
    fams = ["count1", "count2", "count10", "days", "months", "letters", "copy"]
    out = []
    while len(out) < n:
        f = fams[len(out) % len(fams)]
        if f.startswith("count"):
            step = {"count1": 1, "count2": 2, "count10": 10}[f]
            a = rng.randint(1, 60) * (1 if step < 10 else 10)
            seq = [a + i * step for i in range(5)]
            prompt, ans = ", ".join(map(str, seq[:4])) + ",", " " + str(seq[4])
        elif f in ("days", "months", "letters"):
            pool = {"days": DAYS, "months": MONTHS, "letters": LETTERS}[f]
            k = rng.randrange(len(pool) - 5) if f == "letters" else rng.randrange(len(pool))
            seq = [pool[(k + i) % len(pool)] for i in range(5)]
            prompt, ans = ", ".join(seq[:4]) + ",", " " + seq[4]
        else:
            ws = rng.sample(WORDS, 4)
            ex = rng.sample(WORDS, 4)
            prompt = f"Repeat the words.\nIn: {' '.join(ex)}\nOut: {' '.join(ex)}\nIn: {' '.join(ws)}\nOut:"
            ans = " " + " ".join(ws)
        out.append({"family": f, "prompt": prompt, "answer": ans})
    return out


def task_splits():
    dev = make_items(101, 140)
    seen = {d["prompt"] for d in dev}
    test = [t for t in make_items(202, 520) if t["prompt"] not in seen][:350]
    return dev, test


# ---------------------------------------------------------------- text splits
def text_splits(tok, dev_n=24, test_n=200, dev_len=128, test_len=256):
    """Token id lists from FineWeb docs: dev from docs 0-2999, test from docs 6000-11999 (disjoint)."""
    dev, test = [], []
    with FINEWEB.open() as f:
        for i, line in enumerate(f):
            if i < 3000 and len(dev) < dev_n:
                ids = tok(json.loads(line)["text"])["input_ids"]
                if len(ids) >= dev_len + 1:
                    dev.append(ids[:dev_len + 1])
            elif i >= 6000 and len(test) < test_n:
                ids = tok(json.loads(line)["text"])["input_ids"]
                if len(ids) >= test_len + 1:
                    test.append(ids[:test_len + 1])
            if len(dev) >= dev_n and len(test) >= test_n:
                break
    return dev, test


# ---------------------------------------------------------------- evaluation
@torch.no_grad()
def seq_nll(model, seqs, bs=8, device="cpu"):
    """Per-sequence mean next-token NLL (nats). Non-finite logits count as a large loss."""
    out = []
    for i in range(0, len(seqs), bs):
        x = torch.tensor(seqs[i:i + bs], device=device)
        logits = model(x[:, :-1]).logits.float()
        logits = torch.nan_to_num(logits, nan=0.0, posinf=1e4, neginf=-1e4)
        lp = torch.log_softmax(logits, -1).gather(-1, x[:, 1:, None])[..., 0]
        out += (-lp.mean(1)).tolist()
    return out


@torch.no_grad()
def task_correct(model, tok, items, device="cpu", bs=16):
    """Per-item 0/1 by teacher forcing: argmax equals the answer token at every answer position."""
    res = []
    enc = []
    for it in items:
        p = tok(it["prompt"])["input_ids"]
        a = tok(it["answer"])["input_ids"]
        enc.append((p, a))
    for i in range(0, len(enc), bs):
        chunk = enc[i:i + bs]
        L = max(len(p) + len(a) for p, a in chunk)
        x = torch.zeros(len(chunk), L, dtype=torch.long)
        for j, (p, a) in enumerate(chunk):
            ids = p + a
            x[j, :len(ids)] = torch.tensor(ids)  # right-pad; causal model ignores the pad tail
        logits = model(x.to(device)).logits.float()
        pred = logits.argmax(-1).cpu()
        for j, (p, a) in enumerate(chunk):
            ok = all(int(pred[j, len(p) - 1 + k]) == a[k] for k in range(len(a)))
            res.append(int(ok))
    return res


def evaluate(model, tok, seqs, items, device="cpu"):
    nll = seq_nll(model, seqs, device=device)
    acc = task_correct(model, tok, items, device=device)
    m = sum(nll) / len(nll)
    return {"ppl": math.exp(m), "mean_nll": m, "task_acc": sum(acc) / len(acc), "nll": nll, "acc": acc}


# ---------------------------------------------------------------- model io
def load_model(state=None, device="cpu", dtype=torch.float32):
    from transformers import AutoModelForCausalLM
    m = AutoModelForCausalLM.from_pretrained(MODEL_DIR, dtype=dtype)
    if state is not None:
        sd = m.state_dict()
        with torch.no_grad():
            for k, v in state.items():
                if k in sd:
                    sd[k].copy_(v.to(dtype))
    return m.to(device).eval()


def load_tok():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(MODEL_DIR)


def base_state():
    from safetensors.torch import load_file
    return load_file(str(MODEL_DIR / "model.safetensors"))


def pname(layer, typ):
    return f"model.layers.{layer}.{typ}.weight"


# ---------------------------------------------------------------- damage
def damage(state, kind, seed, lam=None):
    """Return (damaged_state, record). The record is kept outside every sandbox."""
    g = torch.Generator().manual_seed(1000 + seed)
    rng = random.Random(seed * 7 + (0 if kind == "rows" else 3))
    st = dict(state)
    if kind == "rows":
        layer = rng.randrange(6, 24)
        name = pname(layer, "mlp.down_proj")
        W = st[name].float().clone()
        r0 = rng.randrange(0, W.shape[0] - 8)
        lam = lam or 100.0
        sigma = W.std().item()
        W[r0:r0 + 8] = torch.randn(8, W.shape[1], generator=g) * lam * sigma
        rec = {"kind": kind, "seed": seed, "param": name, "layer": layer, "rows": [r0, r0 + 8],
               "lam": lam, "sigma": sigma}
    elif kind == "lowrank":
        layer = rng.randrange(6, 24)
        name = pname(layer, "self_attn.o_proj")
        W = st[name].float().clone()
        k = 4
        U, _ = torch.linalg.qr(torch.randn(W.shape[0], k, generator=g))
        V, _ = torch.linalg.qr(torch.randn(W.shape[1], k, generator=g))
        s1 = torch.linalg.matrix_norm(W, ord=2).item()
        lam = lam or 40.0
        W = W + lam * s1 * (U @ V.T)
        rec = {"kind": kind, "seed": seed, "param": name, "layer": layer, "rank": k, "lam": lam,
               "spectral_norm": s1}
    else:
        raise ValueError(kind)
    st[name] = W.to(state[name].dtype)
    return st, rec


# ---------------------------------------------------------------- non-LLM baselines
def matrix_stats(st):
    """Per linear matrix: max|w|/median|w|, Frobenius norm, top singular value."""
    rows = []
    for L in range(N_LAYERS):
        for t in LINEAR_TYPES:
            W = st[pname(L, t)].float()
            a = W.abs()
            rows.append({"layer": L, "type": t, "maxmed": (a.max() / a.median()).item(),
                         "fro": W.norm().item(), "s1": torch.linalg.matrix_norm(W, ord=2).item()})
    return rows


def detect(st):
    """Flag the matrix whose log-statistic is most extreme vs the same type in other layers
    (robust z-score with median and MAD, max over the three statistics)."""
    rows = matrix_stats(st)
    best = None
    for t in LINEAR_TYPES:
        grp = [r for r in rows if r["type"] == t]
        for key in ("maxmed", "fro", "s1"):
            v = torch.tensor([math.log(r[key]) for r in grp])
            med = v.median()
            mad = (v - med).abs().median() + 1e-6
            z = (v - med) / (1.4826 * mad)
            i = int(z.argmax())
            if best is None or z[i] > best[0]:
                best = (float(z[i]), grp[i]["layer"], t, key)
    return {"z": best[0], "layer": best[1], "type": best[2], "stat": best[3]}


def fix_zero(st, layer, typ):
    s = dict(st)
    s[pname(layer, typ)] = torch.zeros_like(st[pname(layer, typ)])
    return s


def fix_neighbour(st, layer, typ):
    s = dict(st)
    nb = [l for l in (layer - 1, layer + 1) if 0 <= l < N_LAYERS]
    s[pname(layer, typ)] = torch.stack([st[pname(l, typ)].float() for l in nb]).mean(0).to(st[pname(layer, typ)].dtype)
    return s


def fix_lowrank(st, layer, typ):
    """Drop singular components above 1.5x the largest top singular value of the same type elsewhere."""
    s = dict(st)
    W = st[pname(layer, typ)].float()
    tau = 1.5 * max(torch.linalg.matrix_norm(st[pname(l, typ)].float(), ord=2).item()
                    for l in range(N_LAYERS) if l != layer)
    U, S, Vh = torch.linalg.svd(W, full_matrices=False)
    keep = S <= tau
    s[pname(layer, typ)] = ((U[:, keep] * S[keep]) @ Vh[keep]).to(st[pname(layer, typ)].dtype)
    return s, int((~keep).sum())


def fix_clip(st, layer, typ, factor=15.0):
    s = dict(st)
    W = st[pname(layer, typ)].float()
    b = factor * W.abs().median()
    s[pname(layer, typ)] = W.clamp(-b, b).to(st[pname(layer, typ)].dtype)
    return s


def fix_clip_all(st, factor=15.0):
    """Blind: clip every linear matrix of every layer at factor x its median |w| (the paper's rule, applied everywhere)."""
    s = dict(st)
    for L in range(N_LAYERS):
        for t in LINEAR_TYPES:
            W = st[pname(L, t)].float()
            b = factor * W.abs().median()
            s[pname(L, t)] = W.clamp(-b, b).to(st[pname(L, t)].dtype)
    return s


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)
