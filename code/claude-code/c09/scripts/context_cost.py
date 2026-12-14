"""Part 9 demo 1: startup context cost with 0/1/5/15 toy servers, tool search default vs off vs auto.

A trivial prompt ("Reply with the single word OK.") in an empty work dir; we record the first (only) API
request's prompt tokens and the init event's tool list. A /context probe per key config gives the breakdown.
"""
import os
import json, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c09_mcp as L

CONFIGS = [(0, None, 2), (0, "false", 2), (1, None, 2), (1, "false", 2), (5, None, 2), (5, "false", 2),
           (15, None, 2), (15, "false", 2), (15, "auto", 1), (5, "auto:1", 1), (15, "auto:1", 1)]
PROBE = {(0, None), (0, "false"), (15, None), (15, "false"), (15, "auto"), (5, "auto:1")}
OUTF = L.OUT / "context_results.jsonl"

for n, ts, reps in CONFIGS:
    tag = f"n{n}-{ts or 'default'}"
    for rep in range(reps):
        wd = L.new_workdir(f"ctx-{tag}")
        try:
            rec = L.run("Reply with the single word OK.", wd, "ctx-" + tag, L.server_set(n), tool_search=ts, rep=rep)
            assert rec["sandbox_enabled"] is True and not rec["sandbox_warning"]
            evs = L.events(rec); ini = L.init_event(evs); calls = L.api_calls(evs)
            row = dict(n=n, tool_search=ts or "default", rep=rep, kind="prompt", subtype=rec["subtype"],
                       turns=rec["num_turns"], wall_s=rec["wall_s"], duration_ms=rec["duration_ms"],
                       cost=L.cc_run.cost_of(rec), first_call=calls[0] if calls else None,
                       prompt_tokens=L.prompt_tokens(calls[0]) if calls else None,
                       n_tools=len(ini.get("tools", [])), n_mcp_tools=sum(t.startswith("mcp__") for t in ini.get("tools", [])),
                       has_toolsearch="ToolSearch" in ini.get("tools", []),
                       mcp_servers=ini.get("mcp_servers"), transcript=rec["transcript"])
            with open(OUTF, "a") as f:
                f.write(json.dumps(row) + "\n")
            print(tag, rep, row["prompt_tokens"], calls[0], row["n_tools"], row["n_mcp_tools"], row["wall_s"], flush=True)
        finally:
            shutil.rmtree(wd, ignore_errors=True)
    if (n, ts) in PROBE:
        wd = L.new_workdir(f"ctxp-{tag}")
        try:
            rec = L.run("/context", wd, "ctxprobe-" + tag, L.server_set(n), tool_search=ts)
            row = dict(n=n, tool_search=ts or "default", kind="context", text=rec["result_text"], transcript=rec["transcript"])
            with open(OUTF, "a") as f:
                f.write(json.dumps(row) + "\n")
            print(tag, "probe", rec["result_text"][:700].replace("\n", " | "), flush=True)
        finally:
            shutil.rmtree(wd, ignore_errors=True)
