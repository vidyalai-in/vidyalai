"""Label non-bug findings: python label.py 'key=confirmed|note' ... Labels: confirmed (wrong behaviour introduced by the
PR, reproduced), preexisting (real, reproduced, but already on main), unconfirmed (plausible, not reproduced),
wrong (claim false, or not a correctness bug)."""
import os
import json, sys
from pathlib import Path
p = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c11/fp_labels.json")); n = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c11/fp_notes.json"))
L = json.loads(p.read_text()) if p.exists() else {}; N = json.loads(n.read_text()) if n.exists() else {}
for a in sys.argv[1:]:
    k, v = a.split("=", 1)
    lab, _, note = v.partition("|")
    assert lab in ("confirmed", "preexisting", "unconfirmed", "wrong"), lab
    L[k] = lab; N[k] = note
p.write_text(json.dumps(L, indent=1)); n.write_text(json.dumps(N, indent=1)); print(len(L))
