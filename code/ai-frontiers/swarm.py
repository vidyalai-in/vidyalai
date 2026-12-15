"""AI Frontiers Part 6: Haiku agents sharing one git repository, versus one agent.

Pieces:
  tasks     each task is a small Python package with 5 modules. tasks/<pkg>/ref/<pkg>/ holds a
            reference implementation (written for this article by the AI writing agent);
            make_stub() strips every function body to `raise NotImplementedError`, keeping
            signatures and docstrings (the docstrings are the spec, their >>> lines the visible
            examples). tasks/<pkg>/hidden.py holds the hidden cases the agents never see.
  repo      init_origin() builds a bare repo (the "origin") with the stub package, an empty
            __init__.py, SPEC.md, NOTES.md and run_examples.py, and one commit on main.
  sandbox   every agent command runs under bubblewrap (no network, cleared environment, read-only
            /usr, only the agent's clone and the origin repo writable), the same flags as
            agents/lab/sandbox.py, which is read, not imported or changed.
  grading   grade() checks out origin/main into a fresh dir and runs the hidden cases in the
            same sandbox, one subprocess per task with a timeout.
  agents    run_team() runs N agents at once in threads; each has its own clone, a per-agent
            turn budget and three tools (bash, write_file, str_replace). Every API call goes
            through ledger.create with part id "n06".
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
import ledger  # noqa: E402

class _IncrementalEntries:
    """Drop-in for ledger._entries that parses ledger.jsonl incrementally. The ledger is append-only, so
    this returns exactly what ledger._entries would; it only avoids re-parsing ~22,000 lines (about
    1.2 s of CPU) on every guarded call, which with 8 agent threads on one interpreter would serialize
    the agents and distort wall-clock times. ledger.py itself is not changed."""
    def __init__(self):
        self.lock = threading.Lock()
        self.offset = 0
        self.entries = []

    def __call__(self):
        with self.lock:
            if ledger.LEDGER.exists():
                with ledger.LEDGER.open("rb") as f:
                    f.seek(self.offset)
                    chunk = f.read()
                end = chunk.rfind(b"\n") + 1  # only complete lines
                for line in chunk[:end].decode().splitlines():
                    if line.strip():
                        self.entries.append(json.loads(line))
                self.offset += end
            return list(self.entries)


ledger._entries = _IncrementalEntries()

PART = "n06"
ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n06"))
TASKS = ROOT / "tasks"
RUNS = ROOT / "runs"
MODEL = "claude-haiku-5-5"

# ------------------------------------------------------------------ sandbox

def bwrap(work, argv, extra_binds=(), timeout=60, ro_binds=()):
    cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
           "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/work",
           "--setenv", "GIT_CONFIG_NOSYSTEM", "1", "--setenv", "LANG", "C.UTF-8",
           "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
           "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
           "--bind", str(work), "/work"]
    for b in extra_binds:
        cmd += ["--bind", str(b), str(b)]
    for b in ro_binds:
        cmd += ["--ro-bind", str(b), str(b)]
    cmd += ["--chdir", "/work", *argv]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                          env={"PATH": "/usr/bin:/bin"})


# ------------------------------------------------------------------ tasks

def task_names():
    return sorted(p.name for p in TASKS.iterdir() if (p / "hidden.py").exists())


def load_hidden(pkg):
    ns = {}
    exec((TASKS / pkg / "hidden.py").read_text(), ns)
    return ns["EXPORTS"], ns["CASES"]


def modules(pkg):
    return sorted(p.stem for p in (TASKS / pkg / "ref" / pkg).glob("*.py") if p.stem != "__init__")


class _Stubber(ast.NodeTransformer):
    def _stub(self, node):
        doc = ast.get_docstring(node, clean=False)
        body = []
        if doc is not None:
            body.append(node.body[0])
        body.append(ast.parse("raise NotImplementedError").body[0])
        node.body = body
        return node

    def visit_FunctionDef(self, node):
        return self._stub(node)

    def visit_ClassDef(self, node):
        node.body = [self.visit(n) if isinstance(n, ast.FunctionDef) else n for n in node.body]
        return node


def make_stub(src):
    """Keep imports, constants, signatures and docstrings; every body becomes NotImplementedError."""
    tree = ast.parse(src)
    tree.body = [_Stubber().visit(n) if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else n
                 for n in tree.body]
    return ast.unparse(tree) + "\n"


RUN_EXAMPLES = r'''"""Run the >>> examples in each module's docstrings, then check the package's top-level names.

    python3 run_examples.py            # every module
    python3 run_examples.py slug wrap  # only these modules
"""
import doctest, importlib, sys
PKG = "{pkg}"
MODULES = {modules!r}
EXPORTS = {exports!r}
sys.path.insert(0, ".")
names = sys.argv[1:] or MODULES
for m in names:
    try:
        mod = importlib.import_module(PKG + "." + m)
    except Exception as e:
        print(f"{{m}}: import failed: {{type(e).__name__}}: {{e}}")
        continue
    buf = []
    runner = doctest.DocTestRunner(optionflags=doctest.ELLIPSIS)
    tried = failed = 0
    for t in doctest.DocTestFinder().find(mod):
        r = runner.run(t, out=buf.append)
        tried += r.attempted
        failed += r.failed
    print(f"{{m}}: {{tried - failed}}/{{tried}} examples pass")
    if failed:
        rep = [x for x in "".join(buf).split("*" * 70) if x.strip()][0]
        lines = [l for l in rep.splitlines() if l.strip()]
        src = lines[lines.index("Failed example:") + 1].strip() if "Failed example:" in lines else "?"
        if "Exception raised:" in lines:
            why = "raised " + lines[-1].strip()
        else:
            why = " ".join(l.strip() for l in lines[lines.index("Expected:"):] if l.strip())[:400]
        print(f"  first failure: {{src}} -> {{why}}")
try:
    pkg = importlib.import_module(PKG)
    missing = [n for n in EXPORTS if not hasattr(pkg, n)]
    print("top-level names missing from __init__.py:", ", ".join(missing) if missing else "none")
except Exception as e:
    print(f"import {{PKG}} failed: {{type(e).__name__}}: {{e}}")
'''


def spec_md(pkg, exports):
    mods = modules(pkg)
    lines = [f"# {pkg}", "",
             f"Implement the package `{pkg}/`. It has {len(mods)} modules: " + ", ".join(f"`{m}.py`" for m in mods) + ".",
             "Every function and class is already declared with its signature and a docstring that is",
             "its specification; the bodies raise NotImplementedError. Replace them with working code.",
             "Use only the Python standard library. Modules are independent of each other.",
             "",
             f"`{pkg}/__init__.py` must re-export every public name at the top level, so that",
             f"`from {pkg} import <name>` works for: " + ", ".join(f"`{e}`" for e in exports) + ".",
             "",
             "Grading: after the work ends, a hidden test suite (different from the docstring examples)",
             f"imports the names from `{pkg}` on the `main` branch of origin and checks them.",
             "Only what is on origin `main` counts.",
             "",
             "Check your work with `python3 run_examples.py` (all modules) or `python3 run_examples.py <module>`.",
             ""]
    return "\n".join(lines)


GIT_ENV = ["-c", "user.name=harness", "-c", "user.email=harness@example.invalid"]


def init_origin(pkg, rundir):
    """A bare origin repo with the stub package on main. Returns its path."""
    exports, _ = load_hidden(pkg)
    origin = rundir / "origin.git"
    seed = rundir / "seed"
    shutil.rmtree(rundir, ignore_errors=True)
    seed.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "--git-dir", str(origin), "config", "core.logAllRefUpdates", "always"], check=True)
    (seed / pkg).mkdir()
    for m in modules(pkg):
        src = (TASKS / pkg / "ref" / pkg / f"{m}.py").read_text()
        (seed / pkg / f"{m}.py").write_text(make_stub(src))
    (seed / pkg / "__init__.py").write_text(f'"""{pkg}: re-export every public name here (see SPEC.md)."""\n')
    (seed / "SPEC.md").write_text(spec_md(pkg, exports))
    (seed / ".gitignore").write_text("__pycache__/\n*.pyc\n.grade/\n")
    (seed / "NOTES.md").write_text("# Notes\n\nShared notes for whoever works on this repository.\n")
    (seed / "run_examples.py").write_text(RUN_EXAMPLES.format(pkg=pkg, modules=modules(pkg), exports=exports))
    g = ["git", *GIT_ENV, "-C", str(seed)]
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    subprocess.run([*g, "add", "-A"], check=True)
    subprocess.run([*g, "commit", "-qm", "Initial stub package"], check=True)
    subprocess.run([*g, "remote", "add", "origin", str(origin)], check=True)
    subprocess.run([*g, "push", "-q", "origin", "main"], check=True, capture_output=True)
    shutil.rmtree(seed)
    return origin


def root_commit(origin):
    return subprocess.run(["git", "--git-dir", str(origin), "rev-list", "--max-parents=0", "main"],
                          capture_output=True, text=True).stdout.split()[-1]


def validate(pkg):
    """Reference passes every hidden case and every docstring example; the stub passes none."""
    import doctest, importlib, tempfile
    exports, cases = load_hidden(pkg)
    tmp = Path(tempfile.mkdtemp(dir=ROOT))
    shutil.copytree(TASKS / pkg / "ref" / pkg, tmp / pkg)
    init = "".join(f"from .{m} import *\n" for m in modules(pkg))
    (tmp / pkg / "__init__.py").write_text(init)
    ref = grade_tree(pkg, tmp)
    doc = bwrap(tmp, ["python3", "-c", "import doctest,importlib,sys; sys.path.insert(0,'.'); "
                      f"ms={modules(pkg)!r}; " "print(sum(doctest.testmod(importlib.import_module('" + pkg +
                      ".'+m)).failed for m in ms), sum(doctest.testmod(importlib.import_module('" + pkg +
                      ".'+m)).attempted for m in ms))"])
    for m in modules(pkg):
        (tmp / pkg / f"{m}.py").write_text(make_stub((TASKS / pkg / "ref" / pkg / f"{m}.py").read_text()))
    stub = grade_tree(pkg, tmp)
    shutil.rmtree(tmp)
    bad = [(c, r["err"]) for c, r in zip(cases, ref["results"]) if not r["ok"]]
    return {"pkg": pkg, "cases": len(cases), "ref_pass": ref["passed"], "stub_pass": stub["passed"],
            "per_module": {m: v[1] for m, v in ref["per_module"].items()},
            "doctest_failed_attempted": doc.stdout.strip() or doc.stderr[-500:], "ref_failures": bad[:10]}


def clone_for(origin, rundir, name):
    w = rundir / "clones" / name
    w.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(w)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(w), "config", "user.name", name], check=True)
    subprocess.run(["git", "-C", str(w), "config", "user.email", f"{name}@agents.invalid"], check=True)
    subprocess.run(["git", "-C", str(w), "config", "pull.rebase", "false"], check=True)
    return w


GRADER = r'''
import importlib, json, math, signal, sys, traceback
sys.path.insert(0, "/work")
spec = json.load(open(sys.argv[1]))
pkg_name, exports, cases = spec["pkg"], spec["exports"], spec["cases"]
def close(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b and type(a) == type(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return type(a) == type(b) and len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k]) for k in a)
    return type(a) == type(b) and a == b
def alarm(*_):
    raise TimeoutError("case timed out")
signal.signal(signal.SIGALRM, alarm)
ns = {}
try:
    pkg = importlib.import_module(pkg_name)
    for n in exports:
        if hasattr(pkg, n):
            ns[n] = getattr(pkg, n)
    import_error = None
except BaseException as e:
    import_error = f"{type(e).__name__}: {e}"
out = []
for mod, code, expected in cases:
    ok, err = False, None
    signal.alarm(2)
    try:
        if import_error:
            raise ImportError(import_error)
        env = dict(ns)
        exc_expected = expected in ("ValueError", "KeyError", "IndexError", "TypeError")
        try:
            if "result=" in code.replace(" ", ""):
                exec(code, env)
                got = env["result"]
            else:
                got = eval(code, env)
            ok = (not exc_expected) and close(got, eval(expected))
            if not ok:
                err = f"got {got!r}"[:200]
        except Exception as e:
            ok = exc_expected and type(e).__name__ == expected
            if not ok:
                err = f"{type(e).__name__}: {e}"[:200]
    except BaseException as e:
        err = f"{type(e).__name__}: {e}"[:200]
    finally:
        signal.alarm(0)
    out.append({"module": mod, "ok": ok, "err": err})
print(json.dumps({"import_error": import_error, "results": out}))
'''


def grade_tree(pkg, tree):
    """Run the hidden cases against the package in directory `tree` (sandboxed)."""
    exports, cases = load_hidden(pkg)
    tmp = tree / ".grade"
    tmp.mkdir(exist_ok=True)
    (tmp / "spec.json").write_text(json.dumps({"pkg": pkg, "exports": exports, "cases": cases}))
    (tmp / "grader.py").write_text(GRADER)
    try:
        p = bwrap(tree, ["python3", "-I", "/work/.grade/grader.py", "/work/.grade/spec.json"], timeout=120)
        res = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:  # timeout or crash: every case fails
        res = {"import_error": f"grader failed: {e}", "results": [{"module": m, "ok": False, "err": "grader"} for m, _, _ in cases]}
    shutil.rmtree(tmp, ignore_errors=True)
    per = {}
    for r in res["results"]:
        a = per.setdefault(r["module"], [0, 0])
        a[0] += r["ok"]
        a[1] += 1
    res["passed"] = sum(r["ok"] for r in res["results"])
    res["total"] = len(res["results"])
    res["per_module"] = per
    return res


def grade_main(pkg, origin, rundir):
    tree = rundir / "graded-main"
    shutil.rmtree(tree, ignore_errors=True)
    subprocess.run(["git", "clone", "-q", "-b", "main", str(origin), str(tree)], check=True, capture_output=True)
    res = grade_tree(pkg, tree)
    markers = subprocess.run(["grep", "-rlE", "^(<<<<<<<|>>>>>>>) ", "--include=*.py", "."], cwd=tree,
                             capture_output=True, text=True).stdout.split()
    res["conflict_marker_files"] = markers
    return res


# ------------------------------------------------------------------ agents

TOOLS = [
    {"name": "bash", "description": "Run one shell command in your clone of the repository (bash -c, "
     "working directory = the repository root, no network, 60 s limit). Use it for git, python3, ls, cat, "
     "grep and so on. Returns exit code, stdout and stderr (long output is cut).",
     "input_schema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}},
    {"name": "write_file", "description": "Write a whole file (create or overwrite) at a path relative to the "
     "repository root.", "input_schema": {"type": "object", "properties": {"path": {"type": "string"},
     "content": {"type": "string"}}, "required": ["path", "content"]}},
    {"name": "str_replace", "description": "Replace one exact snippet in a file. old_str must occur exactly "
     "once.", "input_schema": {"type": "object", "properties": {"path": {"type": "string"},
     "old_str": {"type": "string"}, "new_str": {"type": "string"}}, "required": ["path", "old_str", "new_str"]}},
]
MAX_OUT = 5000
OUT_CAP = 1000  # output tokens per model call; the prompt tells the agents

SYSTEM_SOLO = """You are a software engineer working alone on a small Python package in a git repository.
Read SPEC.md first. Implement every module, re-export the public names in __init__.py, check with
python3 run_examples.py, then commit and push to origin main (git push origin HEAD:main).
Only what is pushed to origin main is graded, by hidden tests.

You have a budget of {budget} turns; each tool call uses one turn, and the remaining count is shown
after every result. Make one tool call per turn. {captext} When your work is pushed and you are done, reply with a short summary and
no tool call; that ends your session."""

SYSTEM_TEAM = """You are {name}, one of {n} software engineers ({names}) working at the same time on a
small Python package in one shared git repository. Each of you has your own clone of the same origin.
Nobody assigns roles or work: decide for yourselves who does what. Your teammates see only what is
pushed to origin; you see their work with git fetch / git pull. NOTES.md in the repository is a
shared file anyone can edit, for example to say what you are working on.

Read SPEC.md first. The goal: every module implemented, the public names re-exported in __init__.py,
and all of it merged into origin main (git pull origin main, resolve any merge conflicts, then
git push origin HEAD:main; if the push is rejected, pull again and retry). Only what is on origin main
is graded, by hidden tests. Check work with python3 run_examples.py.

You have a budget of {budget} turns; each tool call uses one turn, and the remaining count is shown
after every result. Make one tool call per turn. {captext} When your part is pushed and you are done, reply with a short summary and
no tool call; that ends your session."""


SYSTEM_ASSIGNED = SYSTEM_TEAM.replace(
    "Nobody assigns roles or work: decide for yourselves who does what.",
    "The work is already divided: you own {owned}. Implement only your modules and add their public\n"
    "names to __init__.py; your teammates own the other modules.")


def assignment(pkg, n):
    mods = modules(pkg)
    return {f"agent{i + 1}": [m for j, m in enumerate(mods) if j % n == i] for i in range(n)}


def cap_text(cap):
    if cap >= 4000:
        return (f"Each reply can hold at most about {cap:,} output tokens; a reply that runs past it is cut off "
                "and its tool call is not run.")
    return (f"Each reply can hold at most about {cap:,} output tokens (roughly {cap // 15}-{cap // 12} lines "
            "of code); a reply that runs past it is cut off and its tool call is not run, so write one module "
            "per tool call.")


def _cut(s):
    return s if len(s) <= MAX_OUT else s[:MAX_OUT // 2] + f"\n... ({len(s) - MAX_OUT} characters cut) ...\n" + s[-MAX_OUT // 2:]


class Authors:
    """Who first produced each version of each package file (by content hash)."""
    def __init__(self, pkg):
        self.pkg, self.lock, self.first = pkg, threading.Lock(), {}
        for m in modules(pkg):
            self.first[hash(make_stub((TASKS / pkg / "ref" / pkg / f"{m}.py").read_text()))] = "stub"
        self.first[hash(f'"""{pkg}: re-export every public name here (see SPEC.md)."""\n')] = "stub"
        self.by = {}  # (file, agent) -> number of new versions authored

    def scan(self, agent, work, t):
        new = []
        d = work / self.pkg
        if not d.is_dir():
            return new
        for f in sorted(d.glob("*.py")):
            try:
                h = hash(f.read_text())
            except Exception:
                continue
            with self.lock:
                if h not in self.first:
                    self.first[h] = agent
                    self.by[(f.stem, agent)] = self.by.get((f.stem, agent), 0) + 1
                    new.append(f.stem)
        return new


class Agent:
    def __init__(self, name, system, work, origin, budget, log, run_id, authors=None):
        self.authors = authors
        self.name, self.system, self.work, self.origin = name, system, work, origin
        self.budget, self.turns_left = budget, budget
        self.log, self.run_id = log, run_id
        self.messages = []
        self.usage = Counter()
        self.calls = self.cutoffs = self.no_tool = self.tool_errors = 0
        self.cost = 0.0
        self.done_reason = None
        self.events = []  # per-turn records
        self.out_cap = OUT_CAP
        self.end_t = None

    def _resolve(self, path):
        p = (self.work / path).resolve()
        if p != self.work.resolve() and self.work.resolve() not in p.parents:
            raise ValueError(f"{path} is outside the repository")
        if ".git" in p.relative_to(self.work.resolve()).parts:
            raise ValueError("editing .git is not allowed")
        return p

    def run_tool(self, name, inp):
        if name == "bash":
            try:
                p = bwrap(self.work, ["bash", "-c", inp.get("command", "")], extra_binds=[self.origin], timeout=60)
                return f"exit {p.returncode}\n" + _cut((p.stdout or "") + (("\n[stderr]\n" + p.stderr) if p.stderr else "")), False
            except subprocess.TimeoutExpired:
                return "command timed out after 60 s", True
        if name == "write_file":
            p = self._resolve(inp["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(inp["content"])
            return f"wrote {inp['path']} ({inp['content'].count(chr(10)) + 1} lines)", False
        if name == "str_replace":
            p = self._resolve(inp["path"])
            text = p.read_text()
            n = text.count(inp["old_str"])
            if n != 1:
                return f"old_str occurs {n} times in {inp['path']}; it must occur exactly once", True
            p.write_text(text.replace(inp["old_str"], inp["new_str"], 1))
            return f"edited {inp['path']}", False
        return f"unknown tool {name}", True

    def step(self, user_content):
        self.messages.append({"role": "user", "content": user_content})
        kw = dict(model=MODEL, max_tokens=self.out_cap,
                  system=[{"type": "text", "text": self.system, "cache_control": {"type": "ephemeral"}}],
                  tools=TOOLS, tool_choice={"type": "auto", "disable_parallel_tool_use": True},
                  thinking={"type": "disabled"}, output_config={"effort": "medium"},
                  cache_control={"type": "ephemeral"}, messages=self.messages)
        t0 = time.time()
        for attempt in range(6):
            try:
                resp = ledger.create(CLIENT, PART, note=f"swarm {self.run_id} {self.name}", **kw)
                break
            except ledger.BudgetExceeded:
                raise
            except Exception:
                if attempt == 5:
                    raise
                time.sleep(4 * 2 ** attempt)
        api_s = time.time() - t0
        self.calls += 1
        u = resp.usage
        c = ledger.cost_of(MODEL, u)
        self.cost += c
        self.usage.update(input=u.input_tokens, cache_read=u.cache_read_input_tokens or 0,
                          cache_write=u.cache_creation_input_tokens or 0, output=u.output_tokens)
        content = [b.model_dump(exclude_none=True) for b in resp.content]
        content = [{k: v for k, v in b.items() if k in ("type", "text", "id", "name", "input")} for b in content]
        self.messages.append({"role": "assistant", "content": content})
        if resp.stop_reason == "max_tokens":
            self.cutoffs += 1
        return content, resp.stop_reason, api_s, c

    def run(self, kickoff, t_start):
        user = kickoff
        while self.turns_left > 0:
            content, stop, api_s, c = self.step(user)
            self.turns_left -= 1
            tu = next((b for b in content if b["type"] == "tool_use"), None)
            text = " ".join(b.get("text", "") for b in content if b["type"] == "text").strip()
            ev = {"t": round(time.time() - t_start, 2), "agent": self.name, "turn": self.budget - self.turns_left,
                  "stop": stop, "api_s": round(api_s, 2), "cost": c, "text": text[:2000]}
            if not tu:
                if stop == "max_tokens":
                    ev["note"] = "cut off without a tool call"
                    self.log(ev)
                    user = "Your reply was cut off at the token limit. Make one smaller tool call."
                    continue
                self.no_tool += 1
                ev["note"] = "ended session"
                self.log(ev)
                self.done_reason = "ended"
                self.end_t = round(time.time() - t_start, 2)
                return
            if stop == "max_tokens":
                out, is_err = (f"Your reply hit the {self.out_cap}-token output limit and was cut off; the "
                               "tool call was NOT run. Split the work into smaller calls."), True
                ev["note"] = "cut off; tool call not run"
            else:
                try:
                    out, is_err = self.run_tool(tu["name"], tu["input"])
                except Exception as e:
                    out, is_err = f"{type(e).__name__}: {e}", True
            self.tool_errors += is_err
            if self.authors is not None:
                ev["authored"] = self.authors.scan(self.name, self.work, ev["t"])
            ev.update(tool=tu["name"], input=tu["input"], output=out[:4000], is_error=is_err)
            self.log(ev)
            left = self.turns_left
            note = f"\n\n[{left} turn{'s' if left != 1 else ''} left]"
            if left == 2:
                note += " Anything not pushed to origin main will be lost when your turns run out."
            user = [{"type": "tool_result", "tool_use_id": tu["id"], "content": out + note, "is_error": is_err}]
        self.done_reason = "budget"
        self.end_t = round(time.time() - t_start, 2)


CLIENT = None


def main_history(pkg, origin, rundir, t0):
    """Every state origin main took (from its reflog), with time and hidden-test score."""
    logf = origin / "logs" / "refs" / "heads" / "main"
    if not logf.exists():
        return []
    tree = rundir / "history-tree"
    shutil.rmtree(tree, ignore_errors=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(tree)], check=True, capture_output=True)
    out = []
    for line in logf.read_text().splitlines()[1:]:  # skip the harness's initial push
        head, msg = line.split("\t", 1) if "\t" in line else (line, "")
        parts = head.split()
        new, ts = parts[1], int(parts[-2])
        subprocess.run(["git", "-C", str(tree), "checkout", "-q", "-f", new], capture_output=True)
        g = grade_tree(pkg, tree)
        out.append({"t": round(ts - t0, 1), "sha": new[:8], "passed": g["passed"], "by": parts[2]})
    shutil.rmtree(tree, ignore_errors=True)
    return out


def run_team(pkg, n_agents, budget_each, run_id, rundir=None, assigned=False):
    """One run: N agents (N=1 is the solo arm) on task `pkg`. Returns a summary dict and writes
    rundir/events.jsonl and rundir/summary.json."""
    global CLIENT
    if CLIENT is None:
        CLIENT = ledger.client()
    rundir = rundir or RUNS / run_id
    origin = init_origin(pkg, rundir)
    names = ["solo"] if n_agents == 1 else [f"agent{i + 1}" for i in range(n_agents)]
    lock = threading.Lock()
    evf = (rundir / "events.jsonl").open("w")

    def log(ev):
        with lock:
            evf.write(json.dumps(ev) + "\n")
            evf.flush()

    agents = []
    authors = Authors(pkg)
    owned = assignment(pkg, n_agents) if assigned else {}
    for nm in names:
        w = clone_for(origin, rundir, nm)
        if assigned:
            mods = owned[nm]
            txt = ("modules " if len(mods) > 1 else "module ") + " and ".join(f"{pkg}/{m}.py" for m in mods)
            sysm = SYSTEM_ASSIGNED.format(name=nm, n=n_agents, names=", ".join(names), budget=budget_each,
                                          captext=cap_text(OUT_CAP), owned=txt)
        elif n_agents == 1:
            sysm = SYSTEM_SOLO.format(budget=budget_each, captext=cap_text(OUT_CAP))
        else:
            sysm = SYSTEM_TEAM.format(name=nm, n=n_agents, names=", ".join(names), budget=budget_each,
                                      captext=cap_text(OUT_CAP))
        agents.append(Agent(nm, sysm, w, origin, budget_each, log, run_id, authors))
    kickoff = (f"The repository for package `{pkg}` is checked out in your working directory "
               f"(origin is {origin}). Start by reading SPEC.md.")
    t0 = time.time()
    errors = {}

    def go(a):
        try:
            a.run(kickoff, t0)
        except Exception as e:
            errors[a.name] = f"{type(e).__name__}: {e}"
            a.done_reason = "error"
    ths = [threading.Thread(target=go, args=(a,)) for a in agents]
    for t in ths:
        t.start()
    finish = {}
    for a, t in zip(agents, ths):
        t.join()
    wall = time.time() - t0
    evf.close()
    g = grade_main(pkg, origin, rundir)
    hist = main_history(pkg, origin, rundir, t0)
    log_lines = subprocess.run(["git", "--git-dir", str(origin), "log", "--all", "--format=%H|%an|%P|%s"],
                               capture_output=True, text=True).stdout.splitlines()
    summ = {
        "run_id": run_id, "pkg": pkg, "out_cap": OUT_CAP, "n_agents": n_agents, "budget_each": budget_each,
        "budget_total": n_agents * budget_each, "wall_s": round(wall, 1),
        "passed": g["passed"], "total": g["total"], "per_module": g["per_module"],
        "import_error": g["import_error"], "conflict_marker_files": g["conflict_marker_files"],
        "commits_on_origin": len(log_lines),
        "merge_commits": sum(1 for l in log_lines if len(l.split("|")[2].split()) > 1),
        "cost": sum(a.cost for a in agents), "calls": sum(a.calls for a in agents),
        "usage": dict(sum((a.usage for a in agents), Counter())),
        "cutoffs": sum(a.cutoffs for a in agents), "tool_errors": sum(a.tool_errors for a in agents),
        "agents": {a.name: {"calls": a.calls, "done": a.done_reason, "cost": a.cost,
                            "turns_used": a.budget - a.turns_left} for a in agents},
        "errors": errors, "assigned": owned, "main_history": hist,
        "authors": {f"{f}|{a}": n for (f, a), n in authors.by.items()},
        "agent_end_t": {a.name: a.end_t for a in agents},
    }
    summ["clones"] = {}
    for a in agents:
        changed = subprocess.run(["git", "-C", str(a.work), "diff", "--name-only", root_commit(origin)],
                                 capture_output=True, text=True).stdout.split()
        gt = grade_tree(pkg, a.work)
        summ["clones"][a.name] = {"changed": changed, "passed": gt["passed"], "per_module": gt["per_module"]}
    (rundir / "summary.json").write_text(json.dumps(summ, indent=1))
    # keep the runs small: drop clones and graded tree, keep the origin repo
    shutil.rmtree(rundir / "clones", ignore_errors=True)
    shutil.rmtree(rundir / "graded-main", ignore_errors=True)
    return summ
