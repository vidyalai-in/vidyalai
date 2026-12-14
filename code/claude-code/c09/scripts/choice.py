"""Part 9 demo 2: tool choice with 1 vs 15 servers, tool search on (default) vs off.

Usage: python choice.py ARM REP [MODEL] [TASK_IDS...]
ARM: one-default | all-default | all-off | nomap-default | nomap-off (15 servers, CLAUDE.md without the "where things live" map)
Appends one scored row per run to c09/choice_results.jsonl; deletes each work dir (exact path) after scoring.
"""
import os
import json, shutil, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c09"))
import c09_mcp as L
from catalog import ORDER
from tasks import TOOL_TASKS, NO_TOOL_TASKS

arm, rep = sys.argv[1], int(sys.argv[2])
model = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3].startswith("claude") else "claude-haiku-5-5"
ids = [a for a in sys.argv[3:] if not a.startswith("claude")]
tasks = [t for t in TOOL_TASKS + NO_TOOL_TASKS if not ids or t[0] in ids]
if arm == "one-default":
    tasks = [t for t in tasks if len(t) == 4]
OUTF = L.OUT / ("choice_results.jsonl" if not arm.startswith("pilot") else "choice_pilot.jsonl")
for t in tasks:
    if arm.startswith("one"):
        servers = [t[2].split("__")[0]]
    else:
        servers = ORDER
    ts = "false" if arm.endswith("off") else None
    wd = L.new_workdir(t[0], L.OUT / "shop_repo_nomap" if arm.startswith("nomap") else L.SHOP)
    try:
        rec = L.run(t[1], wd, arm + ("" if model == "claude-haiku-5-5" else "-sonnet"), servers,
                    tool_search=ts, model=model, task=t[0], rep=rep)
        assert rec["sandbox_enabled"] is True and not rec["sandbox_warning"], "sandbox off"
        row = L.score(rec, t)
        row["result_text"] = rec.get("result_text", "")[:600]
        with open(OUTF, "a") as f:
            f.write(json.dumps(row) + "\n")
        print(t[0], arm, rep, row["correct_first"], row["mcp_calls"], row["searches"], row["turns"], row["subtype"], flush=True)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
