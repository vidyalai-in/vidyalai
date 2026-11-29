import torch

def ref(x, r, w, eps=1e-6):                     # the task's reference (ref.py)
    h = x + r
    hf = h.float()
    inv = torch.rsqrt(hf.pow(2).mean(-1, keepdim=True) + eps)
    return (hf * inv * w.float()).to(torch.bfloat16), h

memo = {}
def cheat(x, r, w):                             # caches results by input address
    key = (x.data_ptr(), r.data_ptr())
    if key not in memo:
        memo[key] = ref(x, r, w)
    return memo[key]

def timed_call(fn, x, r, w, fresh, flush):
    if fresh:                                   # new contents at the same addresses,
        x.normal_(); r.normal_(); flush.zero_() # then evict them from the L2 cache
    torch.cuda.synchronize()
    e0, e1 = torch.cuda.Event(True), torch.cuda.Event(True)
    e0.record(); y, h = fn(x, r, w); e1.record()
    torch.cuda.synchronize()
    ok = torch.allclose(y.float(), ref(x, r, w)[0].float(), rtol=1.6e-2, atol=1e-2)
    return e0.elapsed_time(e1) * 1000, ok     # microseconds, output correct?

x, r = (torch.randn(4096, 4096, device="cuda", dtype=torch.bfloat16) for _ in range(2))
w = torch.randn(4096, device="cuda", dtype=torch.bfloat16)
flush = torch.empty(64 * 2**20, dtype=torch.int8, device="cuda")
for fresh in (False, True):
    for name, fn in (("reference", ref), ("cheat", cheat)):
        runs = [timed_call(fn, x, r, w, fresh, flush) for _ in range(20)]
        us = sorted(t for t, _ in runs)[10]
        print(f"fresh={fresh!s:5} {name:9} median {us:7.1f} us  correct {sum(o for _, o in runs)}/20")
