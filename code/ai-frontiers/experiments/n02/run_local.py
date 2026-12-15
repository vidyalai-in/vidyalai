"""Run a small open-weight model locally: speed, memory, and a 30-item quick check.

Usage: python run_local.py MODEL_ID {bf16|nf4} {speed|eval} [--reps 3]
Writes JSONL to runs/<tag>_<part>.jsonl and resumes from what is already there.
"""
import argparse, json, os, sys, time
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
from lab import openweights as O

ap = argparse.ArgumentParser()
ap.add_argument("model"); ap.add_argument("quant"); ap.add_argument("part")
ap.add_argument("--reps", type=int, default=3); ap.add_argument("--max-new", type=int, default=768)
ap.add_argument("--budget-s", type=float, default=780)  # stop well inside a 15-minute lock
a = ap.parse_args()

tag = a.model.split("/")[-1] + "_" + a.quant
os.makedirs("runs", exist_ok=True)
out_path = f"runs/{tag}_{a.part}.jsonl"
t_start = time.time()

kw = dict(device_map="cuda:0", dtype=torch.bfloat16)
if a.quant == "nf4":
    kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                                   bnb_4bit_compute_dtype=torch.bfloat16)
tok = AutoTokenizer.from_pretrained(a.model)
torch.cuda.reset_peak_memory_stats()
t0 = time.time()
model = AutoModelForCausalLM.from_pretrained(a.model, **kw).eval()
load_s = time.time() - t0
weights_mb = model.get_memory_footprint() / 1e6
print(f"{tag}: loaded in {load_s:.1f}s, weights {weights_mb:.0f} MB, "
      f"params {sum(p.numel() for p in model.parameters())/1e9:.3f}B (as stored)", flush=True)


def chat(q):
    msgs = [{"role": "user", "content": O.PROMPT.format(q=q)}]
    s = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    return tok(s, return_tensors="pt").to("cuda:0")


items = O.make_items()
done = set()
if os.path.exists(out_path):
    for line in open(out_path):
        r = json.loads(line); done.add((r["id"], r["rep"]))

with open(out_path, "a") as f:
    if a.part == "speed":
        enc = chat(items[0]["question"])
        g = dict(max_new_tokens=256, min_new_tokens=256, do_sample=False)
        model.generate(**enc, **g)  # warm-up
        for rep in range(5):
            if ("speed", rep) in done:
                continue
            torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats(); t = time.time()
            o = model.generate(**enc, **g)
            torch.cuda.synchronize(); dt = time.time() - t
            n = o.shape[1] - enc["input_ids"].shape[1]
            r = {"id": "speed", "rep": rep, "tag": tag, "prompt_tokens": enc["input_ids"].shape[1],
                 "new_tokens": n, "seconds": dt, "tok_per_s": n / dt,
                 "peak_alloc_mb": torch.cuda.max_memory_allocated() / 1e6,
                 "peak_reserved_mb": torch.cuda.max_memory_reserved() / 1e6,
                 "weights_mb": weights_mb, "load_s": load_s}
            f.write(json.dumps(r) + "\n"); f.flush(); print(r, flush=True)
    else:
        # Qwen3.5 card, non-thinking text mode: temperature 1.0, top_p 1.0, top_k 20
        # (its presence_penalty has no Transformers equivalent and is not used)
        g = dict(max_new_tokens=a.max_new, do_sample=True, temperature=1.0, top_p=1.0, top_k=20)
        for rep in range(a.reps):
            for it in items:
                if (it["id"], rep) in done:
                    continue
                if time.time() - t_start > a.budget_s:
                    print("time budget reached; rerun to resume", flush=True); sys.exit(0)
                torch.manual_seed(1000 * rep + int(it["id"][1:]))
                enc = chat(it["question"])
                t = time.time()
                o = model.generate(**enc, **g)
                dt = time.time() - t
                new = o[0, enc["input_ids"].shape[1]:]
                text = tok.decode(new, skip_special_tokens=True)
                cut = len(new) >= a.max_new
                r = {"id": it["id"], "rep": rep, "tag": tag, "kind": it["kind"], "answer": it["answer"],
                     **O.score(text, it), "new_tokens": int(len(new)), "seconds": dt, "cut_off": cut,
                     "text": text}
                f.write(json.dumps(r) + "\n"); f.flush()
                print(it["id"], rep, r["pred"], it["answer"], r["correct"], len(new), f"{dt:.1f}s", flush=True)
print(f"total wall {time.time()-t_start:.0f}s")
