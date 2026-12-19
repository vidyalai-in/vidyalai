"""Part 16, added after the first results: a second grading of the same patches with two assumptions of the hidden tests removed.

cr15's tests add equipment with a work_id, which nothing the agent could read or ask for settles: here an app that refuses it may register
equipment without one. cr16's tests read the report through the API policy's list shape: here a bare list is read too, except by the
test of that policy (F9). The frozen tests in crs/ are untouched and give the headline numbers.   python s16_lenient.py -> s16/lenient.json
"""
import json
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import s16_loop as X
import sdlc_lab as L
from s16_fixtests import apply

EDITS = {
    "cr15": [('    r = add(lib, work, kind="equipment"); assert', '    r = add(lib, work, kind="equipment")\n    if r.status == 400:\n'
              '        r = lib.api.post("/copies", {"kind": "equipment"}, staff="s1")\n    assert')],
    "cr16": [('    return r.data["items"]', '    return r.data if isinstance(r.data, list) else r.data["items"]')]}


def main():
    top = Path(tempfile.mkdtemp(prefix="s16-len-"))
    try:
        for cr, edits in EDITS.items():
            shutil.copytree(L.CRS / cr, top / cr)
            p = top / cr / "test_hidden.py"
            text = p.read_text()
            for a, b in edits:
                assert text.count(a) == 1
                text = text.replace(a, b)
            p.write_text(text)
        frozen, L.CRS = L.CRS, top

        def one(r):
            d = top / r["patch"][:-5]
            apply(r["patch"], d)
            g = L.grade(r["task"], d)
            return dict(arm=r["arm"], task=r["task"], rep=r["rep"], model=r["model"], frozen=r["grade"]["passed"], lenient=g["passed"],
                        gained=[k for k, v in g["facts"].items() if v and not r["grade"]["facts"][k]],
                        lost=[k for k, v in g["facts"].items() if not v and r["grade"]["facts"][k]], kinds=g["kinds"])
        with ThreadPoolExecutor(4) as ex:
            out = list(ex.map(one, [r for r in X.rows("results.jsonl") if r["task"] in EDITS]))
        L.CRS = frozen
    finally:
        shutil.rmtree(top)
    (X.OUT / "lenient.json").write_text(json.dumps(out, indent=1))
    for r in out:
        if r["gained"] or r["lost"]:
            print(r["arm"], r["task"], r["rep"], r["model"], r["frozen"], "->", r["lenient"], "gained", r["gained"], "lost", r["lost"])


if __name__ == "__main__":
    main()
