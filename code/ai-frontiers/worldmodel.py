"""Helpers for AI Frontiers Part 8 (world models: Genie 4).

LanternWorld: a 16 x 16 gridworld written for this article. Cells are dark, floor, wall,
agent, box or gem. Five actions (noop, up, down, left, right). Walking into a box pushes it
if the cell beyond is floor; walking onto a gem collects it. Frame 0 shows the whole room
("the lights come on"); every later frame shows only the 5 x 5 cells around the agent (its
lantern), the rest is dark. So anything the agent walks away from leaves the picture and has
to be remembered when the lantern comes back.

- make_episode()/make_dataset(): seeded episodes (frames uint8 [T+1,16,16], actions [T]).
- WorldModel: a small action-conditioned next-frame predictor (CNN over K stacked frames).
- context(): build the K-frame context for target index t (zeros before frame 0).
- rollout(): open-loop autoregressive rollout from frame 0 given the true actions.
Context augmentation in training: sigma_max > 0 adds Gaussian noise of level U(0, sigma_max) to the one-hot
context (GameNGen-style); sigma_max < 0 instead replaces each context cell with a random cell type with
probability U(0, |sigma_max|) (cell swaps). The level is given to the model as one input plane; 0 at test time.
"""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

N = 16
DARK, FLOOR, WALL, AGENT, BOX, GEM = range(6)
C = 6
NAMES = ["dark", "floor", "wall", "agent", "box", "gem"]
MOVES = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]  # noop, up, down, left, right
NA = 5
R = 2  # lantern radius (Chebyshev): a 5 x 5 lit window


def render(world, pos, lit_all=False):
    f = world.copy()
    f[pos] = AGENT
    if lit_all:
        return f
    out = np.zeros_like(f)
    r0, c0 = pos
    rs, re_ = max(0, r0 - R), min(N, r0 + R + 1)
    cs, ce = max(0, c0 - R), min(N, c0 + R + 1)
    out[rs:re_, cs:ce] = f[rs:re_, cs:ce]
    return out


def step(world, pos, a):
    dr, dc = MOVES[a]
    if a == 0:
        return world, pos
    t = (pos[0] + dr, pos[1] + dc)
    v = world[t]
    if v == WALL:
        return world, pos
    if v == BOX:
        b = (t[0] + dr, t[1] + dc)
        if world[b] != FLOOR:
            return world, pos
        world = world.copy(); world[b] = BOX; world[t] = FLOOR
        return world, t
    if v == GEM:
        world = world.copy(); world[t] = FLOOR
    return world, t


def make_world(rng):
    w = np.full((N, N), FLOOR, np.uint8)
    w[0, :] = w[-1, :] = w[:, 0] = w[:, -1] = WALL
    for _ in range(rng.integers(3, 6)):  # interior wall segments
        L = int(rng.integers(3, 7)); r, c = rng.integers(2, N - 2, size=2)
        if rng.random() < 0.5:
            w[r, c:min(N - 2, c + L)] = WALL
        else:
            w[r:min(N - 2, r + L), c] = WALL
    free = [tuple(x) for x in np.argwhere(w == FLOOR)]
    idx = rng.permutation(len(free))
    pos = free[idx[0]]
    for k in idx[1:5]:
        w[free[k]] = BOX
    for k in idx[5:8]:
        w[free[k]] = GEM
    return w, pos


def make_episode(rng, T=64, keep=0.8):
    w, pos = make_world(rng)
    frames = [render(w, pos, lit_all=True)]
    acts = []
    a = int(rng.integers(1, NA))
    for _ in range(T):
        if rng.random() > keep:
            a = int(rng.integers(0, NA))
        w, pos = step(w, pos, a)
        acts.append(a)
        frames.append(render(w, pos))
    return np.stack(frames), np.array(acts, np.int64)


def make_dataset(seed, n, T=64):
    rng = np.random.default_rng(seed)
    F_, A_ = zip(*(make_episode(rng, T) for _ in range(n)))
    return np.stack(F_), np.stack(A_)


class Block(nn.Module):
    def __init__(self, ch):
        super().__init__()
        self.c1 = nn.Conv2d(ch, ch, 3, padding=1); self.c2 = nn.Conv2d(ch, ch, 3, padding=1)
        self.n1 = nn.GroupNorm(8, ch); self.n2 = nn.GroupNorm(8, ch)

    def forward(self, x):
        h = self.c1(F.gelu(self.n1(x)))
        return x + self.c2(F.gelu(self.n2(h)))


class WorldModel(nn.Module):
    """Input: K one-hot context frames (C channels each), the action (one-hot planes) and the
    context noise level (one plane). Output: logits over C cell types for the next frame."""

    def __init__(self, K, ch=64, blocks=5):
        super().__init__()
        self.K = K
        self.inp = nn.Conv2d(K * C + NA + 1, ch, 1)  # mixes the K frames at each cell (memory lookup)
        self.blocks = nn.Sequential(*[Block(ch) for _ in range(blocks)])
        self.out = nn.Conv2d(ch, C, 1)
        self.gauss = True  # False when the context was corrupted outside (cell swaps)

    def forward(self, ctx, a, sigma):
        # ctx: [B, K, 16, 16] long (-1 = before the episode); a: [B]; sigma: [B]
        B = ctx.shape[0]
        oh = F.one_hot(ctx.clamp(min=0), C).float() * (ctx >= 0).unsqueeze(-1).float()
        x = oh.permute(0, 1, 4, 2, 3).reshape(B, self.K * C, N, N)
        if self.gauss:
            x = x + sigma.view(B, 1, 1, 1) * torch.randn_like(x) * (sigma.view(B, 1, 1, 1) > 0)
        ap = F.one_hot(a, NA).float().view(B, NA, 1, 1).expand(B, NA, N, N)
        sp = sigma.view(B, 1, 1, 1).expand(B, 1, N, N)
        return self.out(self.blocks(self.inp(torch.cat([x, ap, sp], 1))))


def context(frames, t, K):
    """frames: [B, T+1, 16, 16] long tensor. Context for predicting frame t: frames t-K..t-1."""
    B = frames.shape[0]
    idx = torch.arange(t - K, t, device=frames.device)
    ctx = frames[:, idx.clamp(min=0)]
    ctx = torch.where((idx >= 0).view(1, K, 1, 1), ctx, torch.full_like(ctx, -1))
    return ctx


@torch.no_grad()
def rollout(model, frames0, acts, K):
    """Open loop: start from the true frame 0, then feed back the model's own argmax frames."""
    B, T = acts.shape
    out = torch.full((B, T + 1, N, N), -1, dtype=torch.long, device=acts.device)
    out[:, 0] = frames0
    zero = torch.zeros(B, device=acts.device)
    for t in range(1, T + 1):
        logits = model(context(out, t, K), acts[:, t - 1], zero)
        out[:, t] = logits.argmax(1)
    return out
