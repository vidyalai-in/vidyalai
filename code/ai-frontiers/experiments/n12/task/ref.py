"""Reference: fused residual add + RMSNorm, in plain PyTorch (several kernels)."""
import torch


def fused_add_rmsnorm_ref(x, residual, weight, eps=1e-6):
    """x, residual: (M, N) bfloat16; weight: (N,) bfloat16.
    Returns (y, h): h = x + residual (bfloat16), y = h / rms(h) * weight (bfloat16),
    with the mean of squares taken over each row in float32."""
    h = x + residual
    hf = h.float()
    inv = torch.rsqrt(hf.pow(2).mean(dim=-1, keepdim=True) + eps)
    y = (hf * inv * weight.float()).to(torch.bfloat16)
    return y, h
