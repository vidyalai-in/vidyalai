"""Part 2 (c02) lab: prompt specificity x verification x plan mode on the Agentic AI Part 8 tasks.

Arms (Haiku, sandbox on, acceptEdits unless noted):
  vague          the issue's title only
  vague_verify   title + "reproduce with a failing test first, run the tests before finishing"
  full           the full issue text
  full_verify    full issue + the same verification instruction
  vague_plan     title; run 1 in --permission-mode plan, run 2 executes the plan (resume or fresh)

Every run goes through cc_run.run(); grading uses the hidden tests via cc_run.grade_task().
"""

import os
import json
import random
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_run  # noqa: E402

PART = "c02"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c02"))
RESULTS = OUT / "results.jsonl"

BASE = "Fix this issue in the repository.\n\n{issue}"
VERIFY = ("\n\nBefore you change the code, reproduce the bug with a failing test. "
          "After the fix, run the test suite and make sure it passes before you finish.")
EXECUTE = "Your plan is approved. Implement it now."
EXECUTE_FRESH = ("Fix this issue in the repository.\n\n{issue}\n\n"
                 "An earlier planning session wrote this plan. Implement it.\n\n{plan}")


def settings():
    """Per-run settings, merged by cc_run.run() with the lab's sandbox settings.

    * allow every Bash command: with sandbox auto-allow alone, commands such as `PYTHONPATH=src pytest`
      still need approval and are denied in -p; all Bash still runs inside the sandbox
      (allowUnsandboxedCommands is false), so this changes approvals, not isolation.
    * plansDirectory inside the work dir, so plan mode can save its plan file (the default lives under
      the config dir, which the sandbox settings deny).
    * a unique env entry, so each run's --settings JSON differs (pilot runs saw a bwrap error about a
      missing shared claude-settings temp file while other writers ran the same settings).
    """
    return {"permissions": {"allow": ["Bash"]}, "plansDirectory": "./.plans",
            "env": {"C02_RUN_ID": uuid.uuid4().hex[:12]}}


def title(task):
    return task["issue"].strip().splitlines()[0].strip()


def prompt_for(task, arm):
    issue = title(task) if arm.startswith("vague") else task["issue"].strip()
    p = BASE.format(issue=issue)
    if arm.endswith("_verify"):
        p += VERIFY
    return p


def split_tasks(seed=2, n_dev=5):
    """Hold out n_dev tasks for piloting the harness; the rest are the main set."""
    ids = sorted(t["id"] for t in cc_run.load_tasks())
    dev = sorted(random.Random(seed).sample(ids, n_dev))
    return dev, [i for i in ids if i not in dev]


def diff(wd):
    g = ["git", "-C", str(wd)]
    return subprocess.run(g + ["status", "--porcelain"], capture_output=True, text=True).stdout + \
        subprocess.run(g + ["diff", "HEAD", "--stat"], capture_output=True, text=True).stdout + subprocess.run(
        ["git", "-C", str(wd), "diff", "HEAD"], capture_output=True, text=True).stdout[:20000]


def plan_text(transcript, wd=None):
    """The plan: a plan file in wd/.plans, else the last ExitPlanMode input; plus the final result text."""
    plan, result = None, None
    files = sorted((Path(wd) / ".plans").glob("*.md")) if wd else []
    if files:
        plan = files[-1].read_text()
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "ExitPlanMode":
                    plan = plan or b.get("input", {}).get("plan")
        if e.get("type") == "result":
            result = e.get("result")
    return plan, result


def record(task, arm, rep, recs, wd, extra=None):
    g = cc_run.grade_task(task["id"], wd) if wd else {}
    row = dict(task=task["id"], arm=arm, rep=rep, grade=g, diff=diff(wd) if wd else "",
               runs=[{k: v for k, v in r.items() if k != "model_usage"} for r in recs], **(extra or {}))
    with open(RESULTS, "a") as f:
        f.write(json.dumps(row) + "\n")
    return row


def run_simple(task, arm, rep=0, model="claude-haiku-5-5"):
    wd = cc_run.task_workdir(task["id"])
    # diff is taken before grading (grading restores hidden tests into the work dir)
    rec = cc_run.run(prompt_for(task, arm), wd, PART, arm, model=model, task=task["id"], rep=rep,
                     settings=settings())
    d = diff(wd)
    row_extra = {"diff_pre": d}
    return record(task, arm, rep, [rec], wd, row_extra)


def run_plan(task, rep=0, model="claude-haiku-5-5", mode="resume"):
    """Run 1 in plan mode; run 2 resumes that session in acceptEdits (mode='resume') or
    gets the plan text in a fresh session (mode='fresh')."""
    arm = "vague_plan"
    wd = cc_run.task_workdir(task["id"])
    p1 = prompt_for(task, "vague")
    extra1 = ["--continue"] if mode == "resume" else []   # keeps the session on disk so it can be resumed
    r1 = cc_run.run(p1, wd, PART, arm + "_1plan", model=model, task=task["id"], rep=rep,
                    permission_mode="plan", extra_args=extra1, settings=settings())
    plan, result = plan_text(r1["transcript"], wd)
    plan_diff = diff(wd)  # plan mode should leave the tree untouched
    if mode == "resume" and r1.get("session_id"):
        r2 = cc_run.run(EXECUTE, wd, PART, arm + "_2exec", model=model, task=task["id"], rep=rep,
                        extra_args=["--resume", r1["session_id"]], settings=settings())
    else:
        r2 = cc_run.run(EXECUTE_FRESH.format(issue=title(task), plan=plan or result or ""), wd, PART,
                        arm + "_2exec", model=model, task=task["id"], rep=rep, settings=settings())
    d = diff(wd)
    return record(task, arm, rep, [r1, r2], wd, {"plan": plan, "plan_result": result,
                                                "plan_diff": plan_diff, "diff_pre": d, "mode": mode})


if __name__ == "__main__":
    dev, main = split_tasks()
    print("dev:", dev)
    print("main:", len(main), main)
