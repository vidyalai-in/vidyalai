"""Part 1 lab: run Claude Code on the Agentic AI Part 8 tasks, grade with hidden tests, trace one run.

Usage (from any directory):
    python c01_trace.py pilot TASK [MODEL]        # one run, graded, printed
    python c01_trace.py baseline MODEL REPS ARM   # all 28 tasks x REPS, 2 runs at a time
    python c01_trace.py trace TRANSCRIPT.jsonl    # step table for one transcript

Every run goes through cc_run.run() (subscription login, isolated config, sandbox on, no network).
"""

import os
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_run  # noqa: E402

OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c01"))
RESULTS = OUT / "results.jsonl"
_lock = threading.Lock()

PROMPT = """A user has filed the issue below against this repository ({repo}). Find the cause in the \
library's source code and fix it there, with the smallest change that resolves the issue without breaking \
other behaviour. Hidden tests will check your fix, and any changes you make to existing test files are \
discarded before they run. Do not ask questions: nobody will answer. When you are done, reply with a two- \
or three-sentence summary of the cause and the fix.

The existing tests live under {tests}; pytest is installed.

<issue>
{issue}
</issue>"""


def prompt_for(task):
    return PROMPT.format(repo=task["repo"], tests=task["tests_prefix"], issue=task["issue"].strip())


VENV = cc_run.WORK_ROOT / "venv-c01"   # pytest, pytest-cov and the libraries' test deps (outside /home)


def dev_env(wd):
    """The work dir's Python set up as a developer's would be: test tools installed, package importable."""
    import os
    src = wd / "src"
    return {"PATH": f"{VENV}/bin:" + os.environ.get("PATH", "/usr/bin:/bin"), "VIRTUAL_ENV": str(VENV),
            "PYTHONPATH": str(src if src.is_dir() else wd)}


def run_task(task, model="claude-haiku-5-5", rep=0, arm="baseline", **kw):
    wd = cc_run.task_workdir(task["id"])
    kw.setdefault("env_extra", dev_env(wd))
    rec = cc_run.run(prompt_for(task), wd, part="c01", arm=arm, model=model, task=task["id"], rep=rep, **kw)
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning"):
        raise RuntimeError(f"sandbox not enabled for {task['id']}: {rec.get('sandbox_enabled')}")
    # the diff the agent made (source only, before the grader restores the hidden tests)
    import subprocess
    diff = subprocess.run(["git", "-C", str(wd), "diff", "--stat"], capture_output=True, text=True).stdout
    g = cc_run.grade_task(task["id"], wd)
    rec.update(grade=g, resolved=g["resolved"], workdir=str(wd), diffstat=diff[-2000:])
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps({k: v for k, v in rec.items() if k != "result_text"}) + "\n")
    return rec


def done_keys():
    if not RESULTS.exists():
        return set()
    return {(r["arm"], r["model"], r["task"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())}


def baseline(model, reps, arm):
    tasks = cc_run.load_tasks()
    done = done_keys()
    jobs = [(t, r) for r in range(reps) for t in tasks if (arm, model, t["id"], r) not in done]
    print(f"{len(jobs)} runs to do", flush=True)

    def one(job):
        t, r = job
        try:
            rec = run_task(t, model=model, rep=r, arm=arm)
            print(f"{t['id']:28s} r{r} resolved={rec['resolved']} turns={rec['num_turns']} "
                  f"${rec['total_cost_usd']:.4f} {rec['wall_s']}s {rec['subtype']}", flush=True)
        except Exception as e:  # cap reached, sandbox off, etc.
            print(f"{t['id']} r{r} ERROR {e}", flush=True)
            if "sandbox" in str(e) or "cap" in str(e):
                raise

    with ThreadPoolExecutor(max_workers=2) as ex:
        list(ex.map(one, jobs))


def steps(transcript):
    """One row per model request: tools called, usage (counted once per request)."""
    rows, seen = [], {}
    for line in Path(transcript).read_text().splitlines():
        e = json.loads(line)
        if e.get("type") != "assistant" or e.get("parent_tool_use_id"):
            continue
        m = e["message"]
        rid = e.get("request_id") or m["id"]
        if rid not in seen:
            seen[rid] = dict(step=len(rows) + 1, usage=m["usage"], tools=[], text="")
            rows.append(seen[rid])
        for b in m["content"]:
            if b.get("type") == "tool_use":
                inp = b["input"]
                desc = inp.get("command") or inp.get("file_path") or inp.get("pattern") or json.dumps(inp)[:80]
                seen[rid]["tools"].append((b["name"], str(desc)[:120]))
            elif b.get("type") == "text":
                seen[rid]["text"] += b["text"]
    return rows


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "pilot":
        t = next(t for t in cc_run.load_tasks() if t["id"] == sys.argv[2])
        model = next((a for a in sys.argv[3:] if not a.startswith("--")), "claude-haiku-5-5")
        extra = ["--include-partial-messages"] if "--trace" in sys.argv else []
        rec = run_task(t, model=model, arm="trace" if extra else "pilot", extra_args=extra)
        print(json.dumps({k: rec[k] for k in ("resolved", "grade", "num_turns", "total_cost_usd", "wall_s",
                                              "sandbox_enabled", "tool_calls", "transcript", "diffstat")}, indent=1))
        print(rec["result_text"])
    elif cmd == "baseline":
        baseline(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    elif cmd == "trace":
        for r in steps(sys.argv[2]):
            u = r["usage"]
            print(r["step"], u["input_tokens"], u["cache_read_input_tokens"], u["cache_creation_input_tokens"],
                  u["output_tokens"], r["tools"], r["text"][:100].replace("\n", " "))
