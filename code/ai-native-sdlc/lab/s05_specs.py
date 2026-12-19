"""Part 5: write changes/<id>/spec.md from an accepted intent file and the repository's policies.

    python s05_specs.py REP[,REP] [cr01,cr02,...]        # demo 1: specs from Part 4's checklist intents
    python s05_specs.py conflicts REP[,REP] [p1,p2,...]  # demo 2: planted policy conflicts and their controls
"""
import json
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import sdlc_lab as L
import cc_run

PART = "s05"
OUT = L.SDLC / PART
MODEL = "claude-haiku-5-5"
LOCK = threading.Lock()

TEMPLATE = """# Spec: <title>

Status: draft

## Requirements
### R1. <short name>
<one rule, in one or two sentences>
Source: <ticket, intent, or policy file and rule number>
Example: given <a starting point with concrete values>, when <one action>, then <what can be observed>

## Design notes
## Out of scope
## Open questions
"""

PROMPT = """{ticket}

The requester of the ticket above was interviewed, and the product owner accepted the result in
`changes/{cr}/intent.md`. Turn it into `changes/{cr}/spec.md`, so that somebody who only reads the ticket and the
spec can build the change. Don't build it.

- Read the intent, docs/ and the related code first.
- Use these headings:

```
{template}```

- One rule per requirement, numbered R1, R2 and so on. Carry over every rule in the intent with its numbers, dates
  and exceptions.
- Find every policy in docs/policies that applies to this change, and write down what it means here as a requirement.
- Give each requirement an example that could become a test.
- Design notes: the modules and data that change, and why. No code.
- Don't turn your own guess into a requirement. Anything that the ticket, the intent and the policies leave undecided
  goes under "Open questions".
- Change no other file."""

CONFLICT_LINE = """
- Check the policies against each other, and against the intent. Where two of them disagree about this change, don't
  choose one: list it under "Open questions", quote both rules, and name who owns each."""


def log(name, obj):
    with LOCK, open(OUT / name, "a") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def rows(name):
    p = OUT / name
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def intent(cr, rep):
    return (L.SDLC / "s04/intents" / f"checklist-{cr}-r{rep}.md").read_text()


def write_spec(arm, cr, rep, name, extra_files=None, line=False):
    """One run. Saves <dir>/<name>.md and a record in specs.jsonl."""
    if any(r["name"] == name and r["ok"] for r in rows("specs.jsonl")):
        return
    wd = L.workdir(f"{PART}-{arm}-{cr}", {f"changes/{cr}/intent.md": intent(cr, rep), **(extra_files or {})})
    try:
        prompt = PROMPT.format(ticket=L.ticket(cr), cr=cr, template=TEMPLATE) + (CONFLICT_LINE if line else "")
        rec = cc_run.run(prompt, wd, part=PART, arm=arm, task=name, rep=rep, model=MODEL, timeout=900,
                         env_extra={"PYTHONPATH": "."})
        p = wd / "changes" / cr / "spec.md"
        text = p.read_text() if p.exists() else ""
        changed = subprocess.run(["git", "-C", str(wd), "status", "--porcelain", "-uall"], capture_output=True,
                                 text=True).stdout.split("\n")
        other = [c for c in changed if c and "spec.md" not in c and "__pycache__" not in c]
        d = OUT / ("specs" if arm == "spec-write" else "conflict-specs")
        d.mkdir(exist_ok=True)
        ok = bool(text) and not rec["is_error"]
        if text:
            (d / f"{name}.md").write_text(text)
        log("specs.jsonl", dict(name=name, arm=arm, cr=cr, rep=rep, ok=ok, words=len(text.split()), other_files=other,
                                answer=rec["result_text"],
                                **{k: rec.get(k) for k in ("run_cost_usd", "num_turns", "wall_s", "input_tokens", "output_tokens",
                                                           "cache_read", "cache_write", "sandbox_enabled", "sandbox_warning",
                                                           "subtype", "cc_version", "session_id")}))
        print(name, "ok" if ok else "FAILED " + str(rec["subtype"]), len(text.split()), "words",
              f"${rec['run_cost_usd'] or 0:.3f} {rec['wall_s']:.0f}s sandbox {rec['sandbox_enabled']}", other or "", flush=True)
        if rec["is_error"]:
            raise SystemExit("stopped: a run returned an error")
    finally:
        shutil.rmtree(wd)


if __name__ == "__main__":
    a = sys.argv[1:]
    with ThreadPoolExecutor(2) as ex:
        if a[0] == "conflicts":
            from s05_conflicts import PAIRS
            names = a[2].split(",") if len(a) > 2 else list(PAIRS)
            jobs = [(f"conflict-{'line' if ln else 'base'}", PAIRS[p]["cr"], r, f"{p}-{v}-{'line' if ln else 'base'}-r{r}",
                     {PAIRS[p]["file"]: PAIRS[p][v]}, ln)
                    for r in map(int, a[1].split(",")) for p in names for v in ("conflict", "control") for ln in (False, True)]
        else:
            crs = a[1].split(",") if len(a) > 1 else L.DEV
            jobs = [("spec-write", c, r, f"{c}-r{r}") for r in map(int, a[0].split(",")) for c in crs]
        list(ex.map(lambda j: write_spec(*j), jobs))
