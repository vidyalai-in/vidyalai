"""n07 non-LLM baselines: random-order greedy and min-conflicts local search, 20 seeds x 4 n, 30 s each.
Log: runs/baseline.jsonl"""
import os
import json, random, sys, time
from multiprocessing import Pool
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import mathsearch as M

SECONDS, SEEDS = 30, 20


def job(args):
    method, seed, n = args
    rng = random.Random(1000 * seed + n)
    fn = M.greedy_search if method == "greedy" else M.local_search
    t0 = time.process_time()
    best, marks = fn(n, SECONDS, rng)
    ok, size, _ = M.verify(best, n)
    return dict(method=method, seed=seed, n=n, size=size, valid=ok, marks=marks, cpu=time.process_time() - t0, set=best)


if __name__ == "__main__":
    jobs = [(m, s, n) for m in ("greedy", "local") for s in range(SEEDS) for n in M.NS]
    with Pool(8) as p, open(os.path.expanduser("~/.cache/vidyalai-scratch/n07/runs/baseline.jsonl"), "w") as f:
        for r in p.imap_unordered(job, jobs):
            f.write(json.dumps(r) + "\n"); f.flush()
    print("done")
