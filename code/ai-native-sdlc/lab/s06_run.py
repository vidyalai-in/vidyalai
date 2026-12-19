"""Part 6: build the same specs without a plan, with a plan, and with a plan plus one round of feedback.

    python s06_run.py build 0,1 [cr01,...]     # arms noplan and plan (the plan is written in its own session first)
    python s06_run.py second 0,1 [cr01,...]    # arms drift and relook, both starting from the finished plan build

noplan: ticket + spec. plan: ticket + spec + plan.md. drift: the plan build, then a fresh session gets the output of
plan_check.py once; where the check is clean there is no second session. relook: the same start for every change, but the
session is only told to look again (the control for a second pass).
"""
import json
import os
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run

PART, MODEL = "s06", "claude-haiku-5-5"
OUT = L.SDLC / PART / os.environ.get("S06_SUB", "")        # S06_SUB=pilot keeps pilot data apart
CHECK = Path(__file__).with_name("s06_plan_check_asrun.py")      # frozen; s06_plan_check.py is the published version
LOCK = threading.Lock()

TEMPLATE = """# Plan: <title>

Spec: changes/<id>/spec.md
Status: draft

## Files
- `<path>` (<change, new or delete>): <what changes in it>

## Order of work
1. <a step that leaves the tests passing> (<requirement numbers>)

## Proof
- <requirement number>: <test file and test name>

## Risks
- <what could break, and how you would notice>

## Not in this change
- <something nearby that stays as it is>
"""

PLAN = """{ticket}

The requirements for this change are written down in `changes/{cr}/spec.md`. Write the plan for building it in
`changes/{cr}/plan.md`, so that an engineer who has only the ticket, the spec and the plan can build the change.
Don't build it.

- Read the spec, docs/ and the code that will change first.
- Use these headings:

```
{template}```

- Files: every file that will be changed, added or deleted, tests and docs included. One file per line, path first.
- Proof: every requirement in the spec, one per line, with the test that will prove it. If one needs no new test,
  write "no new test" and the reason on its line.
- Refer to the spec's requirements by number. Don't repeat or change their rules.
- No code.
- Change no other file."""

SPEC_ONLY = "\n\nThe requirements for this change are written down in `changes/{cr}/spec.md`. Read it first and follow it."
WITH_PLAN = ("\n\nThe requirements for this change are written down in `changes/{cr}/spec.md`, and the agreed plan for "
             "building it in `changes/{cr}/plan.md`. Read both first and follow them. If you have to depart from the plan, "
             "update plan.md in the same change and say why.")
IDS = ("\n\nNext to each test you add, write the numbers of the spec requirements it proves in a comment, each number "
       "written out, for example `# R3, R4`.")
BUILT = ("\n\nThe requirements for this change are written down in `changes/{cr}/spec.md`, and the agreed plan in "
         "`changes/{cr}/plan.md`. Somebody has built the change in this repository, in the last commit.")
DRIFT = ("\n\nA script compared that commit with the plan and printed this:\n\n```\n{report}```\n\nGo through it line by line. "
         "If the code or the tests are wrong, fix them. If the plan is wrong, update plan.md and say why.")
RELOOK = ("\n\nLook at that commit again and compare it with the spec and the plan. If the code or the tests are wrong, "
          "fix them. If the plan is wrong, update plan.md and say why.")
FINISH = (IDS + " Run the test suite with `python -m pytest -q`. Nobody can answer questions, so finish the work.")


def rows(name="results.jsonl"):
    p = OUT / name
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def log(name, obj):
    with LOCK, open(OUT / name, "a") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def spec(cr, rep):
    return (L.SDLC / "s05/specs" / f"{cr}-r{rep}.md").read_text()


def plan_path(cr, rep):
    return OUT / "plans" / f"{cr}-r{rep}.md"


def git(wd, *a, **kw):
    return subprocess.run(["git", "-C", str(wd), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid", *a],
                          capture_output=True, text=True, **kw).stdout


def commit(wd, msg):
    git(wd, "add", "-A", "--", ".", ":!**/__pycache__/**")
    git(wd, "commit", "-qm", msg, "--allow-empty")


def check(wd, cr):
    """What plan_check.py prints for the committed work, against the first commit."""
    root = git(wd, "rev-list", "--max-parents=0", "HEAD").split()[0]
    p = subprocess.run([sys.executable, str(CHECK), f"changes/{cr}", root], cwd=wd, capture_output=True, text=True)
    return dict(code=p.returncode, out=p.stdout, err=p.stderr[-500:])


KEYS = ("part arm task rep model cc_version session_id is_error subtype timed_out num_turns wall_s run_cost_usd input_tokens "
        "output_tokens cache_read cache_write n_tool_calls permission_denials sandbox_enabled sandbox_warning").split()


def session(prompt, wd, arm, cr, rep):
    rec = cc_run.run(prompt, wd, part=PART, arm=arm, task=cr, rep=rep, model=MODEL, env_extra={"PYTHONPATH": "."},
                     timeout=1500)
    assert rec["sandbox_enabled"] is True or rec["is_error"], "sandbox off"
    return rec


def write_plan(cr, rep):
    if plan_path(cr, rep).exists():
        return
    wd = L.workdir(f"{PART}-planwrite-{cr}", {f"changes/{cr}/spec.md": spec(cr, rep)})
    try:
        rec = session(PLAN.format(ticket=L.ticket(cr).rstrip(), cr=cr, template=TEMPLATE), wd, "plan-write", cr, rep)
        p = wd / "changes" / cr / "plan.md"
        other = [x for x in git(wd, "status", "--porcelain", "-uall").split("\n")
                 if x and "plan.md" not in x and "__pycache__" not in x]
        log("plans.jsonl", {**{k: rec.get(k) for k in KEYS}, "ok": p.exists() and not rec["is_error"], "other_files": other,
                            "answer": rec["result_text"]})
        if rec["is_error"] or not p.exists():
            raise RuntimeError(f"no plan for {cr} r{rep}: {rec['subtype']}")
        plan_path(cr, rep).write_text(p.read_text())
        print("plan-write", cr, f"r{rep}", len(p.read_text().split()), "words", f"${rec['run_cost_usd']:.3f}", f"{rec['wall_s']:.0f}s",
              other or "", flush=True)
    finally:
        shutil.rmtree(wd)


def build(arm, cr, rep, start=None):
    """One coding session, then patch, plan check and grade. start: name of a saved patch to begin from."""
    if any((r["arm"], r["task"], r["rep"]) == (arm, cr, rep) and not r["is_error"] for r in rows()):
        return
    files = {f"changes/{cr}/spec.md": spec(cr, rep)}
    if arm != "noplan":
        files[f"changes/{cr}/plan.md"] = plan_path(cr, rep).read_text()
    wd = L.workdir(f"{PART}-{arm}-{cr}", files)
    try:
        before, t = None, L.ticket(cr).rstrip()
        if start:
            subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=wd, input=(OUT / "patches" / start).read_text(),
                           text=True, check=True)
            commit(wd, "build")
            before = check(wd, cr)
            if before["code"] == 0 and arm == "drift":
                print(arm, cr, f"r{rep}", "clean: no second session", flush=True)
                return
            prompt = (t + BUILT + (DRIFT.replace("{report}", before["out"]) if arm == "drift" else RELOOK)).replace("{cr}", cr) + FINISH
        else:
            prompt = t + (SPEC_ONLY if arm == "noplan" else WITH_PLAN).format(cr=cr) + IDS + L.ASK
        rec = session(prompt, wd, arm, cr, rep)
        commit(wd, "session")
        stem = f"{arm}-{cr}-haiku-r{rep}.diff"
        (OUT / "patches").mkdir(exist_ok=True)
        (OUT / "patches" / stem).write_text(L.patch(wd))
        if arm == "noplan":                                    # what it would have been told, had there been a plan
            (wd / f"changes/{cr}/plan.md").write_text(plan_path(cr, rep).read_text())
        after = check(wd, cr)
        g = L.grade(cr, wd)
        log("results.jsonl", {**{k: rec.get(k) for k in KEYS}, "patch": stem, "start": start, "grade": g, "before": before,
                              "check": after, "answer": rec["result_text"]})
        print(arm, cr, f"r{rep}", f"{g['passed']}/{g['total']}", g["kinds"], "old", g["old_ok"], f"{rec['wall_s']:.0f}s",
              f"${rec['run_cost_usd'] or 0:.3f} drift lines {len(after['out'].splitlines()) if after['code'] else 0}", after["err"],
              "ERROR " + str(rec["subtype"]) if rec["is_error"] else "", g["tail"][-200:], flush=True)
        if rec["is_error"]:
            raise RuntimeError("stopped: a run returned an error")
    finally:
        shutil.rmtree(wd)


def first(cr, rep):
    write_plan(cr, rep)
    for arm in (("noplan", "plan") if (int(cr[2:]) + rep) % 2 else ("plan", "noplan")):     # alternate the order
        build(arm, cr, rep)


def second(cr, rep):
    for arm in (("drift", "relook") if (int(cr[2:]) + rep) % 2 else ("relook", "drift")):
        build(arm, cr, rep, start=f"plan-{cr}-haiku-r{rep}.diff")


if __name__ == "__main__":
    job = {"build": first, "second": second}[sys.argv[1]]
    crs = sys.argv[3].split(",") if len(sys.argv) > 3 else L.DEV
    with ThreadPoolExecutor(2) as ex:
        fs = [ex.submit(job, cr, rep) for rep in map(int, sys.argv[2].split(",")) for cr in crs]
        for f in fs:
            try:
                f.result()
            except Exception as e:
                ex.shutdown(cancel_futures=True)
                sys.exit(f"stopped: {e}")
