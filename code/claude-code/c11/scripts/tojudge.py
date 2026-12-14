import os
import json, sys
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c11/scripts")); sys.argv = ["x"]
import analyze as A
rows = A.load()
J = json.load(open(A.OUT / "judgments.json"))
seen = set(json.load(open(A.OUT / "judged_seen.json"))) if (A.OUT / "judged_seen.json").exists() else set()
for row in rows:
    t = row["truth"]
    if not t:
        continue
    for i, f in enumerate(row["_findings"] or []):
        k = A.key(row, i)
        if k in J or k in seen:
            continue
        m = A.loc_match(f, t, row["task"])
        print(f"{k} | {m or '-'} | {f.get('file')}:{f.get('line')} truth {t['lines']} | {f['description'][:300]}".replace("\n", " "))
