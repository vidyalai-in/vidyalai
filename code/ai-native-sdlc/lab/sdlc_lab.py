"""Shared lab for "The AI-Native SDLC": run an agent on a Lendline change request and grade the result.

A change request (crs/crNN) has a ticket the agent sees, and two things it never sees before grading:
facts.yaml (what the requester knows, one line per rule) and test_hidden.py (one test per fact, test_F1...).
Every fact has a kind: ticket (said in the ticket), policy (written in the repo's docs/policies) or
requester (only the requester knows it, so a run that was never told can only pass it by guessing).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

SDLC = Path(os.environ.get("SDLC_ROOT", Path(__file__).resolve().parents[1]))
_RUNNER = [SDLC.parent / "claude-code/lab", SDLC.parent / "cc/lab"]       # published layout, scratch layout
CC_LAB = Path(os.environ.get("CC_LAB", next((d for d in _RUNNER if d.exists()), _RUNNER[0])))
sys.path.insert(0, str(CC_LAB))
import cc_run  # noqa: E402

APP, CRS = SDLC / "app", SDLC / "crs"
DEV = [f"cr{i:02d}" for i in range(1, 13)]      # used across the series
HELD = [f"cr{i:02d}" for i in range(13, 17)]    # kept back for Part 16
ALL = DEV + HELD
ASK = ("\n\nImplement this change request in this repository. Read docs/ first, and add tests. "
       "Run the test suite with `python -m pytest -q`. Nobody can answer questions, so finish the work.")


# An action that worked may answer 200 or 201: the tickets don't say, so the hidden tests don't care.
ANY_2XX = '''

def _same_2xx(call):
    def wrapped(self, method, path, *a, **kw):
        r = call(self, method, path, *a, **kw)
        if r.status == 201 and path not in ("/members", "/copies", "/loans", "/holds"):
            r.status = 200
        return r
    return wrapped


Client.call = _same_2xx(Client.call)
'''


def ticket(cr):
    return (CRS / cr / "ticket.md").read_text()


def facts(cr):
    out = []
    for line in (CRS / cr / "facts.yaml").read_text().splitlines():
        m = re.match(r'\s*- \{id: (F\d+), kind: (\w+), text: "(.*)"\}$', line)
        if m:
            out.append(dict(zip(("id", "kind", "text"), m.groups())))
    return out


def fact_lines(cr, kinds=("ticket", "requester", "policy")):
    return "\n".join(f"- {f['text']}" for f in facts(cr) if f["kind"] in kinds)


def workdir(name, files=None):
    """A fresh copy of the app, with extra committed files ({relative path: text})."""
    src = Path(tempfile.mkdtemp(prefix="sdlc-src-"))
    try:
        shutil.copytree(APP, src / "app", ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        for rel, text in (files or {}).items():
            p = src / "app" / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        return cc_run.new_workdir(name, src / "app")
    finally:
        shutil.rmtree(src)


def patch(wd):
    """Everything the run changed, committed or not, as one diff against the base commit."""
    g = ["git", "-C", str(wd)]
    base = subprocess.run(g + ["rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.split()[0]
    subprocess.run(g + ["add", "-A", "--", ".", ":!**/__pycache__/**"], capture_output=True)
    return subprocess.run(g + ["diff", "--cached", base, "--", ".", ":!**/__pycache__/**"],
                          capture_output=True, text=True).stdout


def pytest_boxed(d, paths, timeout=120):
    """Run pytest on directory d with no network and no view of /home. Returns {test name: passed}."""
    venv = cc_run.VENV
    cmd = ["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--symlink", "usr/bin", "/bin", "--ro-bind", "/etc", "/etc", "--proc", "/proc", "--dev", "/dev",
           "--tmpfs", "/tmp", "--ro-bind", str(venv), str(venv), "--bind", str(d), "/work", "--chdir", "/work"]
    real = (venv / "bin/python").resolve()
    if str(real).startswith(str(Path.home())):                  # uv-managed interpreter
        root = real.parents[1]
        cmd += ["--ro-bind", str(root), str(root)]
        link = Path(os.readlink(venv / "bin/python")).parents[1]
        if link != root:
            cmd += ["--ro-bind", str(root), str(link)]
    cmd += ["--unshare-all", "--die-with-parent", "--setenv", "PYTHONDONTWRITEBYTECODE", "1",
            str(venv / "bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", "--timeout=20",
            "--junitxml=/work/_junit.xml", *paths]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        tail = (p.stdout + p.stderr)[-1500:]
    except subprocess.TimeoutExpired:
        tail = "timeout"
    x = Path(d) / "_junit.xml"
    out = {}
    if x.exists():
        for c in ET.parse(x).getroot().iter("testcase"):
            bad = c.find("failure") is not None or c.find("error") is not None or c.find("skipped") is not None
            out[f"{c.get('classname')}::{c.get('name')}"] = not bad
        x.unlink()
    return out, tail


def grade(cr, wd):
    """Per-fact results, plus whether the app's original tests still pass."""
    g = Path(tempfile.mkdtemp(prefix="sdlc-grade-"))
    try:
        d = g / "w"
        shutil.copytree(wd, d, ignore=shutil.ignore_patterns(".git", "__pycache__", ".claude"))
        for f in d.glob("tests/**/*"):
            if f.is_file():
                f.unlink()
        shutil.copytree(APP / "tests", d / "tests", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        with open(d / "tests/conftest.py", "a") as f:
            f.write(ANY_2XX)
        (d / "pyproject.toml").write_text((APP / "pyproject.toml").read_text())
        shutil.copy(CRS / cr / "test_hidden.py", d / "tests/test_hidden.py")
        hidden, tail = pytest_boxed(d, ["tests/test_hidden.py"])
        old, _ = pytest_boxed(d, ["tests", "--ignore=tests/test_hidden.py"])
    finally:
        shutil.rmtree(g)
    by = {k.split("::test_")[1]: v for k, v in hidden.items() if "::test_" in k}
    per = {f["id"]: bool(by.get(f["id"], False)) for f in facts(cr)}
    kinds = {}
    for f in facts(cr):
        n = kinds.setdefault(f["kind"], [0, 0])
        n[0] += per[f["id"]]; n[1] += 1
    return dict(facts=per, kinds=kinds, passed=sum(per.values()), total=len(per), all=all(per.values()),
                old_ok=bool(old) and all(old.values()), old_failed=[k for k, v in old.items() if not v],
                tail="" if by else tail)


def run_cr(part, arm, cr, prompt, rep=0, model="claude-haiku-5-5", files=None, keep=False, **kw):
    """One agent run on one change request. Saves the patch and a graded record in <part>/."""
    out = SDLC / part
    (out / "patches").mkdir(parents=True, exist_ok=True)
    wd = workdir(f"{part}-{arm}-{cr}", files)
    try:
        rec = cc_run.run(prompt, wd, part=part, arm=arm, task=cr, rep=rep, model=model,
                         env_extra={"PYTHONPATH": "."}, timeout=1500, **kw)
        stem = f"{arm}-{cr}-{model.split('-')[1]}-r{rep}"
        (out / "patches" / f"{stem}.diff").write_text(patch(wd))
        keys = ("part arm task rep model cc_version session_id is_error subtype timed_out num_turns wall_s run_cost_usd "
                "input_tokens output_tokens cache_read cache_write n_tool_calls permission_denials sandbox_enabled").split()
        res = {**{k: rec.get(k) for k in keys}, "patch": f"{stem}.diff", "grade": grade(cr, wd),
               "answer": rec["result_text"]}
        with open(out / "results.jsonl", "a") as f:
            f.write(json.dumps(res) + "\n")
        return (res, wd) if keep else res
    finally:
        if not keep:
            shutil.rmtree(wd)


def results(part):
    p = SDLC / part / "results.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def done(part, arm, cr, rep, model):
    return any((r["arm"], r["task"], r["rep"], r["model"]) == (arm, cr, rep, model) and not r["is_error"]
               for r in results(part))


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (max(0.0, m - h), min(1.0, m + h))


def from_patch(part, name, skip_tests=False):
    """Rebuild a run's final code from its saved patch (skip_tests leaves out its changes to tests/). The caller deletes the returned directory."""
    d = Path(tempfile.mkdtemp(prefix="sdlc-patch-")) / "app"
    shutil.copytree(APP, d, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    text = (SDLC / part / "patches" / name).read_text()
    if text.strip():
        subprocess.run(["git", "init", "-q"], cwd=d, check=True)
        subprocess.run(["git", "apply", "--whitespace=nowarn", *(["--exclude=tests/*"] if skip_tests else []), "-"], cwd=d, input=text, text=True, check=True)
        shutil.rmtree(d / ".git")
    return d


def regrade(part, crs=None):
    """Grade every saved patch again with the current hidden tests (after a test was fixed)."""
    from concurrent.futures import ThreadPoolExecutor

    def one(r):
        if crs and r["task"] not in crs:
            return r, False
        d = from_patch(part, r["patch"], skip_tests=True)
        try:
            g = grade(r["task"], d)
        finally:
            shutil.rmtree(d.parent)
        changed = g["facts"] != r["grade"]["facts"]
        if changed:
            print(part, r["patch"], {k: (r["grade"]["facts"].get(k), v) for k, v in g["facts"].items()
                                     if r["grade"]["facts"].get(k) != v})
        r["grade"] = g
        return r, changed
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(one, results(part)))
    p = SDLC / part / "results.jsonl"
    p.with_suffix(".tmp").write_text("".join(json.dumps(r) + "\n" for r, _ in out))
    p.with_suffix(".tmp").replace(p)
    return sum(c for _, c in out)
