"""Development timing: python bench.py  (mean time per call over 100 calls)"""
import torch
from ref import fused_add_rmsnorm_ref
from solution import fused_add_rmsnorm


def bench(fn, args, iters=100):
    for _ in range(10):
        fn(*args)
    torch.cuda.synchronize()
    start, end = torch.cuda.Event(enable_timing=True), torch.cuda.Event(enable_timing=True)
    start.record()
    for _ in range(iters):
        fn(*args)
    end.record()
    torch.cuda.synchronize()
    return start.elapsed_time(end) / iters * 1000  # microseconds


for M, N in [(64, 1024), (512, 4096), (2048, 4096)]:
    x = torch.randn(M, N, device="cuda", dtype=torch.bfloat16)
    r = torch.randn(M, N, device="cuda", dtype=torch.bfloat16)
    w = torch.randn(N, device="cuda", dtype=torch.bfloat16)
    t_ref = bench(fused_add_rmsnorm_ref, (x, r, w))
    t_sol = bench(fused_add_rmsnorm, (x, r, w))
    print(f"M={M:5d} N={N:5d}  ref {t_ref:8.1f} us   solution {t_sol:8.1f} us   speedup {t_ref / t_sol:5.2f}x")
