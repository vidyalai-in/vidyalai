import torch
import triton
import triton.language as tl


def fused_add_rmsnorm(x, residual, weight, eps=1e-6):
    """Return (y, h) as described in task.md."""
    raise NotImplementedError
