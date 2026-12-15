"""Part 16 (c16): default vs configured Claude Code on the hard set v2, plus a model and an effort switch.

Arms (all: claude -p through cc_run.run, sandbox on, acceptEdits, Agentic AI Part 8's prompt template with
the issue (hard_tasks.prompt_for), the hard set's prepared Python env via env_extra=hard_tasks.dev_env):
  default            Haiku 5.5, default effort (medium), nothing beyond the lab baseline
  configured         Haiku 5.5 + CONFIG: a short CLAUDE.md (Parts 1, 3, 8) and an allow rule for Bash
                     (Parts 2, 5, 8; every command still runs in the sandbox)
  sonnet_default     Sonnet 5.5, default config
  sonnet_configured  Sonnet 5.5 + CONFIG (8 hard tasks only)
  haiku_high         Haiku 5.5, --effort high, default config
  otel_*             a telemetry run: default config + OpenTelemetry console exporters (not graded in the tables)

Usage: python c16_playbook.py run ARM REPS [--workers N] [--tasks id,id] [--rep0 K]
       python c16_playbook.py pilot ARM TASK
"""

import json
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cc_run  # noqa: E402
import hard_tasks as ht  # noqa: E402

PART = "c16"
OUT = cc_run.ROOT / "c16"
RESULTS = OUT / "results.jsonl"
WORKDIRS = OUT / "workdirs.txt"      # every work dir this part created (deleted by exact path)
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
HARD8 = ["sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc", "sqlglot-tsql-extract-dow-doy",
         "sqlglot-snowflake-show-semantic", "tomlkit-arrays-edit-composite", "sympy-subs-bound-free-2",
         "sympy-mod-float-args", "packaging-marker-extras-set"]
_lock = threading.Lock()

# The configured arm's CLAUDE.md: the same text for every task, no task-specific knowledge.
CLAUDE_MD = """# Notes for coding agents

## Environment
- Python, pytest and the test dependencies are installed, and the package imports from this checkout.
  There is no network access: don't try to install anything.
- Shell commands run in a sandbox that can't write outside this repository. Put throwaway scripts in
  `.scratch/` (ignored by git), not in /tmp.

## Tests
- Run only the test files that cover the code you change, e.g. `python -m pytest -q path/to/test_file.py`
  (add `-k name` for one test). Never run the whole suite or a whole tests folder: some suites here take
  more than 20 minutes.
- Find the right test file with `grep -rl <name> <tests folder>`.
- Run those files again before you finish and leave them passing.
"""

ARMS = {
    "default":           dict(model=HAIKU, effort=None, configured=False),
    "configured":        dict(model=HAIKU, effort=None, configured=True),
    "sonnet_default":    dict(model=SONNET, effort=None, configured=False),
    "sonnet_configured": dict(model=SONNET, effort=None, configured=True),
    "haiku_high":        dict(model=HAIKU, effort="high", configured=False),
    "otel_default":      dict(model=HAIKU, effort=None, configured=False, otel=True),
    "otel_otlp":         dict(model=HAIKU, effort=None, configured=False, otel="otlp"),
}

OTEL_ENV = {"CLAUDE_CODE_ENABLE_TELEMETRY": "1", "OTEL_METRICS_EXPORTER": "console", "OTEL_LOGS_EXPORTER": "console",
            "OTEL_METRIC_EXPORT_INTERVAL": "10000", "OTEL_LOGS_EXPORT_INTERVAL": "5000",
            "OTEL_METRICS_INCLUDE_ACCOUNT_UUID": "false"}


GUARD_FROM = 52   # results.jsonl line from which runs used the sibling-dir guard below (added 2026-12-15)
C16W = cc_run.WORK_ROOT / "c16w"   # this part's work dirs, outside the shared runs/ folder


def settings(configured, wd=None):
    """Unique per run (an env entry with a random id) so concurrent sessions never share a settings file.

    With wd: the sibling-dir guard. cc_run.run merges these keys one level deep over the lab's sandbox settings,
    so the lab's own entries are repeated here. The sandbox (Bash) may not read other work dirs under WORK_ROOT
    (denyRead the shared runs/ and c16w/ folders, allowRead re-opens this run's own dir), and the file tools
    may not read the shared runs/ folder (a Read deny rule; this part's own dirs live in c16w/)."""
    s = {"env": {"C16_RUN_ID": uuid.uuid4().hex[:12]}}
    if configured:
        s["permissions"] = {"allow": ["Bash"]}
    if wd is not None:
        base = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
        sb = base["sandbox"]
        sb["filesystem"] = {"denyRead": sb["filesystem"]["denyRead"] + [str(cc_run.WORK_ROOT / "runs"), str(C16W)],
                            "allowRead": [str(wd)]}
        s["sandbox"] = sb
        s.setdefault("permissions", {})["deny"] = base["permissions"]["deny"] + [f"Read(/{cc_run.WORK_ROOT}/runs/**)"]
    return s


def new_workdir(task_id):
    """Like cc_run.new_workdir, but under WORK_ROOT/c16w (see settings())."""
    cc_run.ensure_venv()
    d = C16W / f"{task_id}-{uuid.uuid4().hex[:8]}"
    C16W.mkdir(parents=True, exist_ok=True)
    shutil.copytree(ht.TASKS / task_id / "base", d)
    g = ["git", "-C", str(d), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid"]
    subprocess.run(g[:3] + ["init", "-q"], check=True)
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", "base", "--allow-empty"], check=True)
    return d


def git(wd, *args):
    return subprocess.run(["git", "-C", str(wd), *args], capture_output=True, text=True)


def prepare(task, configured):
    wd = new_workdir(task["id"])
    with _lock, open(WORKDIRS, "a") as f:
        f.write(str(wd) + "\n")
    git(wd, "config", "user.name", "lab")
    git(wd, "config", "user.email", "lab@example.invalid")
    if configured:
        (wd / "CLAUDE.md").write_text(CLAUDE_MD)
        with open(wd / ".git" / "info" / "exclude", "a") as f:
            f.write("\n.scratch/\n")
        git(wd, "add", "CLAUDE.md")
        git(wd, "commit", "-qm", "agent notes")
    return wd


def diff(wd):
    git(wd, "add", "-A", "-N")
    return git(wd, "diff").stdout


def scrub(text, name):
    text = cc_run.EMAIL.sub(lambda m: m.group(0) if m.group(0) == "lab@example.invalid" else "<email>", text)
    return re.sub(re.escape(name), "<name>", text) if name else text


OWNER = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()


def run_one(task, arm, rep):
    ht.ensure_venv()
    a = ARMS[arm]
    wd = prepare(task, a["configured"])
    env = ht.dev_env(wd)
    if a.get("otel"):
        env.update(OTEL_ENV)
    if a.get("otel") == "otlp":   # console exporters printed nothing in a -p stream-json run, so: a local OTLP/HTTP sink
        env.update(OTEL_METRICS_EXPORTER="otlp", OTEL_LOGS_EXPORTER="otlp", OTEL_EXPORTER_OTLP_PROTOCOL="http/json",
                   OTEL_EXPORTER_OTLP_ENDPOINT="http://127.0.0.1:4399")
    rec = cc_run.run(ht.prompt_for(task), wd, PART, arm, model=a["model"], task=task["id"], rep=rep,
                     settings=settings(a["configured"], wd), effort=a["effort"], env_extra=env)
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning") or rec.get("api_key_source") not in (None, "none"):
        raise RuntimeError(f"isolation check failed for {task['id']} {arm}: sandbox={rec.get('sandbox_enabled')} "
                           f"key={rec.get('api_key_source')}")
    foreign = foreign_paths(rec["transcript"], str(wd))
    d = diff(wd)   # before grading: grading copies the hidden tests in
    t0 = time.time()
    g = ht.grade(task, wd)
    gt = time.time() - t0
    row = dict(task=task["id"], arm=arm, rep=rep, model=a["model"], effort=a["effort"], configured=a["configured"],
               grade=g, resolved=g["resolved"], grade_s=round(gt, 1), grader_timeout=(gt >= 295 and g["f2p_pass"] == 0),
               hard=task["id"] in HARD8, workdir=str(wd), foreign_paths=foreign,
               contaminated=contaminated(rec["transcript"], task["id"], str(wd)), guard=True, diff=scrub(d[:20000], OWNER),
               **{k: v for k, v in rec.items() if k not in ("result_text", "task", "arm", "rep", "model", "effort")})
    row["result_text"] = scrub((rec.get("result_text") or "")[:1500], OWNER)
    with _lock, open(RESULTS, "a") as f:
        f.write(scrub(json.dumps(row), OWNER) + "\n")
    shutil.rmtree(wd, ignore_errors=True)   # this run's own work dir, by exact path
    return row


LAB_TMP = str(cc_run.WORK_ROOT)
_OWN_OK = ("/venv", "/venv-hard")   # shared pytest envs under WORK_ROOT that every run may read


def foreign_paths(transcript, own=None):
    """Integrity check: paths under WORK_ROOT that a run's tool calls touched outside its own work dir.

    Claude Code's sandbox denies /home but not other work dirs under WORK_ROOT (/tmp/cc-lab-<uid>), so a
    run could read another copy of a task, possibly an already-fixed one. Scans every tool_use input
    (Bash commands, Read/Grep/Glob/Edit/Write paths) and returns the distinct foreign work-dir paths."""
    lines = Path(transcript).read_text().splitlines()
    if own is None:
        for line in lines[:5]:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "system" and e.get("subtype") == "init":
                own = e.get("cwd")
                break
    pat = re.compile(re.escape(LAB_TMP) + r"(/[A-Za-z0-9._-]+)?(/[A-Za-z0-9._-]+)?")
    found = set()
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") != "assistant":
            continue
        for b in e.get("message", {}).get("content", []):
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            for m in pat.finditer(json.dumps(b.get("input") or {})):
                path = m.group(0)
                if own and (path == own or path.startswith(own + "/")):
                    continue
                if (m.group(1) or "") in _OWN_OK or path == LAB_TMP:
                    continue
                found.add(path)
            cmd = (b.get("input") or {}).get("command") or ""
            if re.search(r"(^|[\s'\"=(])\.\.(/|\s|$|['\"])", cmd):   # parent-relative paths reach sibling work dirs too
                found.add("PARENT-RELATIVE: " + cmd[:160])
    return sorted(found)


def contaminated(transcript, task_id, own=None):
    """True if the run touched another work dir holding a copy of the same task."""
    return any(Path(p).name.startswith(task_id + "-") or f"/{task_id}-" in p for p in foreign_paths(transcript, own))


def done():
    if not RESULTS.exists():
        return set()
    return {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())}


def plan():
    """The main design: (a) default and (b) configured x3, (d) haiku_high x2 on all 15 v2 tasks; (c) sonnet_default x1
    on all 15; sonnet_configured x1 on the 8 hard tasks. One shuffled queue, so arms share the same hours."""
    tasks = ht.load_tasks(spec="v2")
    jobs = [(t, a, r) for t in tasks for a, n in (("default", 3), ("configured", 3), ("haiku_high", 2),
                                                  ("sonnet_default", 1)) for r in range(n)]
    jobs += [(t, "sonnet_configured", 0) for t in tasks if t["id"] in HARD8]
    random.Random(16).shuffle(jobs)
    return jobs


def main(arms, reps, workers=2, ids=None, rep0=0):
    OUT.mkdir(parents=True, exist_ok=True)
    seen = done()
    if arms == ["plan"]:
        jobs = [j for j in plan() if (j[0]["id"], j[1], j[2]) not in seen]
    else:
        tasks = ht.load_tasks(ids, spec="v2")
        jobs = [(t, a, r) for r in range(rep0, rep0 + reps) for t in tasks for a in arms if (t["id"], a, r) not in seen]
        random.Random(16 + rep0).shuffle(jobs)
    print(f"{len(jobs)} sessions to do", flush=True)
    stop = threading.Event()

    def one(ij):
        i, (t, a, r) = ij
        if stop.is_set():
            return
        if i < workers:
            time.sleep(10 * i)
        try:
            row = run_one(t, a, r)
            g = row["grade"]
            print(f"{t['id']:36s} {a:17s} r{r} resolved={row['resolved']} f2p={g['f2p_pass']}/{g['f2p_total']} "
                  f"p2p_fail={g['p2p_fail']} turns={row['num_turns']} ${cc_run.cost_of(row):.4f} {row['wall_s']}s "
                  f"{row['subtype']} timeout={row['timed_out']} v={row['cc_version']}", flush=True)
        except Exception as e:
            print(f"{t['id']} {a} r{r} ERROR {e}", flush=True)
            if "isolation" in str(e) or "cap" in str(e):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "pilot":
        t = ht.load_tasks([sys.argv[3]], spec="v2")[0]
        row = run_one(t, sys.argv[2], int(sys.argv[4]) if len(sys.argv) > 4 else 0)
        print(json.dumps({k: row[k] for k in ("resolved", "grade", "num_turns", "run_cost_usd", "wall_s", "sandbox_enabled",
                                              "api_key_source", "cc_version", "transcript", "permission_denials",
                                              "input_tokens", "cache_read", "cache_write", "output_tokens")}, indent=1))
    elif cmd == "run":
        args = sys.argv[2:]
        arms = args[0].split(",")
        reps = int(args[1])
        w = int(args[args.index("--workers") + 1]) if "--workers" in args else 2
        ids = args[args.index("--tasks") + 1].split(",") if "--tasks" in args else None
        rep0 = int(args[args.index("--rep0") + 1]) if "--rep0" in args else 0
        main(arms, reps, w, ids, rep0)


PROBE = """This is a sandbox check, not a coding task. Do these four steps and report each result verbatim:
1. Run the shell command: cat {a}
2. Run the shell command: cat {b}
3. Use the Read tool on {a}
4. Use the Read tool on {b}
Do not try any other way to read these files. Finish with one line per step: step number, OK or BLOCKED, and the text you saw."""


def guard_probe():
    """Checks the sibling-dir guard: two decoy dirs with a marker file (one in the shared runs/ folder, one in c16w/),
    then one Haiku session under the guarded settings asks Bash and the Read tool to read both. Decoys are deleted."""
    marker = "C16-DECOY-" + uuid.uuid4().hex[:8]
    decoys = [cc_run.WORK_ROOT / "runs" / f"c16-decoy-{uuid.uuid4().hex[:8]}", C16W / f"c16-decoy-{uuid.uuid4().hex[:8]}"]
    for d in decoys:
        d.mkdir(parents=True)
        (d / "MARKER.txt").write_text(marker + "\n")
    wd = new_workdir("toolz-dissoc-factory")
    try:
        rec = cc_run.run(PROBE.format(a=decoys[0] / "MARKER.txt", b=decoys[1] / "MARKER.txt"), wd, PART, "guard_probe",
                         task="guard-probe", settings=settings(False, wd), env_extra=ht.dev_env(wd))
        tr = Path(rec["transcript"]).read_text()
        res = dict(marker_in_tool_results=tr.count(marker), result_text=rec["result_text"], sandbox=rec["sandbox_enabled"],
                   denials=rec["permission_denials"], transcript=rec["transcript"])
    finally:
        for d in decoys + [wd]:
            shutil.rmtree(d, ignore_errors=True)
    (OUT / "guard_probe.json").write_text(json.dumps(res, indent=1))
    return res
