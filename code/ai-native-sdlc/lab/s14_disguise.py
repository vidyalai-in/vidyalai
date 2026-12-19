"""Part 14, second condition: the same SymPy tasks with the 40 area folders renamed to m01..m40 and the docs removed,
so a model can't use a layout it remembers. Arms: dis_none / dis_map.

Usage: s14_disguise.py build (and validate) | run REPS
"""
import json
import random
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import s14_legacy as s

DIS = s.OUT / "disguised"
RESULTS = s.OUT / "results_disguised.jsonl"
HEAD = s.HARD / "repos-extra/sympy"
AREA = sorted(p.name for p in (s.NEUTRAL / "sympy").iterdir() if p.is_dir() and any(p.rglob("*.py")))
CODE = [f"m{i:02d}" for i in range(1, len(AREA) + 1)]
random.Random(14).shuffle(CODE)
MAP = dict(zip(AREA, CODE))
ALT = "|".join(sorted(AREA, key=len, reverse=True))
DOT = re.compile(rf"\bsympy\.({ALT})\b(?!\()")          # sympy.simplify(...) is the function, not the folder
SLASH = re.compile(rf"\bsympy/({ALT})(?=/|\b)")
REL = re.compile(rf"^(\s*from\s+)(\.+)({ALT})\b", re.M)


def text_map(t):
    return SLASH.sub(lambda m: "sympy/" + MAP[m[1]], DOT.sub(lambda m: "sympy." + MAP[m[1]], t))


def path_map(p):
    parts = p.split("/")
    if parts[0] == "sympy" and len(parts) > 1 and parts[1] in MAP:
        parts[1] = MAP[parts[1]]
    return "/".join(parts)


def rewrite(root):
    """Rewrite every text file under root (a repo tree), then rename the folders."""
    for f in root.rglob("*"):
        if not f.is_file() or f.suffix not in (".py", ".toml", ".cfg", ".in", ".md", ".yml", ".g4", ".lark", ".pyi", ""):
            continue
        try:
            t = f.read_text()
        except UnicodeDecodeError:
            continue
        rel = f.relative_to(root).parts

        def sub(m):
            # `from ..core` names an area only if the dots climb to the sympy folder itself
            return m[1] + m[2] + MAP[m[3]] if rel[0] == "sympy" and len(rel) - 1 - len(m[2]) == 0 else m[0]
        n = REL.sub(sub, text_map(t))
        if rel == ("sympy", "__init__.py"):               # __all__ also lists the folders, one per line
            n = re.sub(rf"^    '({ALT})',$", lambda m: f"    '{MAP[m[1]]}',", n, flags=re.M)
        if n != t:
            f.write_text(n)
    for a, c in MAP.items():
        if (root / "sympy" / a).exists():
            (root / "sympy" / a).rename(root / "sympy" / c)


def build(tid):
    t, d = s.task(tid), DIS / tid
    if d.exists():
        shutil.rmtree(d)
    ign = shutil.ignore_patterns("__pycache__", ".pytest_cache", "doc", "release", "banner.svg")
    shutil.copytree(s.tdir(tid) / "base", d / "base", ignore=ign)
    shutil.copytree(s.tdir(tid) / "hidden", d / "hidden", ignore=ign)
    for f in t["src_files"]:                              # the real fix, to validate the disguised task
        (d / "gold" / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HEAD / f, d / "gold" / f)
    for k in ("base", "hidden", "gold"):
        rewrite(d / k)
    for k in ("src_files", "test_files", "f2p", "p2p"):
        t[k] = [path_map(x) for x in t[k]]
    t["issue"] = text_map(t["issue"].replace("from sympy.parsing.sympy_parser import parse_expr", "from sympy import parse_expr"))
    (d / "task.json").write_text(json.dumps(t, indent=1))
    res = {}
    for k in ("base", "gold"):
        wd = s.cc_run.WORK_ROOT / "s14src" / f"val-{tid}-{k}"
        shutil.copytree(d / "base", wd)
        if k == "gold":
            shutil.copytree(d / "gold", wd, dirs_exist_ok=True)
        try:
            res[k] = grade(t, wd)
        finally:
            shutil.rmtree(wd)
    leak = [m[0] for m in re.finditer(rf"sympy[./]({ALT})\b(?!\()", t["issue"])]
    ok = not res["base"]["f2p_pass"] and not res["base"]["p2p_fail"] and res["gold"]["resolved"] and not leak
    print(tid, "OK" if ok else "INVALID", {k: {x: v[x] for x in ("f2p_pass", "f2p_total", "p2p_fail")} for k, v in res.items()}, leak, flush=True)
    return ok


def grade(t, wd):
    hidden = DIS / t["id"] / "hidden"
    for f in hidden.rglob("*"):
        if f.is_file():
            shutil.copy2(f, wd / f.relative_to(hidden))
    res = s.tasklib.run_pytest(t, wd, t["test_files"])
    ok = sum(res.get(x) == "PASSED" for x in t["f2p"])
    bad = [x for x in t["p2p"] if res.get(x) != "PASSED"]
    return dict(resolved=bool(res) and ok == len(t["f2p"]) and not bad, f2p_pass=ok, f2p_total=len(t["f2p"]),
                f2p_fail=[x for x in t["f2p"] if res.get(x) != "PASSED"], p2p_fail=len(bad), graded=bool(res), bad=bad[:5])


def run_one(tid, arm, rep):
    t = json.loads((DIS / tid / "task.json").read_text())
    src = s.cc_run.WORK_ROOT / "s14src" / f"{tid}-{arm}-r{rep}"
    shutil.copytree(DIS / tid / "base", src)
    if arm == "dis_map":
        (src / "CLAUDE.md").write_text((s.OUT / "map_disguised.md").read_text())
    try:
        wd = s.cc_run.new_workdir(tid.replace("sympy-", "dis-"), src)
    finally:
        shutil.rmtree(src)
    g = ["git", "-C", str(wd)]
    subprocess.run(g + ["config", "user.name", "lab"])
    subprocess.run(g + ["config", "user.email", "lab@example.invalid"])
    try:
        r = s.cc_run.run(s.PROMPT.format(repo="sympy", issue=t["issue"]), wd, s.PART, arm, model=s.MODEL, task=tid,
                         rep=rep, env_extra=s.env(wd), timeout=1200)
        s.check(r)
        subprocess.run(g + ["add", "-A", "-N"], capture_output=True)
        base = subprocess.run(g + ["rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True).stdout.split()[0]
        r["diff"] = subprocess.run(g + ["diff", base], capture_output=True, text=True).stdout[:40000]
        r["grade"] = grade(t, wd)
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    r.pop("model_usage", None)
    with s._lock, open(RESULTS, "a") as f:
        f.write(json.dumps(r) + "\n")
    print(f"{tid:34s} {arm:8s} r{rep} {r['grade']['resolved']} f2p={r['grade']['f2p_pass']}/{r['grade']['f2p_total']} "
          f"p2p_fail={r['grade']['p2p_fail']} turns={r['num_turns']} ${s.cc_run.cost_of(r):.4f} {r['wall_s']}s {r['subtype']}", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "run":
        done = {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())} if RESULTS.exists() else set()
        jobs = []
        for rep in range(int(sys.argv[2])):
            block = [(t, a, rep) for t in s.TASKS for a in ("dis_none", "dis_map") if (t, a, rep) not in done]
            random.Random(140 + rep).shuffle(block)
            jobs += block
        print(len(jobs), "runs", flush=True)
        s.pool(jobs, run_one)
    if sys.argv[1] == "build":
        (s.OUT / "disguise_map.json").write_text(json.dumps(MAP, indent=0))
        with ThreadPoolExecutor(1) as ex:
            oks = list(ex.map(build, s.TASKS))
        n = s.OUT / "neutral_disguised"
        if n.exists():
            shutil.rmtree(n)
        shutil.copytree(s.NEUTRAL, n, ignore=shutil.ignore_patterns("__pycache__", "doc", "release", "banner.svg"))
        rewrite(n)
        (s.OUT / "map_disguised.md").write_text(s.make_map(n))
        print(sum(oks), "of", len(oks), "valid")
