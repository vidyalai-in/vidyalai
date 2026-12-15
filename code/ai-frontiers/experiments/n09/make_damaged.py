"""Build the 6 damaged copies (2 kinds x 3 seeds) as self-contained model dirs for the sandbox.
The damage record stays in damaged/records.json, outside every sandbox bind."""
import os
import sys, json, shutil
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import selfrewrite as sr
from safetensors.torch import save_file
base = sr.base_state()
recs = {}
for kind in ("rows", "lowrank"):
    for seed in (0, 1, 2):
        inst = f"{kind}_s{seed}"
        st, rec = sr.damage(base, kind, seed)
        d = sr.N09 / "damaged" / inst
        d.mkdir(parents=True, exist_ok=True)
        for f in ("config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json",
                  "special_tokens_map.json", "vocab.json", "merges.txt"):
            shutil.copy(sr.MODEL_DIR / f, d / f)
        save_file({k: v.contiguous() for k, v in st.items()}, str(d / "model.safetensors"), metadata={"format": "pt"})
        rec["detector"] = sr.detect(st)
        recs[inst] = rec
        print(inst, rec, flush=True)
json.dump(recs, open(sr.N09 / "damaged" / "records.json", "w"), indent=1)
# dev data for the sandbox (no test data ever goes here)
tok = sr.load_tok()
dseq, _ = sr.text_splits(tok)
ditems, _ = sr.task_splits()
json.dump({"text_ids": dseq, "items": ditems}, open(sr.N09 / "damaged" / "dev.json", "w"))
