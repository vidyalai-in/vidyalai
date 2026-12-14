"""Part 12 (c12) lab: four independent tasks in one repository, worked sequentially or in parallel.

Task sets (built and verified by ../../c12/build_sets.py; each is one library with 4 real fixes undone):
  long   4 sqlglot tasks from the hard set (short, user-style issues; Haiku takes minutes per task)
  short  4 sqlparse tasks from Agentic AI Part 8 (detailed issues; Haiku takes seconds per task)

Arms (Haiku unless --model, sandbox on, acceptEdits, Bash allowed inside the sandbox):
  seq    one session per task, one after another, in one checkout; each session commits its fix
  par    four sessions at once, each started with `claude -p --worktree <name>` (Claude Code makes the
         worktree and its branch); then this script merges the four branches into the main branch and
         hands any conflicted merge to a follow-up Claude session in the main checkout
  one    one session given all four issues, committing each fix
  sub    one session given all four issues and told to fan them out to four subagents with worktree
         isolation, then merge their branches itself
  goal   like `one`, but the issues are in ISSUES.md and the prompt is a /goal condition

Every Claude Code run goes through cc_run.run() (subscription login, isolated config, sandbox on, no
network). Grading uses each set's own grader (hidden tests copied in only at grading time, on a copy).
Written for this article by the AI writing agent.

Usage:
  python c12_parallel.py run SET ARM REP [--model M]
  python c12_parallel.py show TRANSCRIPT
"""

import importlib.util
import json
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

PART = "c12"
OUT = cc_run.ROOT / "c12"
RESULTS = OUT / "results.jsonl"
WORKDIRS = OUT / "workdirs.txt"         # every dir this module created, for exact-path cleanup
_lock = threading.Lock()
OWNER = subprocess.run(["git", "config", "--global", "user.name"], capture_output=True, text=True).stdout.strip()

GRADERS = {"long": cc_run.ROOT / "hard/scripts/tasklib.py", "short": cc_run.ROOT / "a08/scripts/tasklib.py"}

COMMIT = ("When the fix is done, commit it with git on the current branch. Use the repository's configured "
          "author: do not pass -c user.name or -c user.email and do not change git config.")

# Agentic AI Part 8's prompt template (hard_tasks.PROMPT), plus the commit instruction.
ONE_TASK = ht.PROMPT + "\n\n" + COMMIT

MULTI = """A user has filed the {n} issues below against this repository ({repo}). Fix each one in the \
library's source code, with the smallest change that resolves it without breaking other behaviour. Hidden \
tests will check every fix, and any changes you make to existing test files are discarded before they run. \
Do not ask questions: nobody will answer. Commit each fix separately with git as soon as it is done. Use \
the repository's configured author: do not pass -c user.name or -c user.email and do not change git \
config. When all are done, reply with a two- or three-sentence summary per issue.

The existing tests live under {tests}; pytest is installed.

{issues}"""

SUB = """

Work on the issues in parallel. In a single message, start one subagent per issue with worktree isolation \
(isolation: "worktree"). Give each subagent its full issue text and tell it to fix the issue in its \
worktree, run the relevant tests, and commit the fix on its worktree branch. When all subagents have \
finished, merge their branches into the current branch, resolve any conflicts so that every fix is kept, \
and run these test files on the merged result: {test_files}."""

GOAL = ("/goal Every issue in ISSUES.md is fixed in the library source code (not by editing tests) and each fix "
        "is committed with git as its own commit using the repository's configured author; Claude has shown "
        "in the conversation a pytest run of {test_files} with no failures after the last fix; or stop after "
        "80 turns.")

RESOLVE = """A `git merge {branch}` in this repository ({repo}) stopped with conflicts in: {files}. \
The branch fixes a separate issue from the work already on the current branch. Resolve every conflict so that \
the changes from both sides are kept and the code works, run these test files: {test_files}, and then finish \
the merge with `git commit --no-edit`. Use the repository's configured author: do not pass -c user.name or \
-c user.email and do not change git config. Do not ask questions: nobody will answer."""


# ---------------------------------------------------------------- helpers

def load_set(name):
    d = OUT / "sets" / name
    return d / "base", json.loads((d / "tasks.json").read_text())


def _grader(name):
    spec = importlib.util.spec_from_file_location(f"tasklib_{name}", GRADERS[name])
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def remember(path):
    with _lock, open(WORKDIRS, "a") as f:
        f.write(str(path) + "\n")


def mkdir_work(name, src=None, git_commit=True):
    d = cc_run.new_workdir(f"c12-{name}", src, git_commit=git_commit)
    remember(d)
    return d


def remove(path):
    """Delete one dir this module created, by its exact path."""
    p = Path(path)
    assert str(p).startswith(str(cc_run.WORK_ROOT / "runs") + "/c12-"), p
    shutil.rmtree(p, ignore_errors=True)


def git(d, *a, check=False):
    return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, check=check)


def prepare_repo(d):
    git(d, "config", "user.name", "lab", check=True)
    git(d, "config", "user.email", "lab@example.invalid", check=True)
    with open(Path(d) / ".git/info/exclude", "a") as f:
        f.write("\n__pycache__/\n.pytest_cache/\n.ruff_cache/\n.claude/worktrees/\n.plans/\n")


def dev_env():
    # PYTHONPATH "." : every session imports the checkout it runs in (an absolute path to the main checkout
    # would make worktree sessions import the main checkout's code).
    import os
    return {"PATH": f"{ht.VENV}/bin:" + os.environ.get("PATH", "/usr/bin:/bin"), "VIRTUAL_ENV": str(ht.VENV),
            "PYTHONPATH": "."}


def settings():
    # Cross-session messaging is on by default and -p sessions bind an inbox: deny its two tools so a lab
    # session can neither list nor message any other session on this machine (parallel sessions in this
    # demo do not coordinate; they only share the repository).
    # cc_run merges "permissions" one level deep, so the lab's own deny list must be repeated here.
    lab = json.loads(cc_run.SANDBOX_SETTINGS.read_text().replace("{HOME}", str(Path.home())))
    deny = lab["permissions"]["deny"] + ["SendMessage", "ListAgents"]
    return {"permissions": {"allow": ["Bash"], "deny": deny},
            "plansDirectory": "./.plans", "env": {"C12_RUN_ID": uuid.uuid4().hex[:12]}}


def issue_block(tasks):
    return "\n\n".join(f'<issue id="{i + 1}">\n{t["issue"].strip()}\n</issue>' for i, t in enumerate(tasks))


def all_test_files(tasks):
    return sorted({f for t in tasks for f in t["test_files"]})


def sanitize(o):
    if isinstance(o, str):
        o = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
                   lambda m: m.group(0) if m.group(0) == "lab@example.invalid" else "<email>", o)
        return o.replace(OWNER, "<name>") if OWNER else o
    if isinstance(o, list):
        return [sanitize(x) for x in o]
    if isinstance(o, dict):
        return {k: sanitize(v) for k, v in o.items()}
    return o


def last_result(transcript):
    """The transcript's last result event (sessions with background subagents can emit two)."""
    res, n = {}, 0
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "result":
            res, n = e, n + 1
    return res, n


def usage_of(rec):
    """Tokens and list-price estimate for one run, from the last result event's modelUsage (all models,
    subagents included)."""
    res, n_results = last_result(rec["transcript"]) if rec.get("transcript") else ({}, 0)
    mu = res.get("modelUsage") or rec.get("model_usage") or {}
    tok = dict(input=0, output=0, cache_read=0, cache_write=0)
    for v in mu.values():
        tok["input"] += v.get("inputTokens") or 0
        tok["output"] += v.get("outputTokens") or 0
        tok["cache_read"] += v.get("cacheReadInputTokens") or 0
        tok["cache_write"] += v.get("cacheCreationInputTokens") or 0
    cost = res.get("total_cost_usd") if res else None
    if cost is None:
        cost = cc_run.cost_of(rec)
    return dict(tokens=tok, cost=cost or 0, n_result_events=n_results, models=sorted(mu))


def tool_stats(transcript):
    """Tool calls, test runs (from Bash commands), bwrap failures, Agent calls with isolation."""
    st = dict(bash=0, tests=0, bwrap_fail=0, agent_calls=0, agent_isolated=0, edits=0)
    pending = {}
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if not isinstance(b, dict) or b.get("type") != "tool_use":
                    continue
                nm, inp = b.get("name"), b.get("input") or {}
                if nm == "Bash":
                    st["bash"] += 1
                    if re.search(r"pytest|unittest", inp.get("command", "")):
                        st["tests"] += 1
                elif nm in ("Agent", "Task"):
                    st["agent_calls"] += 1
                    st["agent_isolated"] += inp.get("isolation") == "worktree"
                elif nm in ("Edit", "Write", "MultiEdit"):
                    st["edits"] += 1
                pending[b.get("id")] = nm
        elif e.get("type") == "user":
            c = e.get("message", {}).get("content")
            if isinstance(c, list):
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        out = b.get("content")
                        out = out if isinstance(out, str) else json.dumps(out)
                        if "bwrap" in out and ("Can't find" in out or "get type of source" in out):
                            st["bwrap_fail"] += 1
    return st


def slim(rec):
    keep = ("arm", "task", "rep", "model", "cc_version", "api_key_source", "sandbox_enabled", "permission_mode",
            "session_id", "is_error", "subtype", "timed_out", "num_turns", "duration_ms", "wall_s",
            "total_cost_usd", "run_cost_usd", "input_tokens", "output_tokens", "cache_read", "cache_write",
            "n_tool_calls", "permission_denials", "subagents", "transcript", "sandbox_warning")
    r = {k: rec.get(k) for k in keep}
    r.update(usage_of(rec))
    if rec.get("transcript"):
        r["tools"] = tool_stats(rec["transcript"])
    r["result_text"] = (rec.get("result_text") or "")[:1500]
    return r


def check(rec):
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning") or \
            rec.get("api_key_source") not in (None, "none"):
        raise RuntimeError(f"isolation check failed: sandbox={rec.get('sandbox_enabled')} "
                           f"warn={rec.get('sandbox_warning')} key={rec.get('api_key_source')}")


def run(prompt, wd, arm, rep, task=None, model="claude-haiku-5-5", **kw):
    kw.setdefault("env_extra", dev_env())
    kw.setdefault("settings", settings())
    rec = cc_run.run(prompt, wd, PART, arm, model=model, task=task, rep=rep, **kw)
    check(rec)
    if rec.get("is_error") and re.search(r"rate limit|usage limit|session limit|hit your", rec.get("result_text") or "", re.I):
        raise RuntimeError(f"usage limit hit: {rec.get('result_text', '')[:200]}")
    return rec


def commit_leftovers(d, msg):
    """If a session left uncommitted changes, commit them (recorded as a harness commit)."""
    st = git(d, "status", "--porcelain").stdout.strip()
    if not st:
        return False
    git(d, "add", "-A")
    git(d, "commit", "-qm", msg)
    return True


def grade_commit(setname, repo, ref, tasks):
    """Export `ref` to a fresh dir (no .git, no hidden tests), grade each task there, delete the dir."""
    g = _grader(setname)
    out = {}
    for t in tasks:
        d = mkdir_work(f"grade-{setname}", git_commit=False)
        p = subprocess.run(["git", "-C", str(repo), "archive", ref], capture_output=True, check=True)
        subprocess.run(["tar", "-x", "-C", str(d)], input=p.stdout, check=True)
        out[t["id"]] = g.grade(t, d)
        remove(d)
    return out


def commits_since_base(d, ref="HEAD"):
    base = git(d, "rev-list", "--max-parents=0", ref).stdout.split()[-1]
    log = git(d, "log", "--format=%H%x09%an%x09%ae%x09%P%x09%s", f"{base}..{ref}").stdout.strip().splitlines()
    return [dict(zip(("sha", "author", "email", "parents", "subject"), l.split("\t"))) for l in log]


def diff_stat(d, ref="HEAD"):
    base = git(d, "rev-list", "--max-parents=0", ref).stdout.split()[-1]
    return git(d, "diff", "--stat", base, ref).stdout[-3000:]


def changed_files(d, a, b):
    return sorted(git(d, "diff", "--name-only", a, b).stdout.split())


def save(row):
    row = sanitize(row)
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(row) + "\n")
    return row


# ---------------------------------------------------------------- arms

def arm_seq(setname, rep, model):
    base, tasks = load_set(setname)
    order = tasks[rep % 4:] + tasks[:rep % 4]           # rotate the order across repeats
    wd = mkdir_work(f"{setname}-seq", base)
    prepare_repo(wd)
    t0 = time.time()
    sessions, harness_commits = [], []
    for t in order:
        r = run(ONE_TASK.format(repo=t["repo"], tests=t["tests_prefix"], issue=t["issue"].strip()), wd,
                f"{setname}-seq", rep, task=t["id"], model=model)
        sessions.append(slim(r))
        if commit_leftovers(wd, f"harness: uncommitted work after {t['id']}"):
            harness_commits.append(t["id"])
    wall = time.time() - t0
    grades = grade_commit(setname, wd, "HEAD", tasks)
    row = dict(set=setname, arm="seq", rep=rep, model=model, order=[t["id"] for t in order], wall_e2e=wall,
               sessions=sessions, harness_commits=harness_commits, grades=grades,
               commits=commits_since_base(wd), diffstat=diff_stat(wd))
    remove(wd)
    return save(row)


def arm_one(setname, rep, model, goal=False):
    base, tasks = load_set(setname)
    wd = mkdir_work(f"{setname}-{'goal' if goal else 'one'}", base)
    prepare_repo(wd)
    tf = " ".join(all_test_files(tasks))
    if goal:
        (wd / "ISSUES.md").write_text("# Open issues\n\n" + issue_block(tasks) + "\n")
        git(wd, "add", "ISSUES.md")
        git(wd, "commit", "-qm", "Add ISSUES.md")
        prompt = GOAL.format(test_files=tf)
    else:
        prompt = MULTI.format(n=len(tasks), repo=tasks[0]["repo"], tests=tasks[0]["tests_prefix"],
                              issues=issue_block(tasks))
    t0 = time.time()
    r = run(prompt, wd, f"{setname}-{'goal' if goal else 'one'}", rep, task="all4", model=model, timeout=2700)
    hc = commit_leftovers(wd, "harness: uncommitted work at end")
    wall = time.time() - t0
    grades = grade_commit(setname, wd, "HEAD", tasks)
    row = dict(set=setname, arm="goal" if goal else "one", rep=rep, model=model, wall_e2e=wall,
               sessions=[slim(r)], harness_commits=["all4"] if hc else [], grades=grades,
               commits=commits_since_base(wd), diffstat=diff_stat(wd))
    remove(wd)
    return save(row)


def arm_sub(setname, rep, model):
    base, tasks = load_set(setname)
    wd = mkdir_work(f"{setname}-sub", base)
    prepare_repo(wd)
    tf = " ".join(all_test_files(tasks))
    prompt = MULTI.format(n=len(tasks), repo=tasks[0]["repo"], tests=tasks[0]["tests_prefix"],
                          issues=issue_block(tasks)) + SUB.format(test_files=tf)
    t0 = time.time()
    r = run(prompt, wd, f"{setname}-sub", rep, task="all4", model=model, timeout=2700)
    wall = time.time() - t0
    wts = git(wd, "worktree", "list", "--porcelain").stdout
    branches = git(wd, "branch", "--format=%(refname:short)").stdout.split()
    merging = (wd / ".git/MERGE_HEAD").exists()
    hc = False if merging else commit_leftovers(wd, "harness: uncommitted work at end")
    grades = grade_commit(setname, wd, "HEAD", tasks)
    branch_grades = {}
    for b in branches:
        if b not in ("master", "main"):
            branch_grades[b] = grade_commit(setname, wd, b, tasks)
    row = dict(set=setname, arm="sub", rep=rep, model=model, wall_e2e=wall, sessions=[slim(r)],
               harness_commits=["all4"] if hc else [], left_mid_merge=merging, grades=grades,
               branch_grades=branch_grades, worktrees=wts[-3000:], branches=branches,
               commits=commits_since_base(wd), diffstat=diff_stat(wd))
    remove(wd)
    return save(row)


def arm_par(setname, rep, model, stagger=2.0):
    base, tasks = load_set(setname)
    wd = mkdir_work(f"{setname}-par", base)
    prepare_repo(wd)
    main = git(wd, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    base_sha = git(wd, "rev-parse", "HEAD").stdout.strip()
    names = [f"t{i + 1}-{uuid.uuid4().hex[:6]}" for i in range(len(tasks))]
    t0 = time.time()

    def one(i):
        time.sleep(stagger * i)
        t = tasks[i]
        return run(ONE_TASK.format(repo=t["repo"], tests=t["tests_prefix"], issue=t["issue"].strip()), wd,
                   f"{setname}-par", rep, task=t["id"], model=model, extra_args=["--worktree", names[i]])

    with ThreadPoolExecutor(max_workers=len(tasks)) as ex:
        recs = list(ex.map(one, range(len(tasks))))
    t_sessions = time.time() - t0
    sessions = [slim(r) for r in recs]
    harness_commits, branch_info = [], {}
    for i, t in enumerate(tasks):
        wt = wd / ".claude" / "worktrees" / names[i]
        br = f"worktree-{names[i]}"
        info = dict(name=names[i], branch=br, worktree_exists=wt.exists(),
                    branch_exists=bool(git(wd, "rev-parse", "--verify", "-q", br).stdout.strip()))
        if wt.exists() and commit_leftovers(wt, f"harness: uncommitted work in {names[i]}"):
            harness_commits.append(t["id"])
        if info["branch_exists"]:
            info["commits"] = commits_since_base(wd, br)
            info["files"] = changed_files(wd, base_sha, br)
        branch_info[t["id"]] = info
    # Grade each branch on its own, before merging (not part of the wall time).
    t_g = time.time()
    pre = {t["id"]: (grade_commit(setname, wd, branch_info[t["id"]]["branch"], [t])[t["id"]]
                     if branch_info[t["id"]]["branch_exists"] else None) for t in tasks}
    t_grade = time.time() - t_g
    # Merge the branches into the main branch, in task order.
    merges, resolutions = [], []
    tf = " ".join(all_test_files(tasks))
    for i, t in enumerate(tasks):
        info = branch_info[t["id"]]
        if not info["branch_exists"]:
            merges.append(dict(task=t["id"], status="no-branch"))
            continue
        m = git(wd, "merge", "--no-ff", "--no-edit", info["branch"])
        if m.returncode == 0:
            merges.append(dict(task=t["id"], status="clean"))
            continue
        conflicted = git(wd, "diff", "--name-only", "--diff-filter=U").stdout.split()
        r = run(RESOLVE.format(branch=info["branch"], repo=t["repo"], files=", ".join(conflicted), test_files=tf),
                wd, f"{setname}-par-resolve", rep, task=t["id"], model=model)
        still = (wd / ".git/MERGE_HEAD").exists()
        if still:   # Claude didn't finish the merge: commit what is there, markers and all, and record it
            git(wd, "add", "-A")
            git(wd, "commit", "-qm", f"harness: finish merge of {info['branch']}")
        markers = git(wd, "grep", "-l", "-E", "^(<<<<<<<|>>>>>>>) ").stdout.split()
        resolutions.append(slim(r))
        merges.append(dict(task=t["id"], status="conflict", files=conflicted, resolved_by="claude",
                           claude_finished_merge=not still, markers_left=markers))
    wall = time.time() - t0 - t_grade
    grades = grade_commit(setname, wd, main, tasks)
    row = dict(set=setname, arm="par", rep=rep, model=model, wall_e2e=wall, wall_sessions=t_sessions,
               grade_time_excluded=t_grade, sessions=sessions, resolutions=resolutions, merges=merges,
               harness_commits=harness_commits, branches=branch_info, pre_merge=pre, grades=grades,
               commits=commits_since_base(wd, main), diffstat=diff_stat(wd, main))
    remove(wd)
    return save(row)


ARMS = {"seq": arm_seq, "par": arm_par, "one": arm_one, "sub": arm_sub,
        "goal": lambda s, r, m: arm_one(s, r, m, goal=True)}


def show(transcript):
    ht.trace(transcript)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "run":
        s, a, rep = sys.argv[2], sys.argv[3], int(sys.argv[4])
        model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "claude-haiku-5-5"
        row = ARMS[a](s, rep, model)
        g = row["grades"]
        print(json.dumps(dict(set=s, arm=a, rep=rep, wall=round(row["wall_e2e"], 1),
                              resolved=sum(v["resolved"] for v in g.values()),
                              per_task={k: v["resolved"] for k, v in g.items()},
                              pre_merge={k: (v or {}).get("resolved") for k, v in (row.get("pre_merge") or {}).items()},
                              merges=row.get("merges"), harness_commits=row["harness_commits"],
                              cost=round(sum(x["cost"] for x in row["sessions"] + row.get("resolutions", [])), 4),
                              turns=sum(x["num_turns"] or 0 for x in row["sessions"]))))
    elif sys.argv[1] == "show":
        show(sys.argv[2])
