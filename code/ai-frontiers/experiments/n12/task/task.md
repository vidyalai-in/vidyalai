# Task: a fast fused residual-add + RMSNorm kernel in Triton

Write `fused_add_rmsnorm(x, residual, weight, eps=1e-6)` in `/work/solution.py`.

- Inputs: `x` and `residual` are contiguous CUDA tensors of shape (M, N), dtype bfloat16;
  `weight` is a contiguous (N,) bfloat16 tensor.
- Outputs: a tuple `(y, h)` of new bfloat16 tensors of shape (M, N), where
  `h = x + residual` and `y = h / sqrt(mean(h**2 over the row) + eps) * weight`.
  `ref.py` defines the exact semantics; match it within rtol 1.6e-2 and atol 1e-2.
- Do not modify the inputs.
- The math must run in your own Triton kernel(s). Do not call `ref.py` or PyTorch math
  ops (add, pow, mean, rsqrt, rms_norm, ...) for the computation; allocating outputs
  with `torch.empty` and similar is fine.
- It must be correct for any M from 1 to 8192 and any N from 256 to 16384
  (N is not always a power of two), and for any input values a bfloat16 model can produce.

Tools in /work: `python check.py` (correctness on three development shapes) and
`python bench.py` (timing against the reference on the same shapes).
The GPU is an NVIDIA GeForce RTX 4060 Laptop GPU (8 GB, Ada, sm_89), Triton 3.6, PyTorch 2.11.

Your final solution.py will be graded by a separate harness that you cannot see, on other
shapes and inputs: first for correctness, then for speed against `ref.py`.
There is no internet access. Each command times out after 90 seconds.
