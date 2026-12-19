"""Part 16: the four held-back requests, from a one-shot ticket to the full loop.

    python s16_loop.py interviews 0,1,2            # Part 4's checklist interview, all four requests at once
    python s16_loop.py main haiku 0,1,2            # every arm, arms interleaved within each request
    S16_SUB=pilot python s16_loop.py pilot haiku cr02 0      # the full loop on an earlier request, to test the harness
    python s16_loop.py main sonnet 0               # the same arms (without intent-review), starting from Haiku's interview files

Arms: oneshot (the ticket), intent (ticket + intent.md), intent-review (that build, then a reviewer and one fix round), full (intent.md,
spec.md, the requester's answers to the spec's open questions, plan.md, build, checks, reviewer, one fix round). `full-build` is the full
loop's build before anyone looked at it. The prompts of Parts 4, 5 and 6 are imported unchanged. S16_SUB=pilot keeps pilot data apart.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run
import s04_interview as S4
import s05_build as S5B
import s05_specs as S5
import s06_run as S6
from s12_diagnose import tree

PART, HERE = "s16", Path(__file__).parent
OUT = L.SDLC / PART / os.environ.get("S16_SUB", "")
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
S4.PART, S4.OUT = PART, OUT
REVIEW_MD = (L.SDLC / "s09/template/REVIEW.md").read_text()        # Part 9's template, unchanged
LOCK = threading.Lock()
KEYS = S6.KEYS + ["transcript"]

REVIEW = """{ticket}

An agent built the change above. It's the last commit of this repository (`git show HEAD`). What was asked for is written down in
{files}. Review the commit before it's merged. You can only read: somebody else makes the corrections.

Read {files} and docs/policies first, then the whole commit, then the code around it. Look for a rule in those files that the code
doesn't follow or no test proves, a policy that is broken, a bug, and existing behavior that changed without being asked for.

These are the project's review instructions:

<review_instructions>
{review_md}
</review_instructions>

The project's checks printed this:

```
{checks}
```

Give every finding a level: "important" or "nit" as the review instructions define them, or "question" for something that nobody has
decided and that the code had to guess. An empty list is a normal answer."""

REVIEW_SCHEMA = {"type": "object", "required": ["findings", "summary"], "properties": {
    "summary": {"type": "string"}, "findings": {"type": "array", "items": {
        "type": "object", "required": ["level", "file", "problem", "failing_input"], "properties": {
            "level": {"enum": ["important", "nit", "question"]}, "file": {"type": "string"}, "line": {"type": "integer"},
            "rule": {"type": "string"}, "problem": {"type": "string"}, "failing_input": {"type": "string"}}}}}}
READ_ONLY = ["--tools", "Read,Grep,Glob,Bash", "--allowedTools", "Bash(git log *)", "Bash(git show *)", "Bash(git diff *)"]

FIX = """

What was asked for is written down in {files}. Somebody has built the change in this repository, in the last commit. This is what
the project's checks and a reviewer reported about it:

{report}

Go through it point by point. Where a point is right, correct the code or the tests, and add a test that would have caught it. Where it's
wrong, leave the code alone and say why. Don't change existing tests. Change nothing that no point asks for."""


def log(name, obj):
    with LOCK, open(OUT / name, "a") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def rows(name):
    p = OUT / name
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def git(wd, *a):
    return S6.git(wd, *a)


def intent(cr, rep):
    d = L.SDLC / "s04" if cr in L.DEV else OUT
    return (d / "intents" / f"checklist-{cr}-r{rep}.md").read_text()


def open_questions(spec):
    """The top-level items under "Open questions"."""
    part = re.search(r"^## Open questions[^\n]*\n(.*?)(?=^## |\Z)", spec, re.M | re.S)
    items, now = [], None
    for line in (part[1] if part else "").splitlines():
        if re.match(r"([-*]|\d+[.)]) +", line):
            items.append(re.sub(r"^([-*]|\d+[.)]) +", "", line))
            now = True
        elif line.startswith("#") or not line.strip():
            now = None if line.startswith("#") else now
        elif now and line.startswith(" "):
            items[-1] += " " + line.strip()
        else:
            now = None
    return [i for i in items if not re.match(r"none\b", i, re.I)]


def session(prompt, wd, arm, cr, rep, model, **kw):
    rec = cc_run.run(prompt, wd, part=PART, arm=arm + ("-pilot" if "pilot" in str(OUT) else ""), task=cr, rep=rep, model=MODELS[model],
                     env_extra={"PYTHONPATH": "."}, timeout=1500, **kw)
    assert rec["sandbox_enabled"] is True or rec["is_error"], "sandbox off"
    log("sessions.jsonl", {**{k: rec.get(k) for k in KEYS}, "step": arm, "model": model})
    if rec["is_error"]:
        raise RuntimeError(f"{arm} {cr} r{rep} {model}: {rec['subtype']}")
    return rec


def in_box(wd, root):
    """verify.sh (Part 7) on the branch, without network or a view of /home: it runs tests that an agent wrote."""
    top = Path(tempfile.mkdtemp(prefix="s16-ver-"))
    try:
        w = top / "w"
        shutil.copytree(wd, w, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (w / ".git/info/exclude").write_text("__pycache__/\n.pytest_cache/\n")
        shutil.copy(HERE / "s07_verify.sh", top / "verify.sh")
        v = cc_run.VENV
        r = subprocess.run(["bwrap", "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
                            "--symlink", "usr/bin", "/bin", "--ro-bind", "/etc/alternatives", "/etc/alternatives", "--proc", "/proc", "--dev", "/dev",
                            "--tmpfs", "/tmp", "--ro-bind", str(v), str(v), "--bind", str(w), "/work", "--ro-bind", str(top / "verify.sh"), "/verify.sh",
                            "--chdir", "/work", "--unshare-all", "--die-with-parent", "--clearenv", "--setenv", "PATH", f"{v}/bin:/usr/bin:/bin",
                            "--setenv", "HOME", "/tmp", "bash", "/verify.sh", root], capture_output=True, text=True, timeout=240)
        return dict(code=r.returncode, out=(r.stdout + r.stderr)[-3000:])
    finally:
        shutil.rmtree(top)


def checks(wd, cr, plan):
    root = git(wd, "rev-list", "--max-parents=0", "HEAD").split()[0]
    out = dict(verify=in_box(wd, root))
    if plan:
        p = subprocess.run([sys.executable, str(HERE / "s06_plan_check.py"), f"changes/{cr}", root], cwd=wd, capture_output=True, text=True)
        out["plan"] = dict(code=p.returncode, out=(p.stdout + p.stderr)[-3000:])
    return out


def shown(c):
    return "\n".join(f"$ {'./verify.sh' if k == 'verify' else 'plan_check.py'}\n{v['out'].strip()}" for k, v in c.items())


def diff_lines(patch):
    """Added plus removed lines, in all and in the app's own code."""
    n, app, path = 0, 0, ""
    for x in patch.splitlines():
        if x.startswith("diff --git"):
            path = x.split(" b/")[-1]
        elif x[:1] in "+-" and not x.startswith(("+++", "---")) and not path.startswith("changes/"):
            n += 1
            app += path.startswith("lendline/")
    return dict(diff=n, app=app)


def snapshot(wd, arm, cr, rep, model, **more):
    """Save the patch against the first commit, and grade it."""
    stem = f"{arm}-{cr}-{model}-r{rep}.diff"
    (OUT / "patches").mkdir(exist_ok=True, parents=True)
    patch = L.patch(wd)
    (OUT / "patches" / stem).write_text(patch)
    g = L.grade(cr, wd)
    log("results.jsonl", dict(arm=arm, task=cr, rep=rep, model=model, patch=stem, grade=g, **diff_lines(patch), **more))
    print(f"{arm:14s}{model} {cr} r{rep} {g['passed']}/{g['total']} {g['kinds']} old {g['old_ok']}", more.get("note", ""), g["tail"][-200:], flush=True)
    return g


def review_and_fix(wd, name, cr, rep, model, files, plan):
    """The checks, a reviewer that can only read, and at most one fix round."""
    c = checks(wd, cr, plan)
    ticket, before = L.ticket(cr).rstrip(), tree(wd)
    rec = session(REVIEW.format(ticket=ticket, files=files, review_md=REVIEW_MD.strip(), checks=shown(c)), wd, f"{name}-review", cr, rep, model,
                  permission_mode="dontAsk", settings={"sandbox": {"autoAllowBashIfSandboxed": False}},
                  extra_args=READ_ONLY + ["--json-schema", json.dumps(REVIEW_SCHEMA)])
    out = S4.structured(rec)
    if out is None:
        raise RuntimeError(f"no review for {name} {cr} r{rep}")
    important = [f for f in out["findings"] if f["level"] == "important"]
    red = {k: v for k, v in c.items() if v["code"]}
    log("reviews.jsonl", dict(arm=name, task=cr, rep=rep, model=model, checks=c, review=out, unchanged=tree(wd) == before,
                              denied=rec["permission_denials"]))
    if not important and not red:
        return dict(checks_red=[], important=0, fixed=False, note="nothing to fix")
    report = ""
    if red:
        report += f"The checks:\n\n```\n{shown(red)}\n```\n\n"
    if important:
        report += "The reviewer:\n\n" + "\n".join(
            f"{i}. {f['file']}{':' + str(f['line']) if f.get('line') else ''}: {f['problem']} Fails with: {f['failing_input']}"
            for i, f in enumerate(important, 1))
    rec = session(ticket + FIX.format(files=files, report=report.strip()) + (S6.IDS if plan else "") +
                  " Run the test suite with `python -m pytest -q`. Nobody can answer questions, so finish the work.", wd, f"{name}-fix", cr, rep, model)
    S6.commit(wd, "fix")
    log("fixes.jsonl", dict(arm=name, task=cr, rep=rep, model=model, report=report, answer=rec["result_text"], after=checks(wd, cr, plan)))
    return dict(checks_red=sorted(red), important=len(important), fixed=True, note=f"important {len(important)}, red {sorted(red)}")


def have(arm, cr, rep, model):
    return any((r["arm"], r["task"], r["rep"], r["model"]) == (arm, cr, rep, model) for r in rows("results.jsonl"))


def oneshot(cr, rep, model):
    if have("oneshot", cr, rep, model):
        return
    wd = L.workdir(f"s16-a-{cr}")
    try:
        rec = session(L.ticket(cr).rstrip() + L.ASK, wd, "oneshot", cr, rep, model)
        snapshot(wd, "oneshot", cr, rep, model, answer=rec["result_text"])
    finally:
        shutil.rmtree(wd)


def intent_build(cr, rep, model):
    if have("intent", cr, rep, model):
        return
    wd = L.workdir(f"s16-b-{cr}", {f"changes/{cr}/intent.md": intent(cr, rep)})
    try:
        rec = session(L.ticket(cr).rstrip() + S5B.POINT["intent"].format(cr=cr) + L.ASK, wd, "intent-build", cr, rep, model)
        snapshot(wd, "intent", cr, rep, model, answer=rec["result_text"])
    finally:
        shutil.rmtree(wd)


def intent_review(cr, rep, model):
    """The finished intent build, then the checks, a reviewer and one fix round."""
    if have("intent-review", cr, rep, model):
        return
    if rep == 2 and cc_run._count(PART)[0] > 144:                # keep a few runs for the worked example
        print("intent-review", cr, rep, "dropped: run cap", flush=True)
        return
    wd = L.workdir(f"s16-c-{cr}", {f"changes/{cr}/intent.md": intent(cr, rep)})
    try:
        subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=wd, check=True, text=True,
                       input=(OUT / "patches" / f"intent-{cr}-{model}-r{rep}.diff").read_text())
        S6.commit(wd, "build")
        done = review_and_fix(wd, "intent-review", cr, rep, model, f"`changes/{cr}/intent.md`", plan=False)
        snapshot(wd, "intent-review", cr, rep, model, **done)
    finally:
        shutil.rmtree(wd)


def spec_path(cr, rep, model):
    return OUT / "specs" / f"{cr}-{model}-r{rep}.md"


def plan_path(cr, rep, model):
    return OUT / "plans" / f"{cr}-{model}-r{rep}.md"


def write_doc(kind, cr, rep, model, prompt, files, dest):
    """One session that writes changes/<id>/<kind>.md and nothing else."""
    if dest.exists():
        return
    wd = L.workdir(f"s16-{kind}-{cr}", files)
    try:
        session(prompt, wd, f"{kind}-write", cr, rep, model)
        other = [x for x in git(wd, "status", "--porcelain", "-uall").split("\n") if x and f"{kind}.md" not in x and "__pycache__" not in x]
        text = (wd / "changes" / cr / f"{kind}.md").read_text()
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_text(text)
        print(f"{kind}-write    {model} {cr} r{rep} {len(text.split())} words", other or "", flush=True)
    finally:
        shutil.rmtree(wd)


def write_spec(cr, rep, model):
    write_doc("spec", cr, rep, model, S5.PROMPT.format(ticket=L.ticket(cr), cr=cr, template=S5.TEMPLATE),
              {f"changes/{cr}/intent.md": intent(cr, rep)}, spec_path(cr, rep, model))


def answers(crs, rep, model):
    """Part 4's simulated requester answers the open questions of one or two specs. A script adds the answers to each spec."""
    spec = {cr: spec_path(cr, rep, model).read_text() for cr in crs}
    qs = {cr: open_questions(t) for cr, t in spec.items() if "## Answers from the requester" not in t}
    asked = {cr: q for cr, q in qs.items() if q}
    past = {cr: [(x["q"], x) for x in (rows("qa.jsonl") if cr in L.HELD else []) if (x["cr"], x["rep"], x["arm"]) == (cr, rep, "checklist")]
            for cr in asked}
    got = S4.requester(f"spec-{model}", rep, 9, asked, past) if asked else {}
    for cr in qs:
        for q, a in zip(qs[cr], got.get(cr, [])):
            log("spec-qa.jsonl", dict(cr=cr, rep=rep, model=model, q=q, **a))
        spec_path(cr, rep, model).write_text(spec[cr].rstrip() + "\n\n## Answers from the requester\n\n" + ("\n".join(
            f"{i}. Question: {q}\n   Answer: {a['answer']}" for i, (q, a) in enumerate(zip(qs[cr], got[cr]), 1)) if cr in got
            else "There were no open questions.") + "\n")
        print("answers       ", model, cr, f"r{rep}", len(qs[cr]), "questions", flush=True)


def full(cr, rep, model):
    if have("full", cr, rep, model):
        return
    chain = {f"changes/{cr}/intent.md": intent(cr, rep), f"changes/{cr}/spec.md": spec_path(cr, rep, model).read_text()}
    assert "## Answers from the requester" in chain[f"changes/{cr}/spec.md"]
    write_doc("plan", cr, rep, model, S6.PLAN.format(ticket=L.ticket(cr).rstrip(), cr=cr, template=S6.TEMPLATE), chain, plan_path(cr, rep, model))
    chain[f"changes/{cr}/plan.md"] = plan_path(cr, rep, model).read_text()
    wd = L.workdir(f"s16-d-{cr}", chain)
    try:
        if have("full-build", cr, rep, model):
            subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], cwd=wd, check=True, text=True,
                           input=(OUT / "patches" / f"full-build-{cr}-{model}-r{rep}.diff").read_text())
            S6.commit(wd, "build")
        else:
            rec = session(L.ticket(cr).rstrip() + S6.WITH_PLAN.format(cr=cr) + S6.IDS + L.ASK, wd, "full-build", cr, rep, model)
            S6.commit(wd, "build")
            snapshot(wd, "full-build", cr, rep, model, answer=rec["result_text"])
        files = f"`changes/{cr}/intent.md`, `changes/{cr}/spec.md` (with the requester's answers at its end) and `changes/{cr}/plan.md`"
        done = review_and_fix(wd, "full", cr, rep, model, files, plan=True)
        snapshot(wd, "full", cr, rep, model, **done)
    finally:
        shutil.rmtree(wd)


def unit(steps, cr, rep, model):
    k = (int(cr[2:]) + rep) % len(steps)                         # rotate the order, so drift in the service can't favor an arm
    for step in steps[k:] + steps[:k]:
        step(cr, rep, model)


def pool(jobs):
    """At most two model runs at a time. Stop at the first failure."""
    with ThreadPoolExecutor(2) as ex:
        fs = [ex.submit(f, *a) for f, *a in jobs]
        for f in fs:
            try:
                f.result()
            except Exception as e:
                ex.shutdown(cancel_futures=True)
                sys.exit(f"stopped: {type(e).__name__} {e}")


def main():
    reps, crs = list(map(int, sys.argv[-1].split(","))), L.HELD
    for d in ("intents", "patches", "specs", "plans"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "interviews":
        for rep in reps:
            if not (OUT / "intents" / f"checklist-{crs[-1]}-r{rep}.md").exists():
                S4.group("checklist", rep, crs)
        return
    model = sys.argv[2]
    if sys.argv[1] == "pilot":
        crs = sys.argv[3].split(",")
    late = []
    for rep in reps:
        pool([(unit, [oneshot, intent_build, write_spec] if sys.argv[1] == "main" else [write_spec], cr, rep, model) for cr in crs])
        pool([(answers, crs[i:i + 2], rep, model) for i in range(0, len(crs), 2)])
        pool([(unit, [full] if rep == 2 or model == "sonnet" or sys.argv[1] == "pilot" else [full, intent_review], cr, rep, model) for cr in crs])
        if rep == 2 and model == "haiku":                        # last, in case the run cap is reached
            late += [(intent_review, cr, rep, model) for cr in crs]
    pool(late)


if __name__ == "__main__":
    main()
