"""Decode speed with a static KV cache and torch.compile (Transformers' compiled generate path).
Same prompt and settings as run_local.py speed: item w00, greedy, 256 new tokens, batch 1."""
import os
import json, sys, time, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
from lab import openweights as O
m = sys.argv[1]; tag = m.split("/")[-1] + "_bf16"
tok = AutoTokenizer.from_pretrained(m)
model = AutoModelForCausalLM.from_pretrained(m, device_map="cuda:0", dtype=torch.bfloat16).eval()
msgs = [{"role": "user", "content": O.PROMPT.format(q=O.make_items()[0]["question"])}]
s = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
enc = tok(s, return_tensors="pt").to("cuda:0")
g = dict(max_new_tokens=256, min_new_tokens=256, do_sample=False, cache_implementation="static")
t = time.time(); model.generate(**enc, **g); model.generate(**enc, **g); warm = time.time() - t
with open(f"runs/{tag}_speed_compiled.jsonl", "w") as f:
    for rep in range(5):
        torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats(); t = time.time()
        o = model.generate(**enc, **g); torch.cuda.synchronize(); dt = time.time() - t
        n = o.shape[1] - enc["input_ids"].shape[1]
        r = {"rep": rep, "tag": tag, "mode": "static+compile", "new_tokens": n, "seconds": dt, "tok_per_s": n / dt,
             "peak_alloc_mb": torch.cuda.max_memory_allocated() / 1e6, "warmup_s": warm}
        f.write(json.dumps(r) + "\n"); print(r, flush=True)
