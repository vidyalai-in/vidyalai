"""Part 6: after the runs, check Part 5's specs, freeze the patches and plans, and write PATCHES-READY.md for Part 7."""
import hashlib
import subprocess
import sys

import sdlc_lab as L
from s06_run import OUT, rows

print(subprocess.run(["sha256sum", "-c", "--quiet", "SPECS.sha256"], cwd=L.SDLC / "s05", capture_output=True, text=True))
files = sorted([*(OUT / "patches").glob("*.diff"), *(OUT / "plans").glob("*.md")])
(OUT / "PATCHES.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT)}\n" for p in files))
res = [r for r in rows() if not r["is_error"]]
n = {a: sum(r["arm"] == a for r in res) for a in ("noplan", "plan", "drift", "relook")}
early = "--early" in sys.argv
if early:
    res = [r for r in res if r["arm"] in ("noplan", "plan")]
    files = [p for p in files if not p.name.startswith(("drift", "relook"))]
    (OUT / "PATCHES.sha256").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(OUT)}\n" for p in files))
else:
    assert sum(n.values()) == len(list((OUT / "patches").glob("*.diff")))
lines = []
for r in sorted(res, key=lambda r: (r["arm"], r["task"], r["rep"])):
    text = (OUT / "patches" / r["patch"]).read_text()
    tests = [l.split(" b/")[1] for l in text.splitlines() if l.startswith("diff --git ") and " b/tests/" in l]
    other = sorted({l.split(" b/")[1].split("/")[0] for l in text.splitlines() if l.startswith("diff --git ")} - {"tests", "lendline", "changes", "docs"})
    miss = [k for k, v in r["grade"]["facts"].items() if not v]
    lines.append(f"| `{r['patch']}` | {', '.join(tests) or 'none'} | {r['grade']['passed']}/{r['grade']['total']} | {' '.join(miss) or '-'} | {', '.join(other) or '-'} |")
notice = "EARLY NOTICE: `noplan` and `plan` are final and frozen. `drift` and `relook` are still running and will be added here.\n\n"
(OUT / "PATCHES-READY.md").write_text((notice if early else "") + f"""# Part 6 patches and plans are ready (frozen: `sha256sum -c PATCHES.sha256` in this directory)

- `patches/<arm>-<cr>-haiku-r<rep>.diff`: the run's whole diff against the base app (code, tests, docs, and plan.md where a run edited it).
  cr = cr01..cr12, rep = 0 | 1. Claude Haiku 5.5, default effort, Claude Code 2.1.353, sandbox on.
- Arms ({', '.join(f'{k} {v}' for k, v in n.items())}):
  - `noplan`: ticket + Part 5's spec (`s05/specs/<cr>-r<rep>.md`).
  - `plan`: the same, plus `plans/<cr>-r<rep>.md`, written first in its own session. Plans name a test for every requirement.
  - `drift`: starts from the finished `plan` patch; a fresh session got the output of `lab/s06_plan_check_asrun.py` once. It exists only where that
    check found something. Where it is missing, the drift arm's final state is the `plan` patch.
  - `relook`: starts from the same `plan` patch; the session was told to look again, with no script output. It exists for every change.
- Rebuild a run's code with `sdlc_lab.from_patch("s06", "<name>.diff")`. It copies the app and applies the patch. Patches that edit
  `changes/<cr>/plan.md` need that file first (copy it from `plans/`), or `git apply --exclude='changes/*'`.
- Who wrote the tests: every file under `tests/` in a patch was written or edited by the coding session itself, in the same session as the code
  (in `drift` and `relook`, some by the second session). Every arm was told to write the spec's rule numbers next to each test (`# R3, R4`)
  and to run the suite. The app's 24 original tests are in `app/tests`. The hidden tests are never in a patch.
- Grades are in `results.jsonl` (`grade.facts`, one hidden test per fact). Both facts columns below are from there.
- Last column: top-level paths outside lendline/, tests/, docs/ and changes/. `mutcheck` and the like are scratch copies that a run left behind:
  leave them out when you run or mutate the tests.

| Patch | Test files changed | Facts passed | Facts missed | Stray paths |
|---|---|---|---|---|
""" + "\n".join(lines) + "\n")
print(n, len(files), "files frozen")
