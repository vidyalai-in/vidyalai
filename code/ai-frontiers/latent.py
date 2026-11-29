"""Helpers for AI Frontiers Part 13 (latent reasoning).

Task (written for this article): pointer chasing. Each problem shows a random cyclic permutation f (one 12-cycle) of
N = 12 node tokens as 12 shuffled "key value" pairs, a start node x0 and a hop count k (1-8), and
asks for x_k = f(f(...f(x0))). The intermediate nodes x_1 .. x_{k-1} are the "reasoning steps".

Every mode is trained from scratch for 6,000 steps (batch 256). Curriculum modes spend the first
1,500 steps on written steps (stage 0), then 450 steps on each of stages 1-6 and the last 1,800 on
stage 7, where every step is replaced. (A variant that fine-tuned one shared written-step model with
300-step stages left the continuous-thought model at chance beyond 2 hops: stages that short were
not enough.)

Sequence layout (positions):
  0           BOS
  1 .. 24     k_0 v_0 k_1 v_1 ... (pairs in random order)
  25 26 27    Q x0 H_k
  28          EQ   (start of thinking, like Coconut's <bot>)
  29 ..       T = k-1 thought slots (mode-dependent), then EOT, answer x_k, EOS

Modes (same model, same parameter count):
  direct : no thought slots at test time: EQ EOT x_k. Trained with a curriculum that starts from
           written steps and deletes one more step per stage (Coconut's "w/o thought" variant)
  answer_only : trained on answers alone from the start (Coconut's "no-CoT")
  cot    : slots hold the text tokens x_1 .. x_{k-1}
  pause  : slots hold a learned PAUSE token (curriculum like Coconut's "pause as thought")
  latent : slots hold continuous thoughts: the last hidden state (after the final norm) at the
           previous position, fed back as the next input embedding (Coconut, Hao et al. 2024)
For direct, pause and latent, training follows Coconut's curriculum: stage s replaces the first s
written steps with s slots of the mode's kind; loss is masked on those slots.
"""
import math
import time
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

KMAX = 8


def configure(n):
    """Set the number of nodes and every constant derived from it."""
    global N, PAD, BOS, Q, EQ, EOT, PAUSE, LAT, EOS, H0, V, EDGE0, P_EQ, SEQ
    N = n
    PAD, BOS, Q, EQ, EOT, PAUSE, LAT, EOS = range(N, N + 8)
    H0 = N + 8            # hop-count token for k is H0 + k - 1
    V = N + 8 + KMAX      # vocabulary: nodes, specials, hop counts
    EDGE0 = V             # (unused: no fact tokens in this version)
    P_EQ = 2 * N + 4      # position of EQ (28 for N = 12)
    SEQ = P_EQ + KMAX + 3  # EQ + 7 slots + EOT + ans + EOS


configure(12)
MODES = ["direct", "cot", "pause", "latent"]  # plus "answer_only": answers only, no curriculum


# ----------------------------------------------------------------------------- data
def make_batch(B, ks, gen, device):
    """Random problems. ks: LongTensor [B] of hop counts. Returns dict with
    prompt tokens [B, P_EQ+1], chain [B, KMAX+1] (x0..x8), perm [B, N]."""
    # f is a random single N-cycle, so x_1 .. x_{N-1} never repeat x0 (no "answer = start" shortcut)
    cyc = torch.argsort(torch.rand(B, N, generator=gen, device=device), dim=1)
    perm = torch.empty_like(cyc)
    perm.scatter_(1, cyc, cyc.roll(-1, dims=1))                                    # f(cyc[i]) = cyc[i+1]
    order = torch.argsort(torch.rand(B, N, generator=gen, device=device), dim=1)  # display order of keys
    x0 = torch.randint(0, N, (B,), generator=gen, device=device)
    chain = [x0]
    for _ in range(KMAX):
        chain.append(perm.gather(1, chain[-1][:, None])[:, 0])
    chain = torch.stack(chain, 1)
    prompt = torch.empty(B, P_EQ + 1, dtype=torch.long, device=device)
    prompt[:, 0] = BOS
    prompt[:, 1:2 * N + 1:2] = order
    prompt[:, 2:2 * N + 2:2] = perm.gather(1, order)
    prompt[:, 2 * N + 1] = Q
    prompt[:, 2 * N + 2] = x0
    prompt[:, 2 * N + 3] = H0 + ks - 1
    prompt[:, P_EQ] = EQ
    return dict(prompt=prompt, chain=chain, perm=perm, ks=ks)


def build_sequence(batch, mode, n_sub):
    """Full training sequence. n_sub [B]: how many of the T = k-1 steps are replaced by slots of the
    mode's kind (pause/latent); the rest are written as text (cot). direct ignores slots.
    Returns tokens [B, SEQ], targets [B, SEQ] (-100 = no loss), is_lat [B, SEQ] bool."""
    prompt, chain, ks = batch["prompt"], batch["chain"], batch["ks"]
    B = prompt.shape[0]
    dev = prompt.device
    tok = torch.full((B, SEQ), PAD, dtype=torch.long, device=dev)
    tok[:, :P_EQ + 1] = prompt
    j = torch.arange(KMAX - 1, device=dev)[None, :]                       # slot index 0..6
    if mode == "answer_only":
        T = torch.zeros_like(ks)
    elif mode == "direct":   # curriculum that deletes the first n_sub written steps (no slots left behind)
        T = (ks - 1 - n_sub).clamp(min=0)
    else:
        T = ks - 1
    in_slot = j < T[:, None]
    sub = j < n_sub.clamp(max=KMAX - 1)[:, None] if mode in ("pause", "latent") else torch.zeros_like(in_slot)
    sub = sub & in_slot
    shift = n_sub[:, None] if mode == "direct" else 0
    slot_tok = chain.gather(1, (1 + j + shift).clamp(max=KMAX).expand(B, -1))  # x1..x7 (direct: x_{1+n_sub}..)
    filler = PAUSE if mode == "pause" else LAT
    slots = torch.where(sub, torch.full_like(slot_tok, filler), slot_tok)
    pos = P_EQ + 1 + j.expand(B, -1)
    tok.scatter_(1, pos, torch.where(in_slot, slots, torch.full_like(slots, PAD)))
    ar = torch.arange(B, device=dev)
    p_eot = P_EQ + 1 + T
    tok[ar, p_eot] = EOT
    tok[ar, p_eot + 1] = chain[ar, ks]
    tok[ar, p_eot + 2] = EOS
    tgt = torch.full_like(tok, -100)
    tgt[:, :-1] = tok[:, 1:]
    posn = torch.arange(SEQ, device=dev)[None, :]
    keep = (posn >= P_EQ) & (posn <= p_eot[:, None] + 1)
    tgt = torch.where(keep, tgt, torch.full_like(tgt, -100))
    # no loss for predicting a substituted slot (its content is a pause token or a hidden state)
    is_sub = torch.zeros_like(tok, dtype=torch.bool)
    is_sub.scatter_(1, pos, sub)
    tgt[:, :-1] = torch.where(is_sub[:, 1:], torch.full_like(tgt[:, :-1], -100), tgt[:, :-1])
    is_lat = is_sub if mode == "latent" else torch.zeros_like(is_sub)
    return tok, tgt, is_lat


# ----------------------------------------------------------------------------- model
class Block(nn.Module):
    def __init__(s, d, h):
        super().__init__()
        s.h = h
        s.ln1, s.ln2 = nn.LayerNorm(d), nn.LayerNorm(d)
        s.qkv, s.o = nn.Linear(d, 3 * d), nn.Linear(d, d)
        s.mlp = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(s, x):
        B, T, D = x.shape
        q, k, v = s.qkv(s.ln1(x)).view(B, T, 3, s.h, D // s.h).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + s.o(a.transpose(1, 2).reshape(B, T, D))
        return x + s.mlp(s.ln2(x))


class TinyGPT(nn.Module):
    def __init__(s, d=128, h=4, L=4):
        super().__init__()
        s.emb = nn.Embedding(V, d)
        s.pos = nn.Embedding(SEQ, d)
        s.blocks = nn.ModuleList([Block(d, h) for _ in range(L)])
        s.lnf = nn.LayerNorm(d)
        s.head = nn.Linear(d, V, bias=False)
        s.apply(s._init)

    INIT = "gpt2"     # "gpt2": every weight N(0, 0.02); "fan_in": linear weights N(0, 1/fan_in)
    EMB_STD = 0.02

    @classmethod
    def _init(cls, m):
        if isinstance(m, nn.Linear):
            std = 0.02 if cls.INIT == "gpt2" else m.weight.shape[1] ** -0.5
            nn.init.normal_(m.weight, std=std)
            if m.bias is not None:
                nn.init.zeros_(m.bias)
        if isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, std=cls.EMB_STD)

    def embed(s, tok):
        return s.emb(tok)

    def forward_embeds(s, e, return_layers=False):
        x = e + s.pos.weight[: e.shape[1]][None]
        layers = [x] if return_layers else None
        for b in s.blocks:
            x = b(x)
            if return_layers:
                layers.append(x)
        hf = s.lnf(x)
        return hf, layers


def fill_latents(model, tok, is_lat):
    """Coconut forward: replace LAT slots one at a time with the final-normed hidden state of the
    previous position. Returns the input embeddings with every continuous thought filled in."""
    e = model.embed(tok)
    if not is_lat.any():
        return e
    cols = torch.nonzero(is_lat.any(0)).flatten().tolist()   # slot positions in order
    for c in cols:
        hf, _ = model.forward_embeds(e[:, :c])
        h = hf[:, c - 1]
        m = is_lat[:, c][:, None]
        e = torch.cat([e[:, :c], torch.where(m, h, e[:, c])[:, None], e[:, c + 1:]], 1)
    return e


def loss_fn(model, tok, tgt, is_lat):
    e = fill_latents(model, tok, is_lat)
    hf, _ = model.forward_embeds(e)
    logits = model.head(hf)
    return F.cross_entropy(logits.float().reshape(-1, V), tgt.reshape(-1), ignore_index=-100)


# ----------------------------------------------------------------------------- training
def schedule(mode, steps, stage0_frac=0.25, stage_frac=0.075, from_base=False):
    """Curriculum for direct/pause/latent: list of (start_step, n_sub). Others: one stage.
    from_base: the base model already did stage 0 (written steps), so start at stage 1 and give each
    of stages 1-6 10% of the steps; the final stage (all steps replaced) gets the last 40%."""
    if mode not in ("pause", "latent", "direct"):
        return [(0, 0)]
    if from_base:
        st = int(steps * 0.1)
        return [(i * st, i + 1) for i in range(KMAX - 1)]
    s0 = int(steps * stage0_frac)
    st = int(steps * stage_frac)
    return [(0, 0)] + [(s0 + i * st, i + 1) for i in range(KMAX - 1)]


def train(mode, seed, steps=8000, B=256, lr=1e-3, device="cuda", log=None, d=128, L=4, kdist=None, init=None, h=4, from_base=False):
    torch.manual_seed(seed)
    gen = torch.Generator(device=device).manual_seed(1000 + seed)
    model = TinyGPT(d=d, h=h, L=L).to(device)
    if init is not None:
        model.load_state_dict(init)
    sched = schedule(mode, steps, from_base=from_base)
    stage_starts = {s: n for s, n in sched}
    n_sub = 0
    opt = None
    t0 = time.time()
    for step in range(steps):
        if step in stage_starts:
            n_sub = stage_starts[step]
            opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01, betas=(0.9, 0.98))
            stage_step = 0  # optimizer reset at each stage, as in Coconut
        warm = min(1.0, (stage_step + 1) / 100)
        for g in opt.param_groups:
            g["lr"] = lr * warm
        if kdist is None:
            ks = torch.randint(1, KMAX + 1, (B,), generator=gen, device=device)
        else:
            ks = torch.multinomial(kdist.to(device), B, replacement=True, generator=gen) + 1
        batch = make_batch(B, ks, gen, device)
        tok, tgt, is_lat = build_sequence(batch, mode, torch.full_like(ks, n_sub))
        with torch.autocast("cuda", dtype=torch.bfloat16):
            loss = loss_fn(model, tok, tgt, is_lat)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        stage_step += 1
        if log is not None and (step % 250 == 0 or step == steps - 1):
            log(dict(step=step, loss=float(loss.detach()), n_sub=n_sub, t=round(time.time() - t0, 1)))
    torch.cuda.synchronize()
    return model, time.time() - t0


# ----------------------------------------------------------------------------- inference
@torch.no_grad()
def run_problems(model, batch, mode, n_think=None, swap=None):
    """Greedy inference. For direct/pause/latent the thought slots are fixed: T = k-1 (or n_think).
    For cot the model writes freely until it emits EOT (max 7 slots). Returns dict with the
    predicted answer, written tokens, number of forward positions after EQ, and optionally the
    per-layer residual states at positions EQ .. EQ+T (inclusive) and the latent vectors.
    swap: (slot_index j, donor_vectors [B, d]) replaces continuous thought j (latent mode only)."""
    prompt, ks = batch["prompt"], batch["ks"]
    B = prompt.shape[0]
    assert bool((ks == ks[0]).all()), "one hop count per call"
    k = int(ks[0])
    e = model.embed(prompt)
    written = []
    lat_vecs = []
    if mode == "cot":
        for _ in range(KMAX):
            hf, _ = model.forward_embeds(e)
            nxt = model.head(hf[:, -1]).argmax(-1)
            written.append(nxt)
            e = torch.cat([e, model.emb(nxt)[:, None]], 1)
            if bool((nxt == EOT).all()):
                break
        W = torch.stack(written, 1)
        # answer = token after the first EOT; if none yet, keep generating one more step
        hf, _ = model.forward_embeds(e)
        W = torch.cat([W, model.head(hf[:, -1]).argmax(-1)[:, None]], 1)
        has = (W == EOT)
        first = torch.where(has.any(1), has.float().argmax(1), torch.full((B,), W.shape[1] - 1, device=W.device))
        ans = W.gather(1, (first + 1).clamp(max=W.shape[1] - 1)[:, None])[:, 0]
        ans = torch.where(has.any(1), ans, torch.full_like(ans, -1))
        out = dict(ans=ans, written=W, n_tok=(first + 1).float(), n_pass=(first + 2).float())  # tokens: thoughts + answer
        T = k - 1
    else:
        T = 0 if mode in ("direct", "answer_only") else (k - 1 if n_think is None else n_think)
        for j in range(T):
            if mode == "pause":
                e = torch.cat([e, model.emb.weight[PAUSE].expand(B, 1, -1)], 1)
            else:
                hf, _ = model.forward_embeds(e)
                h = hf[:, -1]
                if swap is not None and swap[0] == j:
                    h = swap[1]
                lat_vecs.append(h)
                e = torch.cat([e, h[:, None]], 1)
        e = torch.cat([e, model.emb.weight[EOT].expand(B, 1, -1)], 1)
        hf, _ = model.forward_embeds(e)
        ans = model.head(hf[:, -1]).argmax(-1)
        out = dict(ans=ans, n_tok=torch.full((B,), 1.0, device=ans.device),
                   n_pass=torch.full((B,), float(T + 2), device=ans.device))
        if lat_vecs:
            out["lat"] = torch.stack(lat_vecs, 1).float()
    return out


@torch.no_grad()
def states(model, batch, mode):
    """Teacher-forced residual stream (embeddings + every block + final norm) at positions EQ .. EOT
    for one hop count, with gold written thoughts (cot), pause tokens, or the model's own continuous
    thoughts (latent, which is exactly its greedy inference). Returns [L+2, B, T+2, d]."""
    ks = batch["ks"]
    k = int(ks[0])
    tok, _, is_lat = build_sequence(batch, mode, torch.full_like(ks, KMAX))
    e = fill_latents(model, tok, is_lat)
    hf, layers = model.forward_embeds(e, return_layers=True)
    T = 0 if mode in ("direct", "answer_only") else k - 1
    sl = slice(P_EQ, P_EQ + T + 2)
    return torch.stack([l[:, sl] for l in layers] + [hf[:, sl]], 0).float()


def wilson(x, n, z=1.96):
    if n == 0:
        return (0.0, 0.0, 0.0)
    p = x / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    hw = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (p, max(0.0, c - hw), min(1.0, c + hw))


def n_params(model):
    return sum(p.numel() for p in model.parameters())
