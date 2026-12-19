"""Part 14: does a repo map or per-area notes help an agent in a large, old codebase (SymPy)?

Arms: none (no instruction file) / map (one-page generated CLAUDE.md) / area (map + a CLAUDE.md per area).
Usage: s14_legacy.py prep | probe | areas | pilot | run REPS | summary
Tasks come from the Coding Agents in Practice hard set (hard/tasks*, see hard/CHANGES.md), issue text
unchanged except that the line naming the test files to run is removed.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.home() / ".cache/vidyalai-scratch"
sys.path.insert(0, str(ROOT / "cc/lab"))
sys.path.insert(0, str(ROOT / "hard/scripts"))
import cc_run  # noqa: E402
import tasklib  # noqa: E402

HARD, OUT, LAB = ROOT / "hard", ROOT / "sdlc/s14", ROOT / "sdlc/lab"
VENV = cc_run.WORK_ROOT / "venv-s14"
PART, MODEL = "s14", "claude-haiku-5-5"
NEUTRAL, AREAS = OUT / "neutral", OUT / "areas"
RESULTS = OUT / "results.jsonl"
ARMS = ["none", "map", "area"]
TASKS = ["sympy-" + t for t in (
    "cse-bound-scopes", "mod-float-args", "rsolve-hyper-divisors", "algebraic-conjugate",
    "imageset-critical-points", "smtlib-equality-sorts", "sympify-literal-fractions", "triangle-radii-polydist")]
HINT = re.compile(r"\n*\(The full (?:SymPy )?test suite takes hours; `pytest [^`]*` covers this area\.\)\s*")
PROMPT = """A user has filed the issue below against this repository ({repo}). Find the cause in the \
library's source code and fix it there, with the smallest change that resolves the issue without breaking \
other behaviour. Hidden tests will check your fix, and any changes you make to existing test files are \
discarded before they run. Do not ask questions: nobody will answer. When you are done, reply with a two- \
or three-sentence summary of the cause and the fix. pytest is installed.

<issue>
{issue}
</issue>"""
AREA_PROMPT = """You are preparing this repository for other coding agents. Write `sympy/{area}/CLAUDE.md`, a notes \
file an agent will see when it opens a file in that folder. Study the folder first. At most 40 lines, plain \
Markdown. Include: what the folder is for (one line); the main modules, one line each, with what they hold; for \
each main module, the test file that covers it and the exact pytest command, with the time it took if you ran \
it (never run the whole suite); and conventions and traps a newcomer would get wrong, only ones you can point \
to in the code. Describe what the code does, not bugs you suspect. Change no other file. Nobody will answer \
questions."""
_lock = threading.Lock()


def tdir(tid):
    return next(p for p in (HARD / "tasks" / tid, HARD / "tasks_unused" / tid) if p.exists())


def task(tid):
    t = json.loads((tdir(tid) / "task.json").read_text())
    t["issue"] = HINT.sub("\n", t["issue"]).strip()
    return t


def env(wd):
    return {"PATH": f"{VENV}/bin:" + os.environ.get("PATH", "/usr/bin:/bin"), "VIRTUAL_ENV": str(VENV),
            "PYTHONPATH": str(wd), "PYTHONDONTWRITEBYTECODE": "1"}


def make_map(wd):
    return subprocess.run([sys.executable, str(LAB / "s14_repo_map.py"), "sympy"], cwd=wd, check=True,
                          capture_output=True, text=True).stdout


def prep():
    """The tree the notes are written from: one task's base with every other task's fix undone too."""
    if NEUTRAL.exists():
        shutil.rmtree(NEUTRAL)
    ign = shutil.ignore_patterns("__pycache__", ".pytest_cache")
    shutil.copytree(tdir(TASKS[0]) / "base", NEUTRAL, ignore=ign)
    for tid in TASKS[1:]:
        t = task(tid)
        for f in t["src_files"] + t["test_files"]:
            shutil.copy2(tdir(tid) / "base" / f, NEUTRAL / f)
    (OUT / "map.md").write_text(make_map(NEUTRAL))
    print((OUT / "map.md").read_text()[:600])


def areas_to_write():
    """Every area with at least 5,000 source lines, from the generated map (a rule, not a choice by task)."""
    rows = re.findall(r"^\| `(\w+)/` \| ([\d,]+) \|", (OUT / "map.md").read_text(), re.M)
    return [a for a, n in rows if int(n.replace(",", "")) >= 5000]


def workdir(tid, arm, name=None):
    src = cc_run.WORK_ROOT / "s14src" / f"{tid}-{arm}-{time.time_ns()}"
    shutil.copytree(tdir(tid) / "base" if tid else NEUTRAL, src,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    if arm in ("map", "area"):
        (src / "CLAUDE.md").write_text((OUT / "map.md").read_text())
    if arm == "area":
        for f in AREAS.glob("*.md"):
            (src / "sympy" / f.stem / "CLAUDE.md").write_text(f.read_text())
    try:
        wd = cc_run.new_workdir(name or tid, src)
    finally:
        shutil.rmtree(src)
    subprocess.run(["git", "-C", str(wd), "config", "user.name", "lab"])
    subprocess.run(["git", "-C", str(wd), "config", "user.email", "lab@example.invalid"])
    return wd


def check(r):
    if r.get("sandbox_enabled") is not True or r.get("sandbox_warning"):
        raise RuntimeError("sandbox is off")


def write_area(area):
    dst = AREAS / f"{area}.md"
    if dst.exists():
        return
    wd = workdir(None, "map", f"s14-area-{area}")
    try:
        r = cc_run.run(AREA_PROMPT.format(area=area), wd, PART, "write-area", task=area, env_extra=env(wd), timeout=900)
        check(r)
        f = wd / "sympy" / area / "CLAUDE.md"
        if f.exists():
            AREAS.mkdir(exist_ok=True)
            dst.write_text(f.read_text())
        print(area, f.exists(), len(f.read_text().splitlines()) if f.exists() else 0, r["num_turns"],
              round(cc_run.cost_of(r), 4), r["wall_s"], flush=True)
    finally:
        shutil.rmtree(wd, ignore_errors=True)


def grade(t, wd):
    hidden = tdir(t["id"]) / "hidden"
    for f in hidden.rglob("*"):
        if f.is_file():
            (wd / f.relative_to(hidden)).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, wd / f.relative_to(hidden))
    res = tasklib.run_pytest(t, wd, t["test_files"])
    ok = sum(res.get(x) == "PASSED" for x in t["f2p"])
    bad = [x for x in t["p2p"] if res.get(x) != "PASSED"]
    return dict(resolved=bool(res) and ok == len(t["f2p"]) and not bad, f2p_pass=ok, f2p_total=len(t["f2p"]),
                f2p_fail=[x for x in t["f2p"] if res.get(x) != "PASSED"], p2p_fail=len(bad), graded=bool(res))


def run_one(tid, arm, rep):
    t = task(tid)
    wd = workdir(tid, arm)
    try:
        dbg = wd.parent / f"{wd.name}.debug"
        r = cc_run.run(PROMPT.format(repo="sympy", issue=t["issue"]), wd, PART, arm, model=MODEL, task=tid, rep=rep,
                       env_extra=env(wd), timeout=1200, extra_args=["--debug-file", str(dbg)])
        check(r)
        if dbg.exists():
            txt = dbg.read_text(errors="replace")
            r["md_log"] = [x[:300] for x in txt.splitlines() if "CLAUDE.md" in x][:40]
            dbg.unlink()
        g = ["git", "-C", str(wd)]
        subprocess.run(g + ["add", "-A", "-N"], capture_output=True)
        base = subprocess.run(g + ["rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.split()[0]
        r["diff"] = subprocess.run(g + ["diff", base], capture_output=True, text=True).stdout[:40000]
        r["grade"] = grade(t, wd)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    r["workdir"] = str(wd)
    r.pop("model_usage", None)
    with _lock, open(RESULTS, "a") as f:
        f.write(json.dumps(r) + "\n")
    print(f"{tid:34s} {arm:5s} r{rep} {r['grade']['resolved']} f2p={r['grade']['f2p_pass']}/{r['grade']['f2p_total']} "
          f"p2p_fail={r['grade']['p2p_fail']} turns={r['num_turns']} ${cc_run.cost_of(r):.4f} {r['wall_s']}s {r['subtype']}",
          flush=True)
    return r


def pool(jobs, fn, workers=2):
    stop = threading.Event()

    def one(a):
        if stop.is_set():
            return
        try:
            fn(*a)
        except Exception as e:
            print("ERROR", a, repr(e)[:300], flush=True)
            if "cap" in str(e) or "sandbox" in str(e):
                stop.set()
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "prep":
        prep()
        print(areas_to_write())
    elif cmd == "areas":
        pool([(a,) for a in areas_to_write()], write_area)
    elif cmd == "run":
        done = {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())} \
            if RESULTS.exists() else set()
        import random
        jobs = []
        for rep in range(int(sys.argv[2])):                 # every arm of a rep before the next rep
            block = [(t, a, rep) for t in TASKS for a in ARMS if (t, a, rep) not in done]
            random.Random(14 + rep).shuffle(block)
            jobs += block
        print(len(jobs), "runs", flush=True)
        pool(jobs, run_one)
