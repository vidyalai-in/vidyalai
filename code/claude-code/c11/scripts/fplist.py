import os
import json, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c11/scripts")); sys.argv = ["x"]
import analyze as A
rows = A.load(); J = json.load(open(A.OUT / "judgments.json"))
L = json.load(open(A.OUT / "fp_labels.json")) if (A.OUT / "fp_labels.json").exists() else {}
for row in rows:
    for i, f in enumerate(row["_findings"] or []):
        k = A.key(row, i)
        if J.get(k) in (True, "elsewhere") or k in L:
            continue
        if row["truth"] and A.loc_match(f, row["truth"], row["task"]) and k not in J:
            continue
        print(f"{k} | {row['variant']} | {f.get('file')}:{f.get('line')} {f.get('severity')} | {f['description'][:330]}".replace("\n", " "))
