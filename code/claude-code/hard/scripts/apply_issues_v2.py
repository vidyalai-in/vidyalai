"""Copy the v2 issue texts (issues/v2-composites.json, issues/v2-singles.json, the subs retry) into
spec_v2_cands.json and into each built task's task.json (issue field only). Prints tasks whose drop_f2p
changed (those must be rebuilt with build_v2.py)."""
import os
import json
from pathlib import Path
H = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard"))
spec = json.loads((H / "spec_v2_cands.json").read_text())
iss = json.loads((H / "issues/v2-composites.json").read_text())
singles = {}
for fn in ("v2-singles.json", "v2-packaging.json"):
    if (H / "issues" / fn).exists():
        for e in json.loads((H / "issues" / fn).read_text()):
            singles[e["id"]] = e
old = json.loads((H / "tasks_unused/sympy-subs-bound-free/task.json").read_text())["issue"].rstrip()
iss["sympy-subs-bound-free-2"] = old + ("\n\n(The full SymPy test suite takes hours; `pytest sympy/core/tests/test_function.py "
                                        "sympy/polys/tests/test_polytools.py` covers this area.)\n")
for e in spec:
    if e["id"] in singles:
        s = singles[e["id"]]
        if s["decision"] != "keep":
            e["dropped"] = s.get("drop_reason", "issue writer dropped it")
            continue
        e["issue"] = s["issue"]
        if (s.get("drop_f2p") or {}) != e.get("drop_f2p", {}):
            e["drop_f2p"] = s.get("drop_f2p") or {}
            print("REBUILD", e["id"])
    elif e["id"] in iss:
        e["issue"] = iss[e["id"]]
    e["issue_round"] = "lean-v2"
    tj = H / "tasks" / e["id"] / "task.json"
    if tj.exists() and e["issue"] != "TBD":
        t = json.loads(tj.read_text()); t["issue"] = e["issue"]; tj.write_text(json.dumps(t, indent=1))
(H / "spec_v2_cands.json").write_text(json.dumps(spec, indent=1))
print([(e["id"], e["issue"][:40]) for e in spec if e["issue"] == "TBD"])
