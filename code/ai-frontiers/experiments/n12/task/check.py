"""Development correctness check: python check.py"""
import torch
from ref import fused_add_rmsnorm_ref
from solution import fused_add_rmsnorm

torch.manual_seed(0)
ok = True
for M, N in [(64, 1024), (512, 4096), (2048, 4096)]:
    x = torch.randn(M, N, device="cuda", dtype=torch.bfloat16)
    r = torch.randn(M, N, device="cuda", dtype=torch.bfloat16)
    w = torch.randn(N, device="cuda", dtype=torch.bfloat16)
    y_ref, h_ref = fused_add_rmsnorm_ref(x, r, w)
    y, h = fused_add_rmsnorm(x, r, w)
    for name, a, b in [("y", y, y_ref), ("h", h, h_ref)]:
        good = a.shape == b.shape and a.dtype == b.dtype and torch.allclose(a.float(), b.float(), rtol=1.6e-2, atol=1e-2)
        err = (a.float() - b.float()).abs().max().item() if a.shape == b.shape else float("nan")
        print(f"M={M:5d} N={N:5d} {name}: {'PASS' if good else 'FAIL'} (max abs err {err:.4g})")
        ok &= good
print("ALL PASS" if ok else "SOME FAILED")
