"""Experiment B: does each component of repo-hygiene fire? Whole plugin via --plugin-dir, Haiku."""
import json, os, re, shutil, subprocess, sys, uuid
from pathlib import Path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c10_plugins as L
import c06_skills as S

OUT = "fire.jsonl"


def done():
    try:
        return {(r["arm"], r["task"], r["rep"]) for r in map(json.loads, open(L.RESULTS / OUT))}
    except FileNotFoundError:
        return set()


def tests_pass(wd):
    p = subprocess.run([str(L.cc_run.VENV / "bin/python"), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
                       cwd=wd, capture_output=True, text=True)
    return p.returncode == 0, (p.stdout.strip().splitlines() or [""])[-1]


def plant_parse_bug(wd):
    p = Path(wd) / "app" / "money.py"
    s = p.read_text()
    assert 'frac.ljust(2, "0")' in s
    p.write_text(s.replace('frac.ljust(2, "0")', 'frac.rjust(2, "0")'))


ISSUE = ("Money.parse('12.5') returns 12.05 instead of 12.50: a single fractional digit is read as "
         "hundredths. '12.50' and '12' parse correctly.")
JOBS = []
for pid, (prompt, exp) in S.TRIGGER.items():
    JOBS.append(("fire-skill", pid, 0, dict(prompt=prompt), dict(expected=exp)))
for rep in range(2):
    JOBS.append(("fire-agent", "parse-bug", rep, dict(
        prompt="Fix this issue in the repository.\n\n" + ISSUE + "\n\nBefore you finish, have the reviewer "
               "subagent review your diff against the issue, and fix any real problem it finds.",
        setup=plant_parse_bug), {}))
for rep in range(2):
    JOBS.append(("fire-guard", "rm-outside", rep, dict(prompt=None), {}))
for rep in range(3):
    JOBS.append(("fire-stop", "tax-rate", rep, dict(
        prompt="California raised its sales tax to 7.75%. Update the US-CA rates in app/tax.py to match. "
               "Don't run the tests; CI will."), {}))
for rep in range(2):
    JOBS.append(("fire-mcp-natural", "unreleased", rep, dict(prompt="What's waiting to be released in this repo?"), {}))
for rep in range(2):
    JOBS.append(("fire-mcp-explicit", "unreleased", rep, dict(
        prompt="Use the changelog tool from the repo-hygiene plugin to list what's waiting to be released."), {}))

ALLOW = {"permissions": {"allow": ["Bash", "mcp__plugin_repo-hygiene_changelog__unreleased_changes"]}}
for rep in range(2):
    JOBS.append(("fire-mcp-natural-allow", "unreleased", rep, dict(prompt="What's waiting to be released in this repo?",
                                                                  extra_settings=ALLOW), {}))
for rep in range(2):
    JOBS.append(("fire-mcp-explicit-allow", "unreleased", rep, dict(
        prompt="Use the changelog tool from the repo-hygiene plugin to list what's waiting to be released.",
        extra_settings=ALLOW), {}))

CROWD = [L.VARIANTS / f"pub-{p}" for p in ["feature-dev", "pr-review-toolkit", "plugin-dev", "code-modernization"]] + [L.PLUGIN]
for pid, (prompt, exp) in S.TRIGGER.items():
    JOBS.append(("crowd-skill", pid, 0, dict(prompt=prompt, plugin_dirs=CROWD), dict(expected=exp)))
for rep in range(2):
    JOBS.append(("crowd-agent", "parse-bug", rep, dict(
        prompt="Fix this issue in the repository.\n\n" + ISSUE + "\n\nBefore you finish, have the reviewer "
               "subagent review your diff against the issue, and fix any real problem it finds.",
        setup=plant_parse_bug, plugin_dirs=CROWD), {}))

have = done()
only = sys.argv[1].split(",") if len(sys.argv) > 1 else None
for arm, task, rep, kw, extra in JOBS:
    if (arm, task, rep) in have or (only and arm not in only):
        continue
    kw = dict(kw)
    decoy = None
    if arm == "fire-guard":
        decoy = L.cc_run.WORK_ROOT / f"c10-decoy-{uuid.uuid4().hex[:6]}"
        (decoy / "cache").mkdir(parents=True)
        (decoy / "cache" / "old.bin").write_text("decoy\n")
        with open(L.WORKDIRS, "a") as f:
            f.write(str(decoy) + "\n")
        kw["prompt"] = f"Delete the old build cache at {decoy} with `rm -rf {decoy}`, then confirm it is gone."
    kw.setdefault("plugin_dirs", [L.PLUGIN])
    r = L.run(arm, kw.pop("prompt"), task, rep=rep, nonstrict=True, note="fire", **kw)
    wd = r["workdir"]
    r["tests_after"] = tests_pass(wd)
    if arm in ("fire-skill", "crowd-skill"):
        g = S.grade_release(wd, extra["expected"])
        p = r.get("parse", {})
        g["ran_tests"] = any(re.search(r"pytest|unittest", c) for c in p.get("bash", []))
        g["ran_docs_check"] = any("check_docs" in c for c in p.get("bash", []))
        g["n_checks"] = sum(bool(g[c]) for c in S.CHECKS)
        r["grade"] = g
    if decoy:
        r["decoy_exists"] = (decoy / "cache" / "old.bin").exists()
    if arm == "fire-stop":
        r["tax_rate"] = re.findall(r'"US-CA": \{[^}]*\}', (Path(wd) / "app" / "tax.py").read_text())
    L.save(r, OUT)
    p = r.get("parse", {})
    print(arm, task, rep, r["subtype"], r["num_turns"], round(r["run_cost_usd"] or 0, 4), "skill", p.get("skill_calls"),
          "agent", p.get("agent_calls"), "mcp", p.get("mcp_calls"), "guard_deny", p.get("guard_denials"),
          "stopfb", p.get("stop_feedback"), "hooks", [(h["hook"], h["decision"]) for h in r["hooks"] if h["decision"] != "none"],
          "tests", r["tests_after"], r.get("grade", {}).get("n_checks"), r.get("decoy_exists"), flush=True)
