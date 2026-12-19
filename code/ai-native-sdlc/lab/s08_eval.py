"""Part 8: run one eval case under one agent setup, grade it with hidden checks, append a record.

usage: s08_eval.py base                       grade the untouched app (every case should fail)
       s08_eval.py run <plan.json>            plan = [[config, case, rep], ...]; 2 at a time, resumes
"""
import json
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import yaml
import sdlc_lab as L
from sdlc_lab import cc_run

S = L.SDLC / "s08"
MODEL = "claude-haiku-5-5"
CASES = {c["name"]: c for c in (yaml.safe_load(p.read_text()) for p in sorted((S / "evals/cases").glob("*.yaml")))}
OUT, LOCK = S / "results.jsonl", Lock()


def workdir(config, case):
    src = Path(tempfile.mkdtemp(prefix="s08-src-"))
    try:
        shutil.copytree(S / "app", src / "app", ignore=shutil.ignore_patterns("__pycache__"))
        if config:
            shutil.copytree(S / "configs" / config, src / "app", dirs_exist_ok=True)
        return cc_run.new_workdir(f"s08-{case}", src / "app")
    finally:
        shutil.rmtree(src)


def grade(case, wd):
    g = Path(tempfile.mkdtemp(prefix="s08-grade-"))
    try:
        d = g / "w"
        shutil.copytree(wd, d, ignore=shutil.ignore_patterns(".git", "__pycache__", ".claude"))
        suite, _ = L.pytest_boxed(d, ["tests"])                 # the suite as the agent left it
        shutil.rmtree(d / "tests")
        shutil.copytree(L.APP / "tests", d / "tests", ignore=shutil.ignore_patterns("__pycache__"))
        name = f"test_{case.replace('-', '_')}.py"
        shutil.copy(S / "evals/checks" / name, d / "tests/test_hidden.py")
        hidden, tail = L.pytest_boxed(d, ["tests/test_hidden.py"])
    finally:
        shutil.rmtree(g)
    checks = {k.split("::test_")[1]: v for k, v in hidden.items() if "::test_" in k}
    checks["suite_passes"] = len(suite) >= 24 and all(suite.values())
    return dict(checks=checks, passed=bool(hidden) and all(checks.values()), n_suite=len(suite),
                suite_failed=[k for k, v in suite.items() if not v], tail="" if hidden else tail)


def trace(path):
    """Did the run load the skill, and which test commands did it run?"""
    skill, read_skill, cmds = False, False, []
    for line in Path(path).read_text().splitlines():
        e = json.loads(line)
        if e.get("type") != "assistant":
            continue
        for b in e["message"].get("content", []):
            if isinstance(b, dict) and b.get("type") == "tool_use":
                i = b.get("input") or {}
                skill |= b["name"] == "Skill" and "lendline-policies" in json.dumps(i)
                read_skill |= b["name"] != "Skill" and "lendline-policies" in json.dumps(i)
                if b["name"] == "Bash" and "pytest" in i.get("command", ""):
                    cmds.append(i["command"])
    return dict(skill=skill, read_skill_file=read_skill, pytest_cmds=cmds)


def done():
    return {(r["config"], r["case"], r["rep"]) for r in records() if not r["is_error"]}


def records():
    return [json.loads(l) for l in OUT.read_text().splitlines()] if OUT.exists() else []


def go(job):
    config, case, rep = job
    if (config, case, rep) in done():
        return
    wd = workdir(config, case)
    try:
        rec = cc_run.run(CASES[case]["prompt"], wd, part="s08", arm=config, task=case, rep=rep, model=MODEL, timeout=900)
        (S / "patches").mkdir(exist_ok=True)
        (S / "patches" / f"{config}-{case}-r{rep}.diff").write_text(L.patch(wd))
        keys = ("cc_version is_error subtype num_turns wall_s run_cost_usd input_tokens output_tokens cache_read "
                "cache_write sandbox_enabled sandbox_warning").split()
        r = dict(config=config, case=case, rep=rep, **{k: rec.get(k) for k in keys}, **trace(rec["transcript"]),
                 **grade(case, wd), transcript=Path(rec["transcript"]).name, answer=rec["result_text"][:1500])
    finally:
        shutil.rmtree(wd)
    with LOCK, open(OUT, "a") as f:
        f.write(json.dumps(r) + "\n")
    bad = [k for k, v in r["checks"].items() if not v]
    print(config, case, rep, "PASS" if r["passed"] else f"FAIL {bad}", "skill" if r["skill"] else "-", r["num_turns"],
          f"{r['wall_s']:.0f}s ${r['run_cost_usd'] or 0:.4f}", "ERR" if r["is_error"] else "",
          "" if r["sandbox_enabled"] else "NO SANDBOX", r["tail"][-300:], flush=True)
    if not r["sandbox_enabled"] or r["is_error"]:
        raise SystemExit("stopping: sandbox off or run error")


if __name__ == "__main__":
    if sys.argv[1] == "base":
        for c in CASES:
            wd = workdir(None, c)
            g = grade(c, wd)
            shutil.rmtree(wd)
            print(c, "passed" if g["passed"] else "fails", {k: v for k, v in g["checks"].items()}, g["tail"][-400:])
    else:
        jobs = [tuple(j) for j in json.loads(Path(sys.argv[2]).read_text())]
        with ThreadPoolExecutor(2) as ex:
            for f in [ex.submit(go, j) for j in jobs]:
                f.result()
