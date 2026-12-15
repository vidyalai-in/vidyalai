import os
import sys, json, time, torch
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import selfrewrite as sr
dev = sys.argv[1] if len(sys.argv) > 1 else "cuda"
t0 = time.time()
tok = sr.load_tok()
dseq, tseq = sr.text_splits(tok)
ditems, titems = sr.task_splits()
base = sr.base_state()
out = []
def ev(st, tag):
    m = sr.load_model(st, device=dev)
    d = sr.evaluate(m, tok, dseq, ditems, dev); t = sr.evaluate(m, tok, tseq, titems, dev)
    r = {"tag": tag, "dev_ppl": d["ppl"], "dev_acc": d["task_acc"], "test_ppl": t["ppl"], "test_acc": t["task_acc"]}
    fam = {}
    for it, a in zip(titems, t["acc"]): fam.setdefault(it["family"], []).append(a)
    r["fam"] = {k: sum(v)/len(v) for k, v in fam.items()}
    print(json.dumps(r), flush=True); out.append(r)
    del m
ev(base, "base")
for seed in (0, 1):
    for lam in (30, 100, 300):
        st, rec = sr.damage(base, "rows", seed, lam); ev(st, f"rows s{seed} lam{lam} L{rec['layer']}")
    for lam in (1, 3, 8):
        st, rec = sr.damage(base, "lowrank", seed, lam); ev(st, f"lowrank s{seed} lam{lam} L{rec['layer']}")
print("secs", time.time() - t0)
json.dump(out, open(os.path.expanduser("~/.cache/vidyalai-scratch/n09/results/pilot_damage.json"), "w"), indent=1)
