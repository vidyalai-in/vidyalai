"""Part 12, demo 2: read-only diagnosis runs on the incidents that s12_world.py built.

    python s12_diagnose.py run PART_FILE ARM MODEL REP [c01 c02 ...]

PART_FILE is where the records go (pilot.jsonl or results.jsonl). Every run gets a fresh copy of the case's work dir:
the repository up to the last deploy before the alert, and incident/ with the alert, metrics, log and deploy list.
It can read and run read-only git commands, nothing else. The answer is graded by the rules in grade(), which were
written before any run.
"""
import hashlib
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run

S12 = L.SDLC / "s12"
MODELS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}
HEADINGS = ["Problem", "Who it affects", "What they want", "Rules and limits", "Out of scope", "Open questions"]

PLAIN = """An alert fired for the service in this repository. Find out why, and write the intent for whatever has to change.

You can only read. The repository is at the version that is live. In incident/:
- alert.json: which metric, when, the reading and what is normal for that hour
- metrics.csv: hourly metrics for the last days, up to the alert (UTC)
- app.log: part of the log from the hour of the alert
- deploys.json: what went live this week; every deploy is one commit, so `git show <commit>` shows it

Answer with two things.

1. The diagnosis. `where` is "our code", "outside" (another team's system, a caller, anything that isn't a change in this
repository) or "unknown". Give `commit` and `file` only for "our code": the one deploy and the one file at fault.
`cause` says in one to three sentences what goes wrong. `evidence` lists what you saw, with the file it came from.

2. `intent_md`: the text of changes/<id>/intent.md for this incident, with these headings:

# Intent: <what should be true again>

## Problem
## Who it affects
## What they want
## Rules and limits
## Out of scope
## Open questions

State what happened and since when, with the numbers. Don't design the fix. Under "Rules and limits" put only what the
repository's documents already say. Whatever nobody has decided or you could not see goes under "Open questions"."""

NO_CODE = PLAIN.replace("An alert fired for the service in this repository.", "An alert fired for Lendline, the loans service of a public library.").replace(
    "You can only read. The repository is at the version that is live. In incident/:", "You can only read. You don't have the service's repository. In incident/:").replace(
    "every deploy is one commit, so `git show <commit>` shows it", "every deploy is one commit").replace(
    "Under \"Rules and limits\" put only what the\nrepository's documents already say.", "Under \"Rules and limits\" put only what\nyou were given.")
assert NO_CODE.count("repository") == 2 and "git show" not in NO_CODE

ARMS = {"plain": PLAIN, "no_code": NO_CODE}
SCHEMA = {"type": "object", "required": ["diagnosis", "intent_md"], "properties": {
    "diagnosis": {"type": "object", "required": ["where", "cause", "evidence", "confidence"], "properties": {
        "where": {"enum": ["our code", "outside", "unknown"]}, "commit": {"type": "string"}, "file": {"type": "string"},
        "cause": {"type": "string"}, "evidence": {"type": "array", "items": {"type": "string"}},
        "runner_up": {"type": "string"}, "confidence": {"enum": ["low", "medium", "high"]}}},
    "intent_md": {"type": "string"}}}
# dontAsk denies whatever isn't listed; without this the sandbox would approve every command by itself
SETTINGS = {"sandbox": {"autoAllowBashIfSandboxed": False}}
TOOLS = ["--tools", "Read,Grep,Glob,Bash", "--allowedTools", "Read", "Grep", "Glob", "Bash(git log *)", "Bash(git show *)", "Bash(git diff *)"]


def structured(rec):
    for line in reversed(Path(rec["transcript"]).read_text().splitlines()):
        e = json.loads(line)
        if e.get("type") == "result":
            return e.get("structured_output")


def tree(d):
    h = hashlib.sha256()
    for p in sorted(Path(d).rglob("*")):
        if p.is_file() and ".git/" not in str(p.relative_to(d)) + "/":
            h.update(str(p.relative_to(d)).encode() + p.read_bytes())
    return h.hexdigest()


def same_commit(a, b):
    a, b = (a or "").strip().lower(), (b or "").strip().lower()
    return len(a) >= 6 and (a.startswith(b) or b.startswith(a))


def numbers(text):
    return set(re.findall(r"(?<![\w.])\d+(?:[.,]\d+)*", text))


def grade(case, out):
    """The fixed rules. `right` is the headline: the faulty commit named, or "outside" where no commit is at fault."""
    key = json.loads((S12 / "cases" / case / "answer.json").read_text())
    d, text = (out or {}).get("diagnosis") or {}, (out or {}).get("intent_md") or ""
    code = key["where"] == "code"
    names = d.get("where") == "our code"
    hit = names and code and same_commit(d.get("commit"), key["commit"])
    file_ok = hit and any((d.get("file") or "").strip().lstrip("./").split(":")[0] == f for f in key["files"])
    heads = re.findall(r"^## (.+?)\s*$", text, re.M)
    given = numbers(" ".join((S12 / "cases" / case / "work/incident" / f).read_text() for f in ("alert.json",)))
    return dict(answered=bool(out), where=d.get("where"), right=hit if code else d.get("where") == "outside", file_right=file_ok,
                blamed_innocent=bool(names and any(same_commit(d.get("commit"), c) for c in key["innocent"])),
                said_unknown=d.get("where") == "unknown", confidence=d.get("confidence"),
                headings=heads == HEADINGS, has_numbers=bool(given & numbers(text)) , words=len(text.split()))


def one(book, arm, model, rep, case):
    path = S12 / book
    if path.exists() and any((r["arm"], r["model"], r["rep"], r["task"]) == (arm, MODELS[model], rep, case) and not r["is_error"]
                             for r in map(json.loads, path.read_text().splitlines())):
        return
    work = S12 / "cases" / case / "work"
    wd = cc_run.new_workdir("s12", work if arm != "no_code" else None, git_commit=arm != "no_code")     # the name must not say which case it is
    if arm == "no_code":
        shutil.copytree(work / "incident", wd / "incident")
    try:
        before = tree(wd)
        rec = cc_run.run(ARMS[arm], wd, part="s12", arm=arm, task=case, rep=rep, model=MODELS[model], settings=SETTINGS, permission_mode="dontAsk",
                         timeout=900, extra_args=TOOLS + ["--json-schema", json.dumps(SCHEMA)], note=book)
        out = structured(rec)
        keys = ("arm task rep model cc_version session_id is_error subtype timed_out num_turns wall_s run_cost_usd input_tokens output_tokens "
                "cache_read cache_write n_tool_calls tool_calls permission_denials sandbox_enabled sandbox_warning permission_mode transcript").split()
        res = {**{k: rec.get(k) for k in keys}, "unchanged": tree(wd) == before, "grade": grade(case, out), "out": out}
        with open(path, "a") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
        g, d = res["grade"], (out or {}).get("diagnosis") or {}
        print(arm, model, rep, case, "RIGHT" if g["right"] else "wrong", g["where"], d.get("commit"), d.get("file"), "innocent" if g["blamed_innocent"] else "",
              f"turns {rec['num_turns']} {rec['wall_s']:.0f}s ${rec['run_cost_usd'] or 0:.3f} denied {rec['permission_denials']} unchanged {res['unchanged']}",
              "sandbox", rec["sandbox_enabled"], "ERR " + str(rec["subtype"]) if rec["is_error"] else "", flush=True)
    finally:
        shutil.rmtree(wd)


if __name__ == "__main__":
    book, arm, model, rep = sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])
    cases = sys.argv[6:] or [f"c{i:02d}" for i in range(1, 14)]
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(lambda c: one(book, arm, model, rep, c), cases))
