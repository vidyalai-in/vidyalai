import os
import sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c09_mcp as L
wd = L.new_workdir("pilot")
for arm, ts in [("pilot-ts-default", None), ("pilot-ts-false", "false")]:
    r = L.run("Reply with the single word OK.", wd, arm, L.server_set(1), tool_search=ts)
    evs = L.events(r); ini = L.init_event(evs)
    print(arm, "sandbox", r["sandbox_enabled"], r["sandbox_warning"], r["subtype"], r["num_turns"], r["wall_s"], r["run_cost_usd"])
    print(" tools:", [t for t in ini.get("tools", []) if t.startswith("mcp") or t in ("ToolSearch",)][:30], len(ini.get("tools", [])))
    print(" mcp_servers:", ini.get("mcp_servers"), ini.get("mcp_server_errors"))
    print(" calls:", L.api_calls(evs))
    print(" result:", r["result_text"][:200])
