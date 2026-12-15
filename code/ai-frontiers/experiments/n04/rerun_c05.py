"""Re-run the c05 patched twin after correcting its patch (the first patch left a >4 GB overflow path).
Old rows move to runs/<arm>.c05-superseded-v2.jsonl; new rows come from single calls through ledger.create."""
import os
import json
import sys
import time
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/n04"))
import run  # noqa: E402

cl = run.ledger.client()
for arm in ("haiku_patched", "sonnet_patched"):
    path = run.OUT / f"{arm}.jsonl"
    rows = path.read_text().splitlines()
    keep = [l for l in rows if json.loads(l).get("snippet") != "c05"]
    (run.OUT / f"{arm}.c05-superseded-v2.jsonl").write_text("\n".join(l for l in rows if l not in keep) + "\n")
    path.write_text("\n".join(keep) + "\n")
    for cid, s, code, bug, span in [i for i in run.items(arm) if i[1]["id"] == "c05"]:
        t0 = time.time()
        msg = run.ledger.create(cl, run.PART, note=f"n04 rerun {arm}", **run.params(arm, code, s["lang"]))
        row = run.record(arm, cid, s, bug, span, msg, time.time() - t0)
        print(cid, row["score"]["flagged"], row["text"][:200])
