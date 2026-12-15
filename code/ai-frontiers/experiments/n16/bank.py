"""4,000 independent branches of 30 attempts each (seeded). Writes runs/bank.npz."""
import sys, time, os
os.environ["OMP_NUM_THREADS"] = "1"
sys.path.insert(0, os.environ.get("LAB", os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab")))
import numpy as np
from multiprocessing import Pool
import dreamreplay as d
CH, DEPTH, ITERS = 4000, 30, 15
def one(s): return d.chain(np.random.default_rng([16, s]), DEPTH, ITERS)
if __name__ == "__main__":
    t = time.time()
    with Pool(12) as p:
        S = np.array(p.map(one, range(CH), chunksize=20))
    np.savez_compressed("runs/bank.npz", scores=S.astype(np.float64))
    print("attempts", S.size, "wall s", round(time.time() - t), "max", S.max(), "min", S.min())
    print("first-attempt quantiles", np.quantile(S[:, 0], [.05, .5, .95]).round(4))
    m = np.maximum.accumulate(S, 1)
    for k in (1, 3, 6, 11, 20, 30): print("depth", k, "mean best", m[:, k-1].mean().round(4), "max", m[:, k-1].max().round(6))
