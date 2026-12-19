"""Part 8: list tool calls in saved transcripts that name a path outside the run's own work dir."""
import json
import re
from pathlib import Path

RUNS = Path.home() / ".cache/vidyalai-scratch/cc/runs/s08"
n = 0
for p in sorted(RUNS.rglob("*.jsonl")):
    n += 1
    ev = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    cwd = next((e["cwd"] for e in ev if e.get("subtype") == "init"), "")
    for e in ev:
        if e.get("type") != "assistant":
            continue
        for b in e["message"].get("content", []):
            if isinstance(b, dict) and b.get("type") == "tool_use":
                s = json.dumps(b.get("input"))
                hits = [m for m in re.findall(r"/(?:tmp|home|mnt)/[\w./-]+", s) if not m.startswith(cwd)]
                hits += re.findall(r"\.\./[\w./-]*|evals/[\w./-]+", s)
                if hits:
                    print(p.parent.name, p.name, b["name"], sorted(set(hits))[:4])
print(n, "transcripts")
