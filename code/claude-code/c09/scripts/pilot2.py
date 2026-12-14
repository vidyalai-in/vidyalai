import os
import sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c09_mcp as L
wd = L.new_workdir("pilot2")
r = L.run("/context", wd, "pilot-context", L.server_set(1), tool_search=None)
print(r["subtype"], r["num_turns"], r["run_cost_usd"], r["input_tokens"], r["cache_write"])
print(r["result_text"][:4000])
