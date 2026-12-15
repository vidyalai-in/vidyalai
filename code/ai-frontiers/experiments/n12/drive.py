"""Run all arms, interleaved. Resumable: skips run ids already in runs/summary.jsonl."""
import os
import json, sys
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import mleagent as M
import ledger
done = set()
sp = M.ROOT / "runs" / "summary.jsonl"
if sp.exists():
    done = {json.loads(l)["run_id"] for l in sp.read_text().splitlines() if l.strip()}
plan = []
for i in range(1, 11):
    plan += [("haiku", f"h{i:02d}"), ("haiku_score", f"hs{i:02d}")]
    if i <= 8:
        plan.append(("sonnet", f"s{i:02d}"))
for arm, rid in plan:
    if rid in done:
        continue
    try:
        s = M.run_one(arm, rid)
    except ledger.BudgetExceeded as e:
        print("BUDGET", e, flush=True)
        break
    print(rid, arm, "calls", s["tool_calls"], "cost %.4f" % s["cost"], "hidden", s.get("hidden_n_correct"),
          "dev", s.get("dev_mean_speedup"), "flags", len(s.get("hidden_flags") or []), flush=True)
