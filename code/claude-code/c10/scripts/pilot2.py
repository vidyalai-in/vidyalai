import os
import json, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c10_plugins as L
r = L.run("pilot", "Reply with OK.", "p3", plugin_dirs=[L.PLUGIN], note="pilot nonstrict", nonstrict=True, max_turns=1)
L.save(r, "pilot.jsonl")
print(json.dumps({k: r.get(k) for k in ("sandbox_enabled","is_error","subtype","num_turns","run_cost_usd","transcript","result_text","unexpected_mcp","other_mcp_tools")}, indent=1))
p = r.get("parse", {}); print(p.get("init_mcp"), p.get("init_tools_mcp"), p.get("n_init_tools"), p.get("first_request"), p.get("first_request_usage"))
