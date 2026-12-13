"""Write the diagram generators' data blocks from summary.json and run them."""
import os
import json
import subprocess
from pathlib import Path

S = json.loads(Path(os.path.expanduser("~/.cache/vidyalai-scratch/c04/summary.json")).read_text())
REPO = Path(__file__).resolve().parents[2]
tl = {a: [[round(x / 1000, 2) for x in bug] for bug in S["timeline"][a]] for a in ("long", "fresh", "compact")}
cost = {a: (S["arms"][a]["cost_per_bug_incl_compaction"], *S["arms"][a]["cost_per_bug_ci"]) for a in ("long", "fresh", "compact")}
src = Path(REPO / "diagrams/c04-context-timeline.py").read_text()
start, end = src.index("# DATA START"), src.index("# DATA END")
data = f"# DATA START\nTIMELINE = {json.dumps(tl)}\n"
src = src[:start] + data + src[end:]
Path(REPO / "diagrams/c04-context-timeline.py").write_text(src)
print(json.dumps(tl)[:300])
print(cost)
