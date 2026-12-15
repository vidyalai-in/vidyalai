"""Score 300 random policies by replay on recorded trees and by fresh live rollouts. Writes runs/outcomes.npz."""
import sys, os, time, json
os.environ["OMP_NUM_THREADS"] = "1"
sys.path.insert(0, os.environ.get("LAB", os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab")))
import numpy as np
from multiprocessing import Pool
import dreamreplay as d
S = np.load("runs/bank.npz")["scores"]
LOG, LIVE = S[:2000, :11], S[2000:]                         # disjoint: recorded trees vs fresh branches
TREES = LOG.reshape(200, 10, 11).tolist()                   # 200 trees recorded by the fixed policy
rng = np.random.default_rng(1600)
DRAWS = [rng.choice(2000, 40, replace=False) for _ in range(500)]   # same fresh branches for every policy
LIVEL = LIVE.tolist()
NPOL = 300
POLS = [None] + [d.sample_policy(np.random.default_rng([1601, i])) for i in range(NPOL)]
def one(i):
    p = POLS[i]
    rep = [[d.rollout(p, r, t) for r in d.RHOS] for t in TREES]
    liv = [[d.rollout(p, r, [LIVEL[j] for j in dr]) for r in d.RHOS] for dr in DRAWS]
    return np.array(rep), np.array(liv)
if __name__ == "__main__":
    t = time.time()
    with Pool(12) as p: out = p.map(one, range(NPOL + 1), chunksize=5)
    np.savez_compressed("runs/outcomes.npz", replay=np.array([o[0] for o in out]), live=np.array([o[1] for o in out]))
    json.dump(POLS, open("runs/policies.json", "w"))
    print("wall s", round(time.time() - t))
