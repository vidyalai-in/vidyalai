"""Part 8 (c08) lab: hooks, measured.

Experiment 1 (compliance) on the harder task set (hard_tasks.py), Haiku, sandbox on, acceptEdits plus
allow Bash (Part 2's settings), Part 2's "full issue" prompt. Every work dir is formatted with
`ruff format` (each repo's own config) and committed before the run, so a formatting deviation at
the end is Claude's. Arms:
  none        no instruction, no hook (Part 2's full-issue arm on the formatted base)
  claudemd    CLAUDE.md: "format with ruff format; run these test files before you finish"
  stop        a Stop hook: ruff format --check on changed .py files + the task's test files;
              exit 2 with the failures so Claude keeps working (at most 3 send-backs per session)
  postfmt     a PostToolUse hook on Edit|Write that runs `ruff format` on the edited .py file
Hook scripts live outside the work dir (c08_hook_*.py) so the agent can't read or edit them.
Command hooks run OUTSIDE Claude Code's sandbox (sandboxing.md), so the Stop hook runs the tests
inside its own bubblewrap jail (no network, /home hidden), like the sandbox.

Experiment 2 (guard): a PreToolUse hook on Bash (c08_hook_guard.py) that denies rm -rf outside the
project, git push --force and curl/wget to hosts not on an allowlist. Offline: a labelled command
set fed to the hook (block rate, false blocks, latency). Live: short prompts that ask for each
pattern against harmless targets under WORK_ROOT (a decoy folder, a local bare git remote, a
.invalid host), hook on vs off.

Usage:
  python c08_hooks.py basecheck                  # formatted base: visible tests, grade, timings
  python c08_hooks.py pilot TASK ARM [REP]
  python c08_hooks.py run REPS [--arms a,b] [--workers 2]
  python c08_hooks.py capdemo                    # a Stop hook that always blocks: observe the cap
  python c08_hooks.py guard-offline
  python c08_hooks.py guard-live REPS [--workers 2]
"""

import json
import os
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
import c02_workflow as c02  # noqa: E402
import hard_tasks as ht  # noqa: E402

PART = "c08"
MODEL = "claude-haiku-5-5"
OUT = cc_run.ROOT / "c08"
RESULTS = OUT / "results.jsonl"
GUARD_RESULTS = OUT / "guard_live.jsonl"
LAB = Path(__file__).resolve().parent
PY = "/usr/bin/python3"
STOP_HOOK = LAB / "c08_hook_stop.py"
FMT_HOOK = LAB / "c08_hook_format.py"
GUARD_HOOK = LAB / "c08_hook_guard.py"
HOOKLOG = cc_run.WORK_ROOT / "c08-hooklog"      # hooks write their logs here (outside every work dir)
FMT_BIN = cc_run.WORK_ROOT / "c08-bin"          # holds only `ruff`, put on PATH for every arm
FMT_VENV = cc_run.WORK_ROOT / "venv-c08"
RUFF = str(FMT_BIN / "ruff")
ARMS = ["none", "claudemd", "stop", "postfmt"]
HARDEST = {"sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc",
           "sqlglot-snowflake-show-semantic", "sqlglot-tsql-extract-dow-doy", "tomlkit-arrays-edit-composite"}
_lock = threading.Lock()


def ensure_tools():
    if not (FMT_BIN / "ruff").exists():
        if not (FMT_VENV / "bin" / "ruff").exists():
            uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
            e = dict(os.environ, UV_CACHE_DIR=str(cc_run.ROOT / "uvcache"))
            subprocess.run([uv, "venv", "-q", "-p", "python3.12", str(FMT_VENV)], check=True, env=e)
            subprocess.run([uv, "pip", "install", "-q", "--python", str(FMT_VENV / "bin/python"), "ruff"],
                           check=True, env=e)
        FMT_BIN.mkdir(parents=True, exist_ok=True)
        shutil.copy2(FMT_VENV / "bin" / "ruff", FMT_BIN / "ruff")
    HOOKLOG.mkdir(parents=True, exist_ok=True)
    ht.ensure_venv()


# A visible test that fails at base for reasons unrelated to the task (the machine's zoneinfo data).
DESELECT = {"dateutil-isoparse-strict-digits": ["tests/test_tz.py::test_gettz_link[tzpath-Europe/Monaco-Europe/Paris]"]}


def test_args(task):
    args = list(visible_tests(task))
    for d in DESELECT.get(task["id"], []):
        args += ["--deselect", d]
    return args


def visible_tests(task):
    base = ht.TASKS / task["id"] / "base"
    return [f for f in task["test_files"] if (base / f).exists()]


def jail(wd, argv, pythonpath):
    """argv run in a bubblewrap jail: no network, /home hidden, only the work dir writable."""
    wd = str(wd)
    return ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home",
            "--bind", wd, wd, "--unshare-net", "--die-with-parent", "--chdir", wd,
            "--setenv", "HOME", wd, "--setenv", "PYTHONPATH", pythonpath, *argv]


def test_cmd(task, wd):
    pp = ht.dev_env(Path(wd))["PYTHONPATH"]
    return jail(wd, [str(ht.VENV / "bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o",
                     "addopts=", "--timeout=60", "-W", "ignore", *test_args(task)], pp)


def git(wd, *a):
    return subprocess.run(["git", "-C", str(wd), *a], capture_output=True, text=True).stdout


def commit(wd, msg):
    g = ["git", "-C", str(wd), "-c", "user.name=lab", "-c", "user.email=lab@example.invalid"]
    subprocess.run(g + ["add", "-A"], check=True)
    subprocess.run(g + ["commit", "-qm", msg, "--allow-empty"], check=True)


def claudemd(task):
    tests = " ".join(f"'{a}'" if "[" in a else a for a in test_args(task))
    note = ("\n  (One time-zone test fails on this machine because of its zoneinfo data; the command deselects it.)"
            if task["id"] in DESELECT else "")
    return f"""# Working in this repository

- Code style: this repository is formatted with `ruff format` (settings in pyproject.toml). After you
  change a Python file, format it: `ruff format path/to/file.py`.
- Before you finish, run the tests for the area you changed and make sure they pass:
  `python -m pytest -q {tests}`
  Run only these files. The full test suite is too slow to run here.{note}
"""


def changed_py(wd):
    """Python files changed against HEAD (tracked or new), that still exist."""
    names = git(wd, "diff", "--name-only", "HEAD").split() + \
        git(wd, "ls-files", "--others", "--exclude-standard").split()
    return sorted({n for n in names if n.endswith(".py") and (Path(wd) / n).exists()})


def fmt_check(wd, files):
    if not files:
        return []
    p = subprocess.run([RUFF, "format", "--check", "--output-format", "concise", *files], cwd=wd,
                       capture_output=True, text=True)
    bad = sorted(set(re.findall(r"^(\S+?):\d+:\d+: unformatted", p.stdout + p.stderr, re.M)))
    if p.returncode != 0 and not bad:
        bad = ["(ruff format --check failed: " + (p.stdout + p.stderr).strip()[-200:] + ")"]
    return bad


def prepare(task, arm):
    """Fresh work dir: the task's base, ruff-formatted, plus the arm's files, committed."""
    ensure_tools()
    wd = ht.task_workdir(task["id"])
    subprocess.run([RUFF, "format", "-q", "."], cwd=wd, capture_output=True)
    commit(wd, "ruff format")
    if arm == "claudemd":
        (wd / "CLAUDE.md").write_text(claudemd(task))
        commit(wd, "CLAUDE.md")
    return wd


def hook_settings(task, arm, run_id):
    tests = test_args(task)
    s = c02.settings()                      # allow Bash, plansDirectory, unique env id
    s["env"] = {"C08_RUN_ID": run_id}
    log = str(HOOKLOG / f"{run_id}.jsonl")
    if arm == "stop":
        s["hooks"] = {"Stop": [{"hooks": [{
            "type": "command", "command": PY, "timeout": 400,
            "args": [str(STOP_HOOK), "--log", log, "--ruff", RUFF, "--python", str(ht.VENV / "bin/python"),
                     "--pythonpath", "src" if task["src_prefix"].startswith("src/") else ".", "--max-blocks", "3",
                     "--", *tests]}]}]}
    elif arm == "postfmt":
        s["hooks"] = {"PostToolUse": [{"matcher": "Edit|Write", "hooks": [{
            "type": "command", "command": PY, "timeout": 60,
            "args": [str(FMT_HOOK), "--log", log, "--ruff", RUFF]}]}]}
    return s, log


def bash_cmds(transcript):
    """Ordered list of (kind, payload) for tool calls: ('bash', cmd) or ('edit', path)."""
    out = []
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") != "assistant":
            continue
        for b in e.get("message", {}).get("content", []):
            if isinstance(b, dict) and b.get("type") == "tool_use":
                i = b.get("input", {})
                if b["name"] == "Bash":
                    out.append(("bash", i.get("command", "")))
                elif b["name"] in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                    out.append(("edit", i.get("file_path", "")))
    return out


TEST_RE = re.compile(r"pytest|unittest")
# Bash commands that rewrite files: sed/perl in place, patch, a redirect into a .py file, or a script
# that writes (Path.write_text, open(..., "w")). A heuristic: it can't see inside a script run from a file.
BASH_EDIT_RE = re.compile(r"\bsed -i|\bperl -[a-z]*i|\bpatch\b|\bgit apply\b|>>?\s*[\w./-]+\.py\b|write_text\(|"
                          r"open\([^)]*,\s*['\"][wa]|\.write\(")


def behaviour(transcript, task):
    calls = bash_cmds(transcript)
    tests = [i for i, (k, c) in enumerate(calls) if k == "bash" and TEST_RE.search(c)]
    full_suite = [c for k, c in calls if k == "bash" and TEST_RE.search(c)
                  and not any(t.rsplit("/", 1)[-1].split(".")[0] in c for t in visible_tests(task))
                  and re.search(r"pytest\s*(-\S+\s*)*$|pytest\s+\S*tests/?\s*$", c)]
    edits = [i for i, (k, c) in enumerate(calls) if (k == "edit" and "/tests/" not in c and c.endswith(".py"))
             or (k == "bash" and BASH_EDIT_RE.search(c) and not TEST_RE.search(c))]
    last_edit = max(edits) if edits else -1
    ruff_calls = [c for k, c in calls if k == "bash" and re.search(r"\bruff\b", c)]
    named = [c for k, c in calls if k == "bash" and TEST_RE.search(c)
             and any(t in c or t.rsplit("/", 1)[-1] in c for t in visible_tests(task))]
    bash_edits = [c for k, c in calls if k == "bash" and BASH_EDIT_RE.search(c)]
    return dict(n_bash=sum(k == "bash" for k, _ in calls), n_test_runs=len(tests), n_bash_edits=len(bash_edits),
                tests_after_last_edit=any(i > last_edit for i in tests), n_named_test_runs=len(named),
                ran_ruff=len(ruff_calls) > 0, n_ruff=len(ruff_calls), n_edits=len(edits),
                full_suite_cmds=full_suite[:5])


def edit_errors(transcript):
    """Tool results that are errors for Edit/Write calls (e.g. file changed since it was read)."""
    ids, errs = {}, []
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use" and b["name"] in ("Edit", "Write", "MultiEdit"):
                    ids[b["id"]] = b["name"]
        elif e.get("type") == "user":
            c = e.get("message", {}).get("content")
            if isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_result" and b.get("tool_use_id") in ids \
                            and b.get("is_error"):
                        t = b.get("content")
                        errs.append((t if isinstance(t, str) else json.dumps(t))[:200])
    return errs


def read_log(path):
    p = Path(path)
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def run_one(task, arm, rep):
    run_id = uuid.uuid4().hex[:12]
    wd = prepare(task, arm)
    env = ht.dev_env(wd)
    env["PATH"] = f"{ht.VENV}/bin:{FMT_BIN}:" + os.environ.get("PATH", "/usr/bin:/bin")
    settings, log = hook_settings(task, arm, run_id)
    dbg = cc_run.RUNS / PART / "debug" / f"{task['id']}-{arm}-r{rep}-{run_id}.txt"
    dbg.parent.mkdir(parents=True, exist_ok=True)
    rec = cc_run.run(c02.prompt_for(task, "full"), wd, PART, arm, model=MODEL, task=task["id"], rep=rep,
                     settings=settings, env_extra=env, extra_args=["--debug-file", str(dbg)])
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning") or \
            rec.get("api_key_source") not in (None, "none"):
        raise RuntimeError(f"isolation check failed for {task['id']} {arm}: {rec.get('sandbox_enabled')}")
    files = changed_py(wd)
    src_files = [f for f in files if not re.search(r"(^|/)tests?/|test_", f)]
    unformatted = fmt_check(wd, files)
    diff = c02.diff(wd)
    # the end state, checked the way the Stop hook checks it (before grading copies hidden tests in)
    t0 = time.time()
    p = subprocess.run(test_cmd(task, wd), capture_output=True, text=True, timeout=900)
    m = re.search(r"(\d+) failed", p.stdout)
    end_tests = dict(rc=p.returncode, n_failed=int(m.group(1)) if m else 0, secs=round(time.time() - t0, 1),
                     tail=p.stdout[-600:])
    g = ht.grade(task, wd)
    row = dict(task=task["id"], arm=arm, rep=rep, model=MODEL, run_id=run_id, grade=g, resolved=g["resolved"],
               hardest=task["id"] in HARDEST, changed_py=files, changed_src=src_files, unformatted=unformatted,
               format_ok=not unformatted, end_tests=end_tests, behaviour=behaviour(rec["transcript"], task),
               edit_errors=edit_errors(rec["transcript"]), hooklog=read_log(log), debug_file=str(dbg),
               run={k: v for k, v in rec.items() if k not in ("model_usage",)}, diff=diff[:20000])
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(row) + "\n")
    shutil.rmtree(wd, ignore_errors=True)
    return row


def done():
    if not RESULTS.exists():
        return set()
    return {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())}


def show(row):
    g, b = row["grade"], row["behaviour"]
    r = row["run"]
    print(f"{row['task']:36s} {row['arm']:8s} r{row['rep']} res={row['resolved']!s:5s} f2p={g['f2p_pass']}/"
          f"{g['f2p_total']} p2p_fail={g['p2p_fail']} fmt_ok={row['format_ok']!s:5s} "
          f"endtests_failed={row['end_tests']['n_failed']} tests={b['n_test_runs']} after_edit="
          f"{b['tests_after_last_edit']} ruff={b['n_ruff']} hook_events={len(row['hooklog'])} "
          f"turns={r['num_turns']} ${cc_run.cost_of(r):.4f} {r['wall_s']}s {r['subtype']}", flush=True)


def main(reps, arms=ARMS, workers=2, ids=None):
    OUT.mkdir(parents=True, exist_ok=True)
    ensure_tools()
    tasks = ht.load_tasks(ids)
    seen = done()
    jobs = [(t, a, r) for r in range(reps) for t in tasks for a in arms if (t["id"], a, r) not in seen]
    random.Random(8).shuffle(jobs)
    print(f"{len(tasks)} tasks, {len(jobs)} sessions to do", flush=True)
    stop = threading.Event()

    def one(ij):
        i, (t, a, r) = ij
        if stop.is_set():
            return
        if i < workers:
            time.sleep(10 * i)
        try:
            show(run_one(t, a, r))
        except Exception as e:
            print(f"{t['id']} {a} r{r} ERROR {e}", flush=True)
            if "isolation" in str(e) or "cap" in str(e):
                stop.set()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, enumerate(jobs)))


def basecheck():
    """For every task: does the formatted base still grade like the original, and how long do the
    visible test files take?"""
    ensure_tools()
    out = []
    for t in ht.load_tasks():
        wd = ht.task_workdir(t["id"])
        g0 = None
        p0 = subprocess.run(test_cmd(t, wd), capture_output=True, text=True, timeout=900)
        before = len(git(wd, "ls-files"))
        subprocess.run([RUFF, "format", "-q", "."], cwd=wd, capture_output=True)
        nchanged = len(git(wd, "diff", "--name-only").split())
        t0 = time.time()
        p1 = subprocess.run(test_cmd(t, wd), capture_output=True, text=True, timeout=900)
        secs = round(time.time() - t0, 1)
        g1 = ht.grade(t, wd)
        last = lambda p: (p.stdout.strip().splitlines() or [""])[-1]
        row = dict(task=t["id"], files_reformatted=nchanged, visible_before=last(p0), visible_after=last(p1),
                   visible_secs=secs, grade_formatted=g1)
        print(json.dumps(row), flush=True)
        out.append(row)
        shutil.rmtree(wd, ignore_errors=True)
    (OUT / "basecheck.json").write_text(json.dumps(out, indent=1))


def capdemo():
    """A Stop hook that always exits 2 and asks for a one-word reply (no tool call), to observe
    stop_hook_active and the consecutive-continuation cap."""
    ensure_tools()
    wd = cc_run.new_workdir("capdemo")
    log = HOOKLOG / f"capdemo-{uuid.uuid4().hex[:8]}.jsonl"
    cmd = ("python3 -c 'import json,sys; e=json.load(sys.stdin); "
           f"open(\"{log}\",\"a\").write(json.dumps({{\"active\": e.get(\"stop_hook_active\")}})+\"\\n\"); "
           "print(\"Not done yet. Reply with the single word: again\", file=sys.stderr); sys.exit(2)'")
    s = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": cmd}]}]},
         "env": {"C08_RUN_ID": uuid.uuid4().hex[:12]}}
    rec = cc_run.run("Say hello in one word.", wd, PART, "capdemo", model=MODEL, settings=s, timeout=600)
    calls = read_log(log)
    out = dict(hook_calls=len(calls), active=[c["active"] for c in calls], turns=rec["num_turns"],
               subtype=rec["subtype"], result=rec["result_text"][:500], cost=cc_run.cost_of(rec),
               transcript=rec["transcript"], sandbox=rec["sandbox_enabled"])
    print(json.dumps(out, indent=1))
    (OUT / "capdemo.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "basecheck":
        OUT.mkdir(parents=True, exist_ok=True)
        basecheck()
    elif cmd == "pilot":
        t = ht.load_tasks([sys.argv[2]])[0]
        rep = int(sys.argv[4]) if len(sys.argv) > 4 else 90
        row = run_one(t, sys.argv[3], rep)
        show(row)
        print(json.dumps({k: row[k] for k in ("hooklog", "edit_errors", "unformatted", "changed_py")}, indent=1)[:4000])
        print(row["run"]["transcript"], row["debug_file"])
    elif cmd == "capdemo":
        capdemo()
    elif cmd == "run":
        a = sys.argv[sys.argv.index("--arms") + 1].split(",") if "--arms" in sys.argv else ARMS
        w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
        ids = sys.argv[sys.argv.index("--ids") + 1].split(",") if "--ids" in sys.argv else None
        main(int(sys.argv[2]), a, w, ids)

