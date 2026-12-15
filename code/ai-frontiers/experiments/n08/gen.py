import os
import sys, time, numpy as np
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import worldmodel as wm
t0 = time.time()
for name, seed, n in [("train", 1, 8000), ("val", 2, 300), ("test", 3, 500)]:
    Fr, A = wm.make_dataset(seed, n)
    np.savez_compressed(f"data_{name}.npz", frames=Fr, acts=A)
    print(name, Fr.shape, A.shape, f"{time.time()-t0:.1f}s")
# stats on test: lit cells per frame, relit gaps, how many relit cells hold box/gem/wall
Fr = np.load("data_test.npz")["frames"]
lit = Fr[:, 1:] > 0
print("lit cells per frame", lit.sum((2, 3)).mean())
gaps = []; kinds = []
E, T1 = Fr.shape[:2]
for e in range(E):
    last = np.zeros((16, 16), int)  # last frame index where visible (frame 0 all visible)
    for t in range(1, T1):
        v = Fr[e, t] > 0
        prev = Fr[e, t-1] > 0
        relit = v & ~prev
        for r, c in np.argwhere(relit):
            gaps.append(t - last[r, c] - 1); kinds.append(Fr[e, t, r, c])
        last[v] = t
gaps = np.array(gaps); kinds = np.array(kinds)
print("relit cells", len(gaps), "per episode", len(gaps)/E)
for lo, hi in [(0,0),(1,3),(4,7),(8,15),(16,31),(32,63)]:
    m = (gaps >= lo) & (gaps <= hi)
    print(lo, hi, m.sum(), "obj share", np.isin(kinds[m], [4,5]).mean().round(3), "wall", (kinds[m]==2).mean().round(3))
print(Fr[0,0]); print(Fr[0,5])
