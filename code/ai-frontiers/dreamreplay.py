"""AI Frontiers Part 16: replaying a recorded discovery tree to score exploration policies.

A numerical stand-in for Dream-RSI (arXiv 2609.14858v2). The "agent" is a local search on the paper's
circle-packing task (26 circles in a unit square, maximize the sum of radii), with no language model.
A branch is a chain of attempts; only the root and the last attempt of each branch can be continued, as in §3.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import csr_matrix

N = 26
I, J = np.triu_indices(N, 1)
P = len(I)
_r = np.arange(P)


def solve(c, iters, tr=0.08):
    """Sequential linear programming from centers c. Returns centers and the sum of feasible radii."""
    c = c.copy()
    best_c, best = c.copy(), radii_sum(c)
    for _ in range(iters):
        d = c[I] - c[J]
        dist = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
        u = d / dist[:, None]
        # r_i + r_j - u.(dc_i - dc_j) <= dist   (the distance is convex, so its linearization is a lower bound)
        rows = np.concatenate([_r] * 6)
        cols = np.concatenate([2 * N + I, 2 * N + J, 2 * I, 2 * I + 1, 2 * J, 2 * J + 1])
        vals = np.concatenate([np.ones(2 * P), -u[:, 0], -u[:, 1], u[:, 0], u[:, 1]])
        k = np.arange(2 * N)
        # r_i - dc <= c   and   r_i + dc <= 1 - c
        rows = np.concatenate([rows, P + k, P + k, P + 2 * N + k, P + 2 * N + k])
        cols = np.concatenate([cols, 2 * N + k // 2, k, 2 * N + k // 2, k])
        vals = np.concatenate([vals, np.ones(2 * N), -np.ones(2 * N), np.ones(2 * N), np.ones(2 * N)])
        A = csr_matrix((vals, (rows, cols)), shape=(P + 4 * N, 3 * N))
        b = np.concatenate([dist, c.ravel(), 1 - c.ravel()])
        res = linprog(np.r_[np.zeros(2 * N), -np.ones(N)], A_ub=A, b_ub=b,
                      bounds=[(-tr, tr)] * (2 * N) + [(0, 0.5)] * N, method="highs")
        if res.status != 0:
            break
        new = np.clip(c + res.x[:2 * N].reshape(N, 2), 0, 1)
        s = -res.fun
        if s > best + 1e-9:
            gain = s - best
            best, best_c = s, new.copy()
            c = new
            if gain < 1e-5:
                break
        else:
            tr *= 0.4
            if tr < 1e-4:
                break
    return best_c, best


def radii_sum(c):
    """Best sum of radii for fixed centers (a linear program)."""
    dist = np.hypot(*(c[I] - c[J]).T)
    A = csr_matrix((np.ones(2 * P), (np.r_[_r, _r], np.r_[I, J])), shape=(P, N))
    ub = np.minimum(c, 1 - c).min(1)
    res = linprog(-np.ones(N), A_ub=A, b_ub=dist, bounds=list(zip(np.zeros(N), np.maximum(ub, 0))), method="highs")
    return -res.fun if res.status == 0 else 0.0


def chain(rng, depth, iters):
    """One branch: a random layout, then refinements that perturb the branch's best layout so far."""
    out = []
    c, s = solve(rng.random((N, 2)), iters)
    out.append(s)
    for _ in range(depth - 1):
        x = c.copy()
        if rng.random() < 0.5:                      # nudge every circle
            x += rng.normal(0, rng.choice([0.01, 0.03, 0.06]), x.shape)
        else:                                       # move a few circles somewhere else
            k = rng.integers(1, 4)
            x[rng.choice(N, k, replace=False)] = rng.random((k, 2))
        x2, s2 = solve(np.clip(x, 0.01, 0.99), iters)
        out.append(s2)
        if s2 > s:
            c, s = x2, s2
    return out


# ---------------------------------------------------------------- policies, replay and Eq. 1
W = 10                      # parallel workers, Tab. 3
CAP = 110                   # agent calls per round, Tab. 3 (10 branches x 11 attempts)
RHOS = (0.0, 0.25, 0.5, 0.75, 1.0)
LAMBDA = 0.05               # repo default; the paper gives no value
START = 2.5 + 0.1 * (2 ** 0.5 - 1)   # 5x5 grid of circles of radius 0.1 plus one in a gap


def sample_policy(rng):
    """A random adaptive policy: how wide to start, when to drop a branch, when to stop."""
    return dict(width=int(rng.integers(2, 11)), patience=int(rng.integers(1, 9)), depth=int(rng.integers(3, 31)),
                roots=int(rng.integers(5, 41)), margin=float(rng.choice([0.005, 0.01, 0.02, 0.04, 9.0])),
                trial=int(rng.integers(1, 6)), stall=int(rng.integers(2, 12)))


def rollout(pol, rho, chains):
    """Run a policy on branches given as score lists. Live: long fresh branches. Replay: the recorded ones.

    Returns (calls, best score, rounds). pol=None is the fixed starting policy: 10 branches, 11 attempts each.
    """
    if pol is None:
        pol = dict(width=10, patience=99, depth=11, roots=10, margin=9.0, trial=99, stall=99)
        f = 1.0
    else:
        f = 0.4 + 1.2 * rho
    pat, depth, stall = (max(1, round(pol[k] * f)) for k in ("patience", "depth", "stall"))
    live, opened, n, rounds, best, flat = [], 0, 0, 0, 0.0, 0   # live: [branch, attempts, best, since_gain]
    roots = min(pol["roots"], len(chains))
    while n < CAP and flat < stall:
        batch = [b for b in live if b[1] < len(chains[b[0]])][:W]
        while len(batch) < min(W, max(pol["width"], len(live))) and opened < roots:
            b = [opened, 0, 0.0, 0]
            opened += 1
            live.append(b)
            batch.append(b)
        batch = batch[:CAP - n]
        if not batch:
            break
        old = best
        for b in batch:
            s = chains[b[0]][b[1]]
            b[1] += 1
            n += 1
            if s > b[2] + 1e-4:
                b[2], b[3] = s, 0
            else:
                b[3] += 1
            best = max(best, s)
        rounds += 1
        flat = 0 if best > old + 1e-4 else flat + 1
        live = [b for b in live if b[1] < depth and b[3] < pat
                and not (b[1] >= pol["trial"] and best - b[2] > pol["margin"])]
    return n, best, rounds


def eq1(points, B, S, rescale, clip=True):
    """Replay score of Eq. 1 from (calls, best, rounds) at each rho. rescale maps a raw score to the score used."""
    pts, pen = [], 0.0
    for n, s, k in points:
        a = rescale(s) / rescale(S)
        pts.append((n, min(max(a, 0), 1) if clip else max(a, 0)))
        pen += k / n if n else 0.0
    hv, prev = 0.0, 0.0
    for n, a in sorted(pts, key=lambda p: (p[0], -p[1])):
        if a > prev:
            hv += (a - prev) * max(0, B - n)
            prev = a
    return hv / B - LAMBDA * pen / len(points)


def raw(s): return s
def progress(s): return max(0.0, s - START)
