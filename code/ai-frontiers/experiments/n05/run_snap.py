"""Record which pass commits each canvas position, for one item, two schedules."""
import os
import json, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
import torch
from lab import difflm as D, openweights as O

items = D.make_easy_items(100, seed=505)
tok, m = D.load_mdlm()
mid = tok.mask_token_id
# check that the two-way mask changes the model's output (it would not if transformers ignored it)
_i, _a = D.prompts(tok, ["Hello there, how are you?"])
with torch.no_grad():
    lb = m(input_ids=_i, attention_mask=D.full_mask(_a)).logits.float()
    lc = m(input_ids=_i, attention_mask=_a).logits.float()
chk = {"max_abs_logit_diff_all": (lb - lc).abs().max().item(),
       "max_abs_logit_diff_last_pos": (lb[:, -1] - lc[:, -1]).abs().max().item(),
       "first_pos_diff": (lb[:, 0] - lc[:, 0]).abs().max().item()}
json.dump(chk, open(os.path.expanduser("~/.cache/vidyalai-scratch/n05/runs/maskcheck.json"), "w"))
print("maskcheck", chk)
out = open(os.path.expanduser("~/.cache/vidyalai-scratch/n05/runs/snapshots.jsonl"), "w")
for idx in (0, 1, 2, 3):
    it = items[idx]
    ids, att = D.prompts(tok, [D.PROMPT.format(q=it["question"])])
    for block in (128, 32):
        x, passes, snaps = D.diffuse(m, mid, ids, att, gen_len=128, steps=32, block=block, snap_every=1)
        order = [None] * 128
        for p, row in snaps:
            for j, t in enumerate(row):
                if order[j] is None and t != mid:
                    order[j] = p
        txt, n = D.cut(tok, x[0].tolist())
        rec = {"id": it["id"], "question": it["question"], "answer": it["answer"], "block": block,
               "steps": 32, "tokens": [tok.decode([t]) for t in x[0].tolist()], "commit_pass": order,
               "n_answer_tokens": n, "text": txt, "correct": D.score(txt, it)["correct"],
               "views": {str(p): D.show(tok, row, mid) for p, row in snaps if p in (4, 8, 12, 16, 24, 32)}}
        out.write(json.dumps(rec) + "\n")
        print(it["id"], block, rec["correct"], repr(txt[:120]))
        for p in ("4", "8", "16"):
            print("  ", p, repr(rec["views"][p][:200]))
