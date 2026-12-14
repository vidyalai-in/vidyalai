"""Append rubric judgments: python judge.py 'key=T' 'key=F' 'key=E' (T: the planted bug, F: not it, E: the bug, elsewhere)."""
import os
import json, sys
from pathlib import Path
p = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c11/judgments.json"))
J = json.loads(p.read_text()) if p.exists() else {}
for a in sys.argv[1:]:
    k, v = a.rsplit("=", 1)
    J[k] = {"T": True, "F": False, "E": "elsewhere"}[v]
p.write_text(json.dumps(J, indent=1)); print(len(J))
