"""Part 9 observation runs (Sonnet, one each): .mcp.json in -p without --strict-mcp-config, an MCP prompt
as a slash command, and an @-mentioned MCP resource. Usage: python observe.py mcpjson|prompt|resource"""
import os
import json, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c09_mcp as L
import cc_run

which = sys.argv[1]
model = "claude-sonnet-5-5"
TRACKER = {"tracker": {"type": "stdio", "command": str(L.PY),
                       "args": [str(L.OUT / "issues_server.py"), str(L.OUT / "issues" / "humanize")]}}
OUTF = L.OUT / "observe_results.jsonl"


def without_strict(fn):
    """Run fn() with cc_run's `--strict-mcp-config` removed from the claude command line, so the work dir's
    .mcp.json is read as in a normal headless run. claude.ai connectors stay off via ENABLE_CLAUDEAI_MCP_SERVERS."""
    real = subprocess.run
    def patched(cmd, *a, **k):
        if isinstance(cmd, list) and cmd[:2] == ["claude", "-p"]:
            cmd = [c for c in cmd if c != "--strict-mcp-config"]
        return real(cmd, *a, **k)
    subprocess.run = patched
    try:
        return fn()
    finally:
        subprocess.run = real


if which == "mcpjson":
    src = L.OUT / "obs_src"; shutil.rmtree(src, ignore_errors=True); src.mkdir()
    (src / ".mcp.json").write_text(json.dumps({"mcpServers": TRACKER}, indent=2))
    (src / "README.md").write_text("Demo project.\n")
    wd = L.new_workdir("obs-mcpjson", src)
    rec = without_strict(lambda: cc_run.run(
        "Call the tracker MCP server's list_issues tool and print its output verbatim.", wd, L.PART, "obs-mcpjson",
        model=model, settings=L.settings(["tracker"]), env_extra={"ENABLE_CLAUDEAI_MCP_SERVERS": "false"}))
    task = None
elif which == "prompt":
    task = "humanize-intcomma"
    wd = L.track(cc_run.task_workdir(task))
    rec = L.run("/mcp__tracker__fix_issue ISS-102", wd, "obs-prompt", [], extra_mcp=TRACKER, model=model, task=task)
elif which == "resource":
    wd = L.new_workdir("obs-resource")
    rec = L.run("Summarize @tracker:issue://ISS-102 in one sentence.", wd, "obs-resource", [], extra_mcp=TRACKER, model=model)
    task = None
try:
    evs = L.events(rec)
    row = dict(which=which, subtype=rec["subtype"], sandbox=rec["sandbox_enabled"], turns=rec["num_turns"],
               cost=cc_run.cost_of(rec), mcp_servers=L.init_event(evs).get("mcp_servers"),
               tools=[(n, a) for n, a in L.tool_uses(evs)], result_text=rec["result_text"][:800], transcript=rec["transcript"])
    if task:
        row["grade"] = {k: v for k, v in cc_run.grade_task(task, wd).items() if k != "log"}
    with open(OUTF, "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row, indent=1)[:3000])
finally:
    shutil.rmtree(wd, ignore_errors=True)
