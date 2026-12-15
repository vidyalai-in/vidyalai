"""Speed at batch 1 and batch 16. Usage: run_speed.py CONFIG [CONFIG ...]
CONFIG: ar | d<steps> | thr<t>   (block 32, gen_len 128). Items 100.. of the easy set
(not the 100 quality items). One untimed run first per config and batch size."""
import json, os, re, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
import torch
from lab import difflm as D, openweights as O

GEN = 128
OUT = os.path.expanduser("~/.cache/vidyalai-scratch/n05/runs/speed.jsonl")
items = D.make_easy_items(148, seed=505)[100:]   # 48 fresh items
qs = [D.PROMPT.format(q=it["question"]) for it in items]
done = set()
if os.path.exists(OUT):
    done = {(json.loads(l)["config"], json.loads(l)["batch"]) for l in open(OUT)}
cfgs = sys.argv[1:]
tok_ar = ar = tok = m = None
for cfg in cfgs:
    if cfg == "ar" and ar is None:
        tok_ar, ar = D.load_ar()
    if cfg != "ar" and m is None:
        tok, m = D.load_mdlm()
for cfg in cfgs:
    for bs, nb in ((1, 16), (16, 3)):          # 16 single requests; 3 batches of 16
        if (cfg, bs) in done:
            continue
        def run(bq):
            if cfg == "ar":
                ids, att = D.prompts(tok_ar, bq)
                (out), t = D.timed(lambda: D.ar_generate(ar, tok_ar, ids, att, gen_len=GEN))
                return out, None, t, tok_ar
            kind, v = re.match(r"(d|thr)([\d.]+)", cfg).groups()
            ids, att = D.prompts(tok, bq)
            kw = dict(gen_len=GEN, block=32, steps=GEN if kind == "thr" else int(v))
            if kind == "thr":
                kw["threshold"] = float(v)
            (out, passes, _), t = D.timed(lambda: D.diffuse(m, tok.mask_token_id, ids, att, **kw))
            return out, passes, t, tok
        run(qs[:bs])                              # untimed first run (kernels, allocator)
        for b in range(nb):
            bq, bi = qs[b * bs:(b + 1) * bs], items[b * bs:(b + 1) * bs]
            out, passes, t, tk = run(bq)
            ntok = [D.cut(tk, out[i].tolist())[1] for i in range(len(bq))]
            corr = [D.score(D.cut(tk, out[i].tolist())[0], bi[i])["correct"] for i in range(len(bq))]
            rec = {"config": cfg, "batch": bs, "rep": b, "seconds": round(t, 4), "passes": passes,
                   "answer_tokens": ntok, "correct": corr, "gen_len": GEN}
            with open(OUT, "a") as f:
                f.write(json.dumps(rec) + "\n")
        print(cfg, bs, "done", flush=True)
print("maxmem GB %.2f" % (torch.cuda.max_memory_allocated() / 1e9))
