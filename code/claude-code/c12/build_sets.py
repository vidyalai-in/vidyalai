"""Part 12 (c12): build two 4-task composite repos for the parallel-work demo, and verify them.

Each set takes 4 tasks from ONE library that share the same upstream commit (`head`). Each task's own base
is head with one real fix undone (and that fix's tests removed). The composite base is head with all 4
fixes undone at once: for each task, every file that differs between head and the task's base is taken
import os
from the base, 3-way merged (git merge-file) when an earlier task already changed the same file.

  long  : 4 sqlglot tasks from the hard set (hard/tasks), lean user-style issues; 2 of them touch parser.py
  short : 4 sqlparse tasks from Agentic AI Part 8 (a08/tasks), detailed issues; 2 touch grouping.py

Verification, per set (all with each set's own grader, tasklib.grade):
  1. at the composite base, every task is unresolved (its fail-to-pass tests fail);
  2. composite + only task i's files from head: task i resolves, except for pass-to-pass tests that need
     another task's fix; those are listed and dropped from task i's pass-to-pass list for this set;
  3. head (all 4 fixes): every task resolves with the reduced lists.

Usage: python build_sets.py
Writes c12/sets/<set>/base/ and c12/sets/<set>/tasks.json (task dicts with p2p reduced, `p2p_dropped`).
"""

import filecmp
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

C12 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c12"))
SCR = Path(os.path.expanduser("~/.cache/vidyalai-scratch"))
SETS = {
    "long": dict(root=SCR / "hard", repo="sqlglot", tasklib=SCR / "hard/scripts",
                 ids=["sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc",
                      "sqlglot-snowflake-show-semantic", "sqlglot-tsql-extract-dow-doy"]),
    "short": dict(root=SCR / "a08", repo="sqlparse", tasklib=SCR / "a08/scripts",
                  ids=["sqlparse-ctas-as", "sqlparse-typed-literal", "sqlparse-real-name", "sqlparse-strip-ws"]),
}
SKIP = {"__pycache__", ".ruff_cache", ".pytest_cache"}
DROP_TOP = {"AGENTS.md", "CLAUDE.md"}   # the task bases have no agent-instruction files; keep it that way


def files(d):
    return {p.relative_to(d) for p in d.rglob("*") if p.is_file() and not (set(p.relative_to(d).parts) & SKIP)}


def export_head(repo_dir, sha, dst):
    dst.mkdir(parents=True)
    p = subprocess.run(["git", "-C", str(repo_dir), "archive", sha], capture_output=True, check=True)
    subprocess.run(["tar", "-x", "-C", str(dst)], input=p.stdout, check=True)
    for n in DROP_TOP:
        (dst / n).unlink(missing_ok=True)


def overlay(comp, head, base, rels):
    """Bring base's version of each rel into comp; 3-way merge if comp already differs from head."""
    for rel in rels:
        c, h, b = comp / rel, head / rel, base / rel
        if filecmp.cmp(c, h, shallow=False):
            shutil.copy2(b, c)
        else:
            r = subprocess.run(["git", "merge-file", "-p", str(c), str(h), str(b)], capture_output=True)
            if r.returncode != 0:
                raise RuntimeError(f"conflict merging {rel}")
            c.write_bytes(r.stdout)


def changed(head, base):
    hf, bf = files(head), files(base)
    extra = (hf ^ bf)
    assert not extra, f"file sets differ: {sorted(map(str, extra))[:10]}"
    return sorted(r for r in hf if not filecmp.cmp(head / r, base / r, shallow=False))


def build(name, cfg):
    sys.path.insert(0, str(cfg["tasklib"]))
    import importlib
    tasklib = importlib.import_module("tasklib")
    importlib.reload(tasklib)
    tasks = [json.loads((cfg["root"] / "tasks" / i / "task.json").read_text()) for i in cfg["ids"]]
    heads = {t["head"] for t in tasks}
    assert len(heads) == 1, heads
    out = C12 / "sets" / name
    shutil.rmtree(out, ignore_errors=True)
    tmp = Path(tempfile.mkdtemp(prefix=f"c12-{name}-", dir=C12 / "tmp"))
    head = tmp / "head"
    export_head(cfg["root"] / "repos" / cfg["repo"], heads.pop(), head)
    comp = out / "base"
    shutil.copytree(head, comp)
    ch = {}
    for t in tasks:
        base = cfg["root"] / "tasks" / t["id"] / "base"
        ch[t["id"]] = changed(head, base)
        overlay(comp, head, base, ch[t["id"]])
    report = {"set": name, "repo": cfg["repo"], "head": tasks[0]["head"], "changed_files": {k: list(map(str, v)) for k, v in ch.items()}}

    def grade_in(tree, t):
        d = Path(tempfile.mkdtemp(dir=tmp))
        shutil.rmtree(d)
        shutil.copytree(tree, d)
        g = tasklib.grade(t, d)
        res = tasklib.run_pytest(t, d, t["test_files"])
        shutil.rmtree(d)
        return g, res

    # 1. composite base: all unresolved
    report["at_base"] = {t["id"]: grade_in(comp, t)[0] for t in tasks}
    # 2. composite + one fix
    out_tasks = []
    for t in tasks:
        one = tmp / f"one-{t['id']}"
        shutil.copytree(comp, one)
        for rel in ch[t["id"]]:
            # put head's version back for this task's files, keeping the other tasks' changes (3-way)
            r = subprocess.run(["git", "merge-file", "-p", str(one / rel), str(cfg["root"] / "tasks" / t["id"] / "base" / rel),
                                str(head / rel)], capture_output=True)
            if r.returncode != 0:
                raise RuntimeError(f"conflict restoring {rel}")
            (one / rel).write_bytes(r.stdout)
        g, res = grade_in(one, t)
        f2p_ok = all(res.get(x) == "PASSED" for x in t["f2p"])
        dropped = [x for x in t["p2p"] if res.get(x) != "PASSED"]
        t2 = dict(t, p2p=[x for x in t["p2p"] if x not in dropped], p2p_dropped=dropped, set=name)
        report.setdefault("one_fix", {})[t["id"]] = dict(f2p_all_pass=f2p_ok, p2p_dropped=len(dropped), p2p_kept=len(t2["p2p"]))
        assert f2p_ok, (t["id"], g)
        out_tasks.append(t2)
    # 3. head: all resolved with the reduced lists
    report["at_head"] = {t["id"]: grade_in(head, t)[0] for t in out_tasks}
    report["ok"] = (all(not g["resolved"] and g["f2p_pass"] == 0 for g in report["at_base"].values())
                    and all(g["resolved"] for g in report["at_head"].values()))
    (out / "tasks.json").write_text(json.dumps(out_tasks, indent=1))
    (out / "verify.json").write_text(json.dumps(report, indent=1))
    shutil.rmtree(tmp)
    sys.path.remove(str(cfg["tasklib"]))
    del sys.modules["tasklib"]
    return report


if __name__ == "__main__":
    (C12 / "tmp").mkdir(exist_ok=True)
    for n in (sys.argv[1:] or SETS):
        r = build(n, SETS[n])
        print(json.dumps({k: r[k] for k in ("set", "changed_files", "at_base", "one_fix", "at_head", "ok")}, indent=1))
