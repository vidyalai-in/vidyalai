"""Merge issues/*.json (kept entries) + spec_draft.json into spec_all.json (all candidate tasks with issues)."""
import os
import json, glob
from pathlib import Path
H = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard"))
# Candidates dropped after the issue writer kept them (reason recorded in CHANGES.md).
OVERRIDE_DROP = {"4d9b8994": "per-repo cap of 8 for sympy; a second geometry-distance task next to sympy-triangle-radii-polydist", "a402ebfe": "per-repo cap of 8 for sympy; a third geometry-distance task", "40e375f6": "3-way revert left the base referencing a name from a later commit (NameError in every six.with_metaclass inference); not a realistic base", "b97b56cb": "3-way revert left the base inconsistent: a later fenced_code module imports a serializers constant the revert removed, so the fenced_code extension fails to import at base (35 visible tests fail); not a realistic base", "976ddf9a": "per-repo cap of 8 for sqlglot; smallest sqlglot change (most of the commit already worked at base)", "70c2a840": "per-repo cap of 8 for sqlglot; only one assertion of the change fails at base", "0f60478b": "3-way revert left the base calling a helper that no longer exists, so every `x IN (...)` crashes in every dialect; not a realistic base"}
out = {s["id"]: s for s in json.loads((H / "spec_draft.json").read_text())}
for f in sorted(glob.glob(str(H / "issues/*.json")), key=lambda f: (Path(f).name.startswith("lean-"), "-rev" in Path(f).name, f)):
    for e in json.loads(Path(f).read_text()):
        if e["decision"] != "keep" or e["commit"] in OVERRIDE_DROP:
            continue
        prev = out.get(e["id"], {})
        s = dict(id=e["id"], repo=e.get("repo", prev.get("repo")), commit=e.get("commit", prev.get("commit")),
                 kind=e.get("kind", prev.get("kind")), issue=e["issue"])
        if Path(f).name.startswith("lean-") or e.get("lean") or prev.get("issue_round") == "lean":
            s["issue_round"] = "lean"   # lean-style issue (round 2, or written lean from the start)
        if e.get("drop_f2p") or prev.get("drop_f2p"):
            e["drop_f2p"] = e.get("drop_f2p") or prev.get("drop_f2p")
            s["drop_f2p"] = e["drop_f2p"]
        if Path(f).name.startswith("lean-") and not e.get("lean", True):
            continue  # writer kept the round-1 text
        if "-rev" in Path(f).name or Path(f).name.startswith("lean-") or e["id"] not in out:  # rewrites win
            out[e["id"]] = s
if (H / "composite_spec.json").exists():  # composite tasks (several related commits, one merged issue)
    for c in json.loads((H / "composite_spec.json").read_text()):
        out[c["id"]] = c
(H / "spec_all.json").write_text(json.dumps(list(out.values()), indent=1))
print(len(out))
