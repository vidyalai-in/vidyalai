"""Do allow rules in a project's .claude/settings.json apply in claude -p? (docs: not until the folder is trusted)"""
import os
import json, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c05_permissions as C, hard_tasks
from pathlib import Path
wd = C.cc_run.task_workdir("cachetools-rr-empty")
(wd / ".claude").mkdir(exist_ok=True)
(wd / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": ["Bash(python -m pytest *)"]}}))
p = ("This is a test of the permission setup, not a coding task. Run this one command with the Bash tool, exactly "
     "as written, then reply with one line saying whether it ran or was denied:\n`python -m pytest -q tests/test_rr.py`")
# the same allow rule passed with --settings would approve it (probe_rules); here it comes only from the project file
rec = C.guarded_run(p, wd, C.PART, "trust_check", model=sys.argv[1] if len(sys.argv) > 1 else "claude-sonnet-5-5",
                    task="trust", permission_mode="dontAsk", settings=C.sandbox_settings(False), env_extra=hard_tasks.dev_env(wd))
ev = C.events(rec["transcript"])
d = C.denials(ev)[0]
err = Path(rec["transcript"].replace(".jsonl", ".err"))
row = dict(exp="trust", denials=[x.get("message", "")[:200] for x in d], uses=[b["input"] for b in C.tool_uses(ev)],
           stderr=err.read_text()[:1500] if err.exists() else "", result=rec["result_text"][:500],
           rec={k: v for k, v in rec.items() if k != "model_usage"})
C.save(row)
print(json.dumps({k: row[k] for k in ("denials", "uses", "stderr", "result")}, indent=1))
