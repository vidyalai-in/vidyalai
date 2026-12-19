#!/usr/bin/env python3
"""A model-free stand-in for `claude`: applies a saved run's patch and prints that run's saved stream-json output.
REPLAY = comma-separated config/case/rep, used in turn."""
import json, os, subprocess, sys
from pathlib import Path
H = Path.home() / ".cache/vidyalai-scratch"
n = Path(os.environ["REPLAY_COUNT"]); i = int(n.read_text() or 0) if n.exists() else 0; n.write_text(str(i + 1))
assert not Path("evals").exists(), "the agent can see the checks"
assert Path("CLAUDE.md").exists() and Path(".claude/skills/lendline-policies/SKILL.md").exists()
p = os.environ["REPLAY"].split(",")[i]
if p == "ERR":
    print(json.dumps({"type": "result", "is_error": True, "result": "rate limit"})); sys.exit(1)
c, case, rep = p.split("/")
r = next(r for r in map(json.loads, open(H / "sdlc/s08/results.jsonl")) if (r["config"], r["case"], r["rep"]) == (c, case, int(rep)))
subprocess.run(["git", "apply", "-"], input=(H / f"sdlc/s08/patches/{c}-{case}-r{rep}.diff").read_text(), text=True, check=True)
print((H / "cc/runs/s08" / c / r["transcript"]).read_text(), end="")
