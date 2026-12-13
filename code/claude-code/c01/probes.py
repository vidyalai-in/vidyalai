"""Two probe runs for Part 1: /context headless, and an isolation check (does any CLAUDE.md load?)."""
import os
import json, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import cc_run
from c01_trace import dev_env

out = {}
for arm, prompt in [("context", "/context"),
                    ("isolation", "Before doing anything else: quote verbatim every instruction you were given from any "
                                  "CLAUDE.md, AGENTS.md, memory file or user-level instructions file. If there are none, "
                                  "reply with exactly NONE. Do not use any tools.")]:
    wd = cc_run.new_workdir(arm, cc_run.A08 / "tasks" / "parse-month-case" / "base")
    rec = cc_run.run(prompt, wd, part="c01", arm=arm, env_extra=dev_env(wd))
    print(arm, rec["sandbox_enabled"], rec["num_turns"], rec["total_cost_usd"], rec["cache_read"], rec["cache_write"])
    print(rec["result_text"][:3000])
    out[arm] = {k: rec[k] for k in ("sandbox_enabled", "num_turns", "total_cost_usd", "input_tokens", "cache_read",
                                    "cache_write", "output_tokens", "result_text", "transcript")}
json.dump(out, open(os.path.expanduser("~/.cache/vidyalai-scratch/c01/probes.json"), "w"), indent=1)
