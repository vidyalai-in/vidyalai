"""Part 9 demo 3: a small custom MCP server (tracker) for a real job: fixing a bug from an issue ID.

Arms: tracker (prompt names the issue ID; the issue text is only in the MCP server, whose files live under
/home where the sandbox can't read) vs pasted (issue text in the prompt, no MCP). Graded by the hidden tests.
Usage: python tracker.py ARM REP TASK_ID...
"""
import os
import json, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c09_mcp as L
import cc_run

IDX = json.loads((L.OUT / "issues" / "index.json").read_text())
TASKS = {t["id"]: t for t in cc_run.load_tasks()}
TAIL = ("Find the cause in the library's source code and fix it there, with the smallest change that resolves "
        "the issue without breaking other behaviour. Hidden tests will check your fix, and any changes you make to "
        "existing test files are discarded before they run. Do not ask questions: nobody will answer. When you are "
        "done, reply with a two- or three-sentence summary of the cause and the fix.")
TRACKER_PROMPT = "Fix issue {iid} from this project's issue tracker (the tracker MCP server has the report). " + TAIL
PASTED_PROMPT = "A user has filed the issue below against this repository. " + TAIL + "\n\n<issue>\n{issue}\n</issue>"

arm, rep, ids = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
model = "claude-haiku-5-5"
for tid in ids:
    repo, iid = IDX[tid]
    wd = L.track(cc_run.task_workdir(tid))
    try:
        if arm == "tracker":
            extra = {"tracker": {"type": "stdio", "command": str(L.PY),
                                 "args": [str(L.OUT / "issues_server.py"), str(L.OUT / "issues" / repo)]}}
            rec = L.run(TRACKER_PROMPT.format(iid=iid), wd, "tracker", [], extra_mcp=extra, task=tid, rep=rep, model=model)
        else:
            rec = L.run(PASTED_PROMPT.format(issue=TASKS[tid]["issue"]), wd, "pasted", [], task=tid, rep=rep, model=model)
        assert rec["sandbox_enabled"] is True and not rec["sandbox_warning"]
        g = cc_run.grade_task(tid, wd)
        evs = L.events(rec)
        row = dict(task=tid, arm=arm, rep=rep, model=model, resolved=g.get("resolved"), grade={k: v for k, v in g.items() if k != "log"},
                   turns=rec["num_turns"], wall_s=rec["wall_s"], cost=cc_run.cost_of(rec), input=rec["input_tokens"],
                   cache_read=rec["cache_read"], cache_write=rec["cache_write"], output=rec["output_tokens"],
                   tools=[n for n, _ in L.tool_uses(evs)], mcp_servers=L.init_event(evs).get("mcp_servers"),
                   transcript=rec["transcript"], result_text=rec["result_text"][:600])
        with open(L.OUT / "tracker_results.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(tid, arm, row["resolved"], row["turns"], round(row["cost"], 4), row["tools"], flush=True)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
