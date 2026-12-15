"""Quality vs denoising steps. Usage: run_quality.py ARM [ARM ...]
ARMs: ar | d<steps>_b<block> | rand<steps>_b<block> | thr<t>_b<block>  (gen_len 128, 100 items)."""
import json, os, re, sys, time
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
import torch
from lab import difflm as D, openweights as O

GEN, N, BS = 128, 100, 25
OUT = os.path.expanduser("~/.cache/vidyalai-scratch/n05/runs")
items = D.make_easy_items(N, seed=505)
qs = [D.PROMPT.format(q=it["question"]) for it in items]
arms = sys.argv[1:]
todo = [a for a in arms if not os.path.exists(f"{OUT}/{a}.jsonl")]
print("todo", todo, flush=True)
if not todo:
    sys.exit()
if any(a == "ar" for a in todo):
    tok_ar, ar = D.load_ar()
if any(a != "ar" for a in todo):
    tok, m = D.load_mdlm()
for arm in todo:
    rows, t_all = [], 0.0
    for s in range(0, N, BS):
        batch = items[s:s + BS]
        bq = qs[s:s + BS]
        if arm == "ar":
            ids, att = D.prompts(tok_ar, bq)
            out, t = D.timed(lambda: D.ar_generate(ar, tok_ar, ids, att, gen_len=GEN))
            passes, tk = None, tok_ar
        else:
            kind, steps, block = re.match(r"(d|rand|thr)([\d.]+)_b(\d+)", arm).groups()
            ids, att = D.prompts(tok, bq)
            kw = dict(gen_len=GEN, block=int(block))
            if kind == "thr":
                kw.update(threshold=float(steps), steps=GEN)
            else:
                kw.update(steps=int(steps), remask="random" if kind == "rand" else "low_conf")
            (out, passes, _), t = D.timed(lambda: D.diffuse(m, tok.mask_token_id, ids, att, **kw))
            tk = tok
        t_all += t
        for i, it in enumerate(batch):
            txt, n = D.cut(tk, out[i].tolist())
            sc = D.score(txt, it)
            rows.append({"arm": arm, "id": it["id"], "kind": it["kind"], "answer": it["answer"],
                         "pred": sc["pred"], "correct": sc["correct"], "parsed": sc["parsed"],
                         "n_tokens": n, "hit_limit": n >= GEN, "repeat": D.repeats(txt),
                         "batch_passes": passes, "batch_seconds": round(t, 3), "text": txt})
        print(arm, s, "t=%.1f" % t, "passes", passes, flush=True)
    acc = sum(r["correct"] for r in rows)
    with open(f"{OUT}/{arm}.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print("DONE", arm, "acc", acc, "/", N, "wilson", O.wilson(acc, N), "secs %.1f" % t_all, flush=True)
