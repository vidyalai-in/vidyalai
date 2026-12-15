"""Re-run one snippet in the given arms after its source changed (single calls through ledger.create).
Old rows move to runs/<arm>.<sid>-superseded.jsonl.  usage: rerun_snippet.py SID ARM [ARM ...]"""
import os
import json
import sys
import time
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/n04"))
import run  # noqa: E402

sid, arms = sys.argv[1], sys.argv[2:]
cl = run.ledger.client()
for arm in arms:
    path = run.OUT / f"{arm}.jsonl"
    rows = path.read_text().splitlines()
    old = [l for l in rows if json.loads(l).get("snippet") == sid]
    keep = [l for l in rows if l not in old]
    with (run.OUT / f"{arm}.{sid}-superseded.jsonl").open("a") as f:
        f.write("\n".join(old) + "\n")
    path.write_text("\n".join(keep) + "\n")
    for cid, s, code, bug, span in [i for i in run.items(arm) if i[1]["id"] == sid]:
        t0 = time.time()
        msg = run.ledger.create(cl, run.PART, note=f"n04 rerun {arm}", **run.params(arm, code, s["lang"]))
        row = run.record(arm, cid, s, bug, span, msg, time.time() - t0)
        print(cid, row["score"], flush=True)
