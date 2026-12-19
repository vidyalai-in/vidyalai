"""Part 7, demo 1: put small faults into the lines each agent changed and see which tests notice.

    python s07_mutation.py [--only substring] [--workers 4] [--cap 60]

Reads a frozen copy of the patches (s07/patches/<part>/), never the other parts' folders. For every patch it builds three
trees: the agent's code with the tests the agent left, the agent's code with the app's original tests and the hidden
tests, and the original code with the agent's tests (do the new tests fail without the change?). Runs in a
network-free sandbox. One JSON line per patch in s07/mutation.jsonl; a patch already there is skipped.
"""
import argparse
import ast
import json
import os
import random
import shutil
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run
from s07_mutants import changed_lines, mutants

OUT = L.SDLC / "s07"
PATCHES = OUT / "patches"
LOCK = threading.Lock()


def build(part, name, into):
    shutil.copytree(L.APP, into, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    subprocess.run(["git", "init", "-q"], cwd=into, check=True)
    subprocess.run(["git", "apply", "--whitespace=nowarn", "--exclude=changes/*", "-"], cwd=into, check=True, text=True,
                   input=(PATCHES / part / name).read_text())
    shutil.rmtree(into / ".git")


def executable(source):
    """Lines that hold code, as a coverage tool counts them, without docstrings."""
    out, todo = set(), [compile(source, "x", "exec")]
    while todo:
        code = todo.pop()
        out.update(n for _, _, n in code.co_lines() if n)
        todo += [c for c in code.co_consts if hasattr(c, "co_lines")]
    docs = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and ast.get_docstring(node):
            docs.update(range(node.body[0].lineno, node.body[0].end_lineno + 1))
    return {n for n in out if n not in docs}


def box(d, job, out, timeout):
    venv = cc_run.VENV
    cmd = ["nice", "-n", "19", "bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
           "--symlink", "usr/bin", "/bin", "--ro-bind", "/etc", "/etc", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
           "--ro-bind", str(venv), str(venv), "--bind", str(d), "/work", "--ro-bind", str(Path(__file__).parent / "s07_worker.py"),
           "/worker.py", "--chdir", "/work", "--unshare-all", "--die-with-parent", "--clearenv", "--setenv", "PATH", "/usr/bin",
           "--setenv", "PYTHONDONTWRITEBYTECODE", "1", "--setenv", "HOME", "/tmp",
           str(venv / "bin/python"), "/worker.py", job, out]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def one(part, name, cap):
    top = Path(tempfile.mkdtemp(prefix="s07-mut-"))
    try:
        build(part, name, top / "agent")
        app = top / "hidden"
        shutil.copytree(top / "agent", app)
        shutil.rmtree(app / "tests")
        shutil.copytree(L.APP / "tests", app / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        with open(app / "tests/conftest.py", "a") as f:
            f.write(L.ANY_2XX)
        shutil.copy(L.APP / "pyproject.toml", app / "pyproject.toml")
        cr = name.split("-")[1]
        shutil.copy(L.CRS / cr / "test_hidden.py", app / "tests/test_hidden.py")
        shutil.copytree(top / "agent", top / "without")
        shutil.rmtree(top / "without/lendline")
        shutil.copytree(L.APP / "lendline", top / "without/lendline", ignore=shutil.ignore_patterns("__pycache__"))

        found, lines = [], {}
        for p in sorted((top / "agent/lendline").rglob("*.py")):
            rel = str(p.relative_to(top / "agent"))
            old = L.APP / rel
            new = p.read_text()
            touched = changed_lines(old.read_text() if old.exists() else "", new)
            lines[rel] = sorted(touched & executable(new))
            found += [(rel, m) for m in mutants(new, touched)]
        total = len(found)
        order = sorted(random.Random(f"s07/{part}/{name}").sample(range(total), min(cap, total)))
        picked = [(i, *found[i]) for i in order]
        job = dict(suites=dict(agent=["/work/agent", ["tests"]], hidden=["/work/hidden", ["tests/test_hidden.py"]],
                               original=["/work/hidden", ["tests", "--ignore=tests/test_hidden.py"]],
                               without=["/work/without", ["tests"]]),
                   mutate=["agent", "hidden", "original"],
                   mutants=[dict(id=i, path=rel, source=m.source) for i, rel, m in picked])
        (top / "job.json").write_text(json.dumps(job))
        p = box(top, "/work/job.json", "/work/out.json", 3600)
        if not (top / "out.json").exists():
            raise RuntimeError(f"{part}/{name}: {p.stdout[-500:]} {p.stderr[-1500:]}")
        out = json.loads((top / "out.json").read_text())
        by = {m["id"]: m for m in out["mutants"]}
        rec = dict(part=part, patch=name, total_mutants=total, lines=lines, suites=out["suites"],
                   mutants=[dict(op=m.op, path=rel, line=m.line, before=m.before[:160], after=m.after[:160], **by[i]) for i, rel, m in picked])
        with LOCK, open(OUT / "mutation.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        n = len(picked)
        print(f"{part}/{name}: {n} of {total} faults, noticed by agent tests {sum(m['agent']['noticed'] for m in rec['mutants'])}, "
              f"hidden {sum(m['hidden']['noticed'] for m in rec['mutants'])}, original {sum(m['original']['noticed'] for m in rec['mutants'])}; "
              f"agent suite {out['suites']['agent']['s']}s bad {len(out['suites']['agent']['bad'])}", flush=True)
    finally:
        shutil.rmtree(top)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--cap", type=int, default=60)
    a = ap.parse_args()
    f = OUT / "mutation.jsonl"
    seen = {(r["part"], r["patch"]) for r in map(json.loads, f.read_text().splitlines())} if f.exists() else set()
    jobs = [(p.parent.name, p.name) for p in sorted(PATCHES.glob("*/*.diff"))
            if a.only in f"{p.parent.name}/{p.name}" and (p.parent.name, p.name) not in seen]
    jobs.sort(key=lambda j: (j[1][-4:], j[1]))                  # a stop halfway leaves whole repeats
    with ThreadPoolExecutor(a.workers) as ex:
        for r in [ex.submit(one, *j, a.cap) for j in jobs]:
            r.result()
