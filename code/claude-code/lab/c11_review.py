"""Part 11 (c11) lab: a headless Claude Code reviewer on 20 real pull requests, 13 with a planted bug.

Each "pull request" is a real upstream fix (source and its own tests) from the Agentic AI Part 8 set
or the series' harder set, applied on top of the task's base as one commit on branch `pr` over
`main`. In 13 of them one line inside the fix was changed to plant a bug (c11_plants.PLANTS).

Arms (Claude Code 2.1.346, `claude -p`, subscription login, sandbox on, isolated config):
  plain    reviewer prompt + the diff; tools Read, Grep, Glob only (read-only); --json-schema findings
  tests    same, plus Bash (inside the sandbox, no network) and "you may run the PR's test files"
  skill    the bundled /code-review skill at a fixed level, findings returned through --json-schema

Every run goes through cc_run.run(). Work dirs are deleted by exact path after each run.
"""

import os
import json
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))
import cc_run  # noqa: E402
import hard_tasks  # noqa: E402
from c11_plants import CLEAN, PLANTS, TITLES  # noqa: E402

PART = "c11"
ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch"))
OUT = ROOT / "c11"
PRS = OUT / "prs"
RESULTS = OUT / "results.jsonl"
WORKDIRS = OUT / "workdirs.txt"      # every work dir this part created, deleted by exact path

SCHEMA = {
    "type": "object",
    "properties": {"findings": {"type": "array", "items": {
        "type": "object",
        "properties": {"file": {"type": "string"}, "line": {"type": "integer"},
                       "severity": {"type": "string", "enum": ["high", "medium", "low"]},
                       "description": {"type": "string"}},
        "required": ["file", "line", "severity", "description"]}}},
    "required": ["findings"],
}

PROMPT = """You are reviewing a pull request in this repository. The PR branch is checked out, \
and its changes against `main` are shown below.

PR title: {title}

Find bugs that this change introduces or leaves in the code it touches: problems that would make \
the code behave incorrectly. Report only real correctness problems, not style or naming. Read the \
surrounding code where you need it. Do not modify any files.{tests}

Return every finding with the file path, the line number in the new version of the file, a \
severity (high, medium or low) and a one- or two-sentence description. If you find no bugs, return \
an empty list.

<diff>
{diff}
</diff>"""

TESTS_LINE = ("\n\nYou may run this PR's tests and short Python snippets to check behaviour. The "
              "environment is set up; run the tests with `python -m pytest -q {files}` (only these "
              "files). There is no network access.")

SKILL_PROMPT = ("/code-review {level} main...HEAD")


def tasks():
    return sorted(list(PLANTS) + CLEAN)


def meta(tid):
    m = json.loads((PRS / tid / "meta.json").read_text())
    m["title"] = TITLES.get(tid, m["title"].replace(" [CODEX]", ""))
    return m


def _git(wd, *args, check=True):
    return subprocess.run(["git", "-C", str(wd), *args], capture_output=True, text=True, check=check).stdout


def planted_text(tid):
    p = PLANTS[tid]
    gold = (PRS / tid / "gold" / p["file"]).read_text()
    assert gold.count(p["old"]) == 1, (tid, gold.count(p["old"]))
    return gold.replace(p["old"], p["new"])


def truth(tid):
    """Ground truth for a planted PR: file, 1-based line range of the planted code in the new file,
    the enclosing function's range (from the AST), class and rubric."""
    if tid not in PLANTS:
        return None
    p = PLANTS[tid]
    text = planted_text(tid)
    start = text.index(p["new"])
    l0 = text[:start].count("\n") + 1
    l1 = l0 + p["new"].rstrip("\n").count("\n")
    if "anchor" in p:   # a deleted line: the range is the two lines it sat between
        start = text.index("    wrapper.cache_clear", text.index(p["anchor"]))
        l1 = text[:start].count("\n") + 1
        l0 = l1 - 1
    func = None
    if p["file"].endswith(".py"):
        import ast
        best = None
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.lineno <= l0 <= node.end_lineno:
                if "anchor" in p and f"def {node.name}(" not in p["anchor"]:
                    continue
                if best is None or node.lineno > best.lineno:
                    best = node
        if best:
            func = [best.lineno, best.end_lineno, best.name]
    return dict(file=p["file"], lines=[l0, l1], func=func, cls=p["cls"], desc=p["desc"])


def build(tid, variant, name=None):
    """A work dir with branch main = task base and branch pr = the fix (+ plant), checked out on pr."""
    m = meta(tid)
    src = ROOT / m["set"] / "tasks" / tid / "base"
    wd = cc_run.new_workdir(name or f"c11-{tid}-{variant}", src, git_commit=False)
    with open(WORKDIRS, "a") as f:
        f.write(str(wd) + "\n")
    _git(wd, "init", "-q")
    _git(wd, "config", "user.name", "lab")
    _git(wd, "config", "user.email", "lab@example.invalid")
    _git(wd, "add", "-A")
    _git(wd, "commit", "-qm", "base")
    _git(wd, "branch", "-M", "main")
    _git(wd, "checkout", "-qb", "pr")
    gold = PRS / tid / "gold"
    for f in gold.rglob("*"):
        if f.is_file():
            dst = wd / f.relative_to(gold)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
    if variant == "planted":
        (wd / PLANTS[tid]["file"]).write_text(planted_text(tid))
    _git(wd, "add", "-A")
    _git(wd, "commit", "-qm", m["title"])
    return wd


def pr_diff(wd):
    return _git(wd, "diff", "main...HEAD")


def remove(wd):
    """Delete one work dir this part created, by its exact path."""
    wd = Path(wd)
    listed = set(WORKDIRS.read_text().split()) if WORKDIRS.exists() else set()
    assert str(wd) in listed and str(wd).startswith(str(cc_run.WORK_ROOT / "runs") + "/c11-"), wd
    shutil.rmtree(wd, ignore_errors=True)


def settings(bash=False):
    s = {"env": {"C11_RUN_ID": uuid.uuid4().hex[:12]}}
    if bash:
        s["permissions"] = {"allow": ["Bash"]}
    return s


def structured(transcript):
    """The structured_output of the last result event, else None."""
    out = None
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "result":
            out = e.get("structured_output")
    return out


SEV = {"important": "high", "nit": "low", "pre-existing": "low"}


def reported_findings(transcript):
    """Findings the /code-review skill reported through its ReportFindings tool (last call wins)."""
    found = None
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "ReportFindings":
                    found = [dict(file=f.get("file"), line=f.get("line"),
                                  severity=SEV.get(str(f.get("severity", "")).lower(), "medium"),
                                  raw_severity=f.get("severity"), verdict=f.get("verdict"),
                                  description=" ".join(x for x in (f.get("summary"), f.get("failure_scenario")) if x))
                             for f in (b.get("input") or {}).get("findings", [])]
    return found


def bash_commands(transcript):
    cmds = []
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash":
                    cmds.append(b.get("input", {}).get("command", ""))
    return cmds


def review(tid, arm, rep=0, model="claude-haiku-5-5", level="low", save_row=True):
    variant = "planted" if tid in PLANTS else "clean"
    wd = build(tid, variant)
    m = meta(tid)
    diff = pr_diff(wd)
    kw = dict(part=PART, arm=f"{arm}-{model.split('-')[1]}", model=model, task=tid, rep=rep,
              extra_args=["--json-schema", json.dumps(SCHEMA)], env_extra=hard_tasks.dev_env(wd))
    if arm == "plain":
        prompt = PROMPT.format(title=m["title"], tests="", diff=diff)
        kw.update(permission_mode="dontAsk", settings=settings(False))
        kw["extra_args"] += ["--tools", "Read,Grep,Glob"]
    elif arm == "tests":
        files = " ".join(m["test_files"])
        prompt = PROMPT.format(title=m["title"], tests=TESTS_LINE.format(files=files), diff=diff)
        kw.update(permission_mode="dontAsk", settings=settings(True))
        kw["extra_args"] += ["--tools", "Read,Grep,Glob,Bash"]
    elif arm == "skill":
        prompt = SKILL_PROMPT.format(level=level)
        kw.update(permission_mode="dontAsk", settings=settings(True))
        kw["extra_args"] += ["--disallowedTools", "Edit,Write,NotebookEdit"]
        kw["arm"] = f"skill{level}-{model.split('-')[1]}"
    else:
        raise ValueError(arm)
    rec = cc_run.run(prompt, wd, **kw)
    if rec.get("sandbox_enabled") is not True or rec.get("sandbox_warning"):
        raise RuntimeError(f"sandbox not enabled: {rec.get('sandbox_enabled')} {rec.get('sandbox_warning')}")
    so = structured(rec["transcript"]) if rec.get("transcript") else None
    rf = reported_findings(rec["transcript"]) if rec.get("transcript") else None
    if so is None and rf is not None:
        so = {"findings": rf, "_via": "ReportFindings"}
    status = _git(wd, "status", "--porcelain")
    row = dict(task=tid, variant=variant, arm=rec["arm"], rep=rep, model=model,
               findings=(so or {}).get("findings"), has_structured=so is not None, via=(so or {}).get("_via", "structured_output"),
               truth=truth(tid), worktree_changed=bool(status.strip()), status=status[:500],
               bash=bash_commands(rec["transcript"]) if rec.get("transcript") else [],
               diff_lines=len(diff.splitlines()),
               run={k: v for k, v in rec.items() if k not in ("model_usage", "result_text")},
               result_text=rec.get("result_text", "")[:3000])
    if save_row:
        with open(RESULTS, "a") as f:
            f.write(json.dumps(row) + "\n")
    remove(wd)
    return row


def done():
    if not RESULTS.exists():
        return set()
    return {(r["task"], r["arm"], r["rep"]) for r in map(json.loads, RESULTS.read_text().splitlines())}


if __name__ == "__main__":
    for t in tasks():
        print(t, "planted" if t in PLANTS else "clean", truth(t))
