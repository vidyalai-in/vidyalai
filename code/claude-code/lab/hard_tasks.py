"""Harder task set for the Claude Code series: load tasks, build the prompt, prepared env, run, grade.

Same setup as Part 1's baseline (c01_trace.py): Agentic AI Part 8's prompt template with the issue,
acceptEdits, sandbox on, a prepared Python env (pytest, pytest-cov and the libraries' test deps) and
PYTHONPATH set through env_extra. Tasks live in ~/.cache/vidyalai-scratch/hard/tasks/<id>/ (base,
hidden, task.json); the hidden tests are copied in only at grading time.

Usage:
    python hard_tasks.py pilot TASK [MODEL]           # one run, graded, printed
    python hard_tasks.py calib MODEL REPS [ID ...]    # every task (or the IDs) x REPS, 3 at a time
    python hard_tasks.py trace TRANSCRIPT.jsonl       # tool calls and text of one transcript

Task set: load_tasks(spec="v2") or env HARD_SPEC=v2 loads hard/tasks_spec_v2.json (the 12 originals plus
the cal2 extension); the default (neither given) is the original 12-task set in hard/tasks_spec.json.

Every run goes through cc_run.run() (subscription login, isolated config, sandbox on, no network).
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402

HARD = Path(os.path.expanduser("~/.cache/vidyalai-scratch/hard"))
TASKS = HARD / "tasks"
RESULTS = HARD / "calibration.jsonl"   # one line per graded run (raw); calibration.json is built from it
PART = "cal"
VENV = cc_run.WORK_ROOT / "venv-hard"  # pytest, pytest-cov and the libraries' test deps (outside /home)
PKGS = ["pytest", "pytest-timeout", "pytest-cov", "simplejson", "freezegun", "pyyaml", "python-dateutil",
        "typing_extensions", "packaging", "tzdata", "pygments"]
_lock = threading.Lock()

# Agentic AI Part 8's prompt template, as used by Part 1 (c01_trace.PROMPT).
PROMPT = """A user has filed the issue below against this repository ({repo}). Find the cause in the \
library's source code and fix it there, with the smallest change that resolves the issue without breaking \
other behaviour. Hidden tests will check your fix, and any changes you make to existing test files are \
discarded before they run. Do not ask questions: nobody will answer. When you are done, reply with a two- \
or three-sentence summary of the cause and the fix.

The existing tests live under {tests}; pytest is installed.

<issue>
{issue}
</issue>"""


SPECS = {"v1": "tasks_spec.json", "v2": "tasks_spec_v2.json"}   # v2 = the 12 originals + the cal2 extension


def load_tasks(ids=None, spec=None):
    """Tasks of the set named by `spec` ("v1", "v2" or a file name under hard/), else env HARD_SPEC, else v1.
    The default (no argument, HARD_SPEC unset) is the original 12-task set."""
    ts = [json.loads((d / "task.json").read_text()) for d in sorted(TASKS.iterdir())
          if (d / "task.json").exists()]
    name = spec or os.environ.get("HARD_SPEC") or "v1"
    spec = HARD / SPECS.get(name, name)
    spec = spec if spec.exists() else HARD / "spec_all.json"   # the final set, else every candidate with an issue
    keep = {s["id"] for s in json.loads(spec.read_text())}
    ts = [t for t in ts if t.get("valid") and t["id"] in keep]
    return [t for t in ts if not ids or t["id"] in ids]


def prompt_for(task):
    return PROMPT.format(repo=task["repo"], tests=task["tests_prefix"], issue=task["issue"].strip())


def ensure_venv():
    if (VENV / "bin" / "pytest").exists():
        return
    uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
    e = dict(os.environ, UV_CACHE_DIR=str(cc_run.ROOT / "uvcache"))
    subprocess.run([uv, "venv", "-q", "-p", "python3.12", str(VENV)], check=True, env=e)
    subprocess.run([uv, "pip", "install", "-q", "--python", str(VENV / "bin/python"), *PKGS], check=True, env=e)


def dev_env(wd):
    """The work dir's Python set up as a developer's would be: test tools installed, package importable."""
    src = wd / "src"
    return {"PATH": f"{VENV}/bin:" + os.environ.get("PATH", "/usr/bin:/bin"), "VIRTUAL_ENV": str(VENV),
            "PYTHONPATH": str(src if src.is_dir() else wd)}


def task_workdir(task_id):
    return cc_run.new_workdir(task_id, TASKS / task_id / "base")


def grade(task, wd):
    sys.path.insert(0, str(HARD / "scripts"))
    from tasklib import grade as _grade  # noqa: E402
    return _grade(task, wd)


def run_task(task, model="claude-haiku-5-5", rep=0, arm="baseline", **kw):
    ensure_venv()
    wd = task_workdir(task["id"])
    kw.setdefault("env_extra", dev_env(wd))
    rec = cc_run.run(prompt_for(task), wd, part=PART, arm=arm, model=model, task=task["id"], rep=rep, **kw)
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning"):
        raise RuntimeError(f"sandbox not enabled for {task['id']}: {rec.get('sandbox_enabled')}")
    subprocess.run(["git", "-C", str(wd), "add", "-A", "-N"], capture_output=True)  # include new files in the diff
    diff = subprocess.run(["git", "-C", str(wd), "diff"], capture_output=True, text=True).stdout
    stat = subprocess.run(["git", "-C", str(wd), "diff", "--stat"], capture_output=True, text=True).stdout
    g = grade(task, wd)
    import hashlib
    rec.update(grade=g, resolved=g["resolved"], workdir=str(wd), diffstat=stat[-2000:], agent_diff=diff[:20000],
               issue_sha=hashlib.sha1(task["issue"].encode()).hexdigest()[:10])
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps({k: v for k, v in rec.items() if k != "result_text"} | {"result_text": rec["result_text"][:1500]}) + "\n")
    shutil.rmtree(wd, ignore_errors=True)
    return rec


def done_keys():
    if not RESULTS.exists():
        return set()
    return {(r["arm"], r["model"], r["task"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())}


def calib(model, reps, ids=None, arm="baseline", workers=3):
    tasks = load_tasks(ids)
    done = done_keys()
    jobs = [(t, r) for r in range(reps) for t in tasks if (arm, model, t["id"], r) not in done]
    print(f"{len(jobs)} runs to do", flush=True)
    stop = threading.Event()

    def one(i_job):
        i, (t, r) = i_job
        if stop.is_set():
            return
        if i < workers:
            time.sleep(8 * i)  # stagger sandbox start-up
        try:
            rec = run_task(t, model=model, rep=r, arm=arm)
            print(f"{t['id']:34s} r{r} resolved={rec['resolved']} f2p={rec['grade']['f2p_pass']}/"
                  f"{rec['grade']['f2p_total']} p2p_fail={rec['grade']['p2p_fail']} turns={rec['num_turns']} "
                  f"${rec['run_cost_usd'] or 0:.4f} {rec['wall_s']}s {rec['subtype']}", flush=True)
        except Exception as e:  # cap reached, sandbox off, etc.
            print(f"{t['id']} r{r} ERROR {e}", flush=True)
            if "sandbox" in str(e) or "cap" in str(e):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


def trace(transcript):
    for line in Path(transcript).read_text().splitlines():
        e = json.loads(line)
        if e.get("type") == "assistant":
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    print(">>", b["name"], json.dumps(b["input"])[:400])
                elif b.get("type") == "text":
                    print("TXT", b["text"][:800])
        elif e.get("type") == "user":
            c = e.get("message", {}).get("content")
            if isinstance(c, list):
                for b in c:
                    if b.get("type") == "tool_result":
                        out = b.get("content")
                        out = out if isinstance(out, str) else json.dumps(out)
                        print("   <<", out[:300].replace("\n", " | "))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "pilot":
        t = load_tasks([sys.argv[2]])[0]
        model = sys.argv[3] if len(sys.argv) > 3 else "claude-haiku-5-5"
        rec = run_task(t, model=model, arm="baseline", rep=0)
        print(json.dumps({k: rec[k] for k in ("resolved", "grade", "num_turns", "run_cost_usd", "wall_s",
                                              "sandbox_enabled", "api_key_source", "transcript", "diffstat")}, indent=1))
        print(rec["result_text"])
    elif cmd == "calib":
        args = sys.argv[4:]
        arm, workers = "baseline", 3
        while args[:1] and args[0].startswith("--"):
            if args[0] == "--arm":
                arm = args[1]
            elif args[0] == "--workers":
                workers = int(args[1])
            args = args[2:]
        calib(sys.argv[2], int(sys.argv[3]), args or None, arm=arm, workers=workers)
    elif cmd == "trace":
        trace(sys.argv[2])
