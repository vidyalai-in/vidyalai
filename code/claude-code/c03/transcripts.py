"""Transcript facts per arm: did the run open the memory file, CHANGES.md, app/errors.py; did it run pytest."""
import os
import json
import sys
from collections import defaultdict
from pathlib import Path

src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.path.expanduser("~/.cache/vidyalai-scratch/c03/results/runs.jsonl"))
model = sys.argv[2] if len(sys.argv) > 2 else "claude-haiku-5-5"
rows = [json.loads(l) for l in src.read_text().splitlines()]
rows = [r for r in rows if r["model"] == model]
agg = defaultdict(lambda: defaultdict(int))
for r in rows:
    calls = []
    for line in Path(r["transcript"]).read_text().splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("type") == "assistant":
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    calls.append(json.dumps(b["input"]))
    blob = "\n".join(calls)
    a = agg[r["arm"]]
    a["n"] += 1
    a["opened_memory_file"] += ("CLAUDE.md" in blob) or ("AGENTS.md" in blob)
    a["opened_changes"] += "CHANGES.md" in blob
    a["opened_errors_py"] += "errors.py" in blob
    a["ran_pytest"] += "pytest" in blob
    a["sandbox_denials"] += r.get("permission_denials", 0)
for arm, a in agg.items():
    print(arm, dict(a))
json.dump({k: dict(v) for k, v in agg.items()}, open(src.parent / f"transcript_facts_{model[7:12]}.json", "w"), indent=1)
