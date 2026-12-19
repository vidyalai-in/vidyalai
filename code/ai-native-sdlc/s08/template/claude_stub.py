#!/usr/bin/env python3
"""Stands in for `claude` when the published runner is tested: sends the run through the lab runner and prints its JSON."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".cache/vidyalai-scratch/cc/lab"))
import cc_run
a = sys.argv
r = cc_run.run(a[a.index("-p") + 1], os.getcwd(), part="s08", arm="template", task="template", model=a[a.index("--model") + 1], timeout=900)
print(json.dumps({"is_error": r["is_error"], "total_cost_usd": r["run_cost_usd"], "result": r["result_text"][:200]}))
