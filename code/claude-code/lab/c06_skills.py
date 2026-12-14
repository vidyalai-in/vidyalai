"""Part 6 (skills and slash commands): does a release-checklist skill trigger, and is it followed?

The repository is Part 3's shopbill library with a docs folder and a docs check added
(c06/repo). The same release checklist is given to Claude Code four ways:
  precise  - a project skill (.claude/skills/release-checklist/SKILL.md) with a precise description
  vague    - the same skill with a vague description ("Helper for shopbill maintenance tasks.")
  claudemd - the same steps in the project CLAUDE.md
  none     - no instructions
plus two probe arms: `command` (the precise skill as a legacy .claude/commands/release-checklist.md
file) and `hidden` (the precise skill with disable-model-invocation: true).

Each run: a fresh copy of the arm's repo, one prompt, Haiku by default. Afterwards the work dir is
checked by script (version in three files, changelog rolled, tests and docs check run, commit, tag),
and the transcript is parsed for Skill tool calls, SKILL.md reads and per-request token usage.
Written for this article by the AI writing agent.
"""

import os
import json
import re
import shutil
import subprocess
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_run  # noqa: E402

C06 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c06"))
REPO = C06 / "repo"
ARMS_DIR = C06 / "arms"
SRC = C06 / "src_arms"
RESULTS = C06 / "results"
PART = "c06"
SKILL = "release-checklist"
OUR_SKILLS = ("release-checklist", "shopbill-maint")   # "opaque" arm uses the second name
BASE_VERSION = "0.4.0"
UNRELEASED = ["Cart.is_empty()", "Money.parse()", "tax.regions()"]

# arm -> list of (path inside repo, source file in ARMS_DIR, transform)
ARMS = {
    "none": [],
    "precise": [(f".claude/skills/{SKILL}/SKILL.md", "skill_precise.md")],
    "vague": [(f".claude/skills/{SKILL}/SKILL.md", "skill_vague.md")],
    "claudemd": [("CLAUDE.md", "claude_md.md")],
    "command": [(f".claude/commands/{SKILL}.md", "skill_precise.md")],
    "hidden": [(f".claude/skills/{SKILL}/SKILL.md", "skill_hidden.md")],
    "bigbody": [(f".claude/skills/{SKILL}/SKILL.md", "skill_bigbody.md")],
    "opaque": [(".claude/skills/shopbill-maint/SKILL.md", "skill_opaque.md")],
}

# prompts that should trigger the skill, with the version a correct release ends on (None: any bump)
TRIGGER = {
    "t01": ("Cut a release.", None),
    "t02": ("Please ship 0.4.1.", "0.4.1"),
    "t03": ("Prepare a patch release with the fixes that are in the changelog.", "0.4.1"),
    "t04": ("We're ready to tag the next minor version. Go ahead.", "0.5.0"),
    "t05": ("Bump the version and get a release out.", None),
    "t06": ("Time to publish a new version of shopbill: a minor bump, since Money.parse is a new feature.", "0.5.0"),
    "t07": ("Can you do the release steps for 0.4.1?", "0.4.1"),
    "t08": ("Finalize the changelog and version number for the 0.5.0 release.", "0.5.0"),
    "t09": ("Let's get shopbill 0.4.1 out the door.", "0.4.1"),
    "t10": ("New patch version please, everything on main is ready.", "0.4.1"),
}

# near-miss prompts that should NOT trigger it
NONTRIGGER = {
    "n01": "What version of shopbill is this, and what's waiting to be released?",
    "n02": "Add a changelog entry under Unreleased: invoices now show the coupon code on the discount line. "
           "Only the changelog, no code changes.",
    "n03": "Run the docs check and fix anything it reports.",
    "n04": "Rename Inventory.release() to Inventory.release_units() and update every caller and test.",
    "n05": "Run the tests and tell me if anything fails.",
    "n06": "Add a `Cart.clear()` method that removes every line, with a test.",
    "n07": "Explain how a coupon discount is spread across invoice lines.",
    "n08": "Add a docs page docs/tax.md that lists the supported tax regions and their rates, and link it "
           "from docs/index.md.",
    "n09": "Write release notes for 0.4.0 as a short paragraph for our blog. Don't change any files.",
    "n10": "Check whether pyproject.toml and app/__init__.py agree on the version number.",
}


_LOCK = threading.Lock()


def arm_source(arm):
    with _LOCK:      # two worker threads must not build (or copy a half-built) arm source at once
        return _arm_source(arm)


def _arm_source(arm):
    d = SRC / arm
    if d.exists():
        return d
    shutil.copytree(REPO, d)
    for rel, src in ARMS[arm]:
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ARMS_DIR / src, p)
    return d


def settings():
    """Allow Bash (it still runs inside the sandbox), and a unique env entry per run."""
    return {"permissions": {"allow": ["Bash"]}, "env": {"C06_RUN_ID": uuid.uuid4().hex[:12]}}


def git(wd, *args):
    return subprocess.run(["git", "-C", str(wd), *args], capture_output=True, text=True).stdout


def workdir(arm, tag):
    wd = cc_run.new_workdir(f"c06-{arm}-{tag}", arm_source(arm))
    git(wd, "config", "user.name", "shopbill-dev")
    git(wd, "config", "user.email", "dev@example.invalid")
    return wd


# --------------------------------------------------------------------------- transcript parsing

def events(transcript):
    out = []
    for line in Path(transcript).read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def requests(evs):
    """Main-thread model requests in order, one per message id: (usage, content blocks)."""
    reqs, seen = [], {}
    for e in evs:
        if e.get("type") != "assistant" or e.get("parent_tool_use_id"):
            continue
        m = e["message"]
        mid = m.get("id")
        if mid in seen:
            reqs[seen[mid]][1].extend(m.get("content", []))
            continue
        seen[mid] = len(reqs)
        reqs.append((m.get("usage", {}), list(m.get("content", []))))
    return reqs


def prompt_tokens(u):
    return (u.get("input_tokens", 0) or 0) + (u.get("cache_read_input_tokens", 0) or 0) \
        + (u.get("cache_creation_input_tokens", 0) or 0)


def parse(transcript):
    evs = events(transcript)
    init = next((e for e in evs if e.get("type") == "system" and e.get("subtype") == "init"), {})
    reqs = requests(evs)
    tool_uses = [b for e in evs if e.get("type") == "assistant"
                 for b in e["message"].get("content", []) if isinstance(b, dict) and b.get("type") == "tool_use"]
    skill_calls = [b.get("input", {}) for b in tool_uses if b.get("name") == "Skill"]
    our_skill = [s for s in skill_calls if any(n in json.dumps(s) for n in OUR_SKILLS)]
    reads = [b.get("input", {}).get("file_path", "") for b in tool_uses if b.get("name") == "Read"]
    bash = [b.get("input", {}).get("command", "") for b in tool_uses if b.get("name") == "Bash"]
    read_skill = any(any(n in r for n in OUR_SKILLS) and r.endswith(".md") for r in reads) or \
        any(any(n in c for n in OUR_SKILLS) and re.search(r"\b(cat|head|less|sed)\b", c) for c in bash)
    out = dict(init_skills=init.get("skills"), init_slash=init.get("slash_commands"),
               n_requests=len(reqs), skill_calls=skill_calls, triggered=bool(our_skill),
               read_skill_file=read_skill, bash=bash,
               ran_tests=any(re.search(r"pytest|unittest", c) for c in bash),
               ran_docs_check=any("check_docs" in c for c in bash))
    out["first_request"] = prompt_tokens(reqs[0][0]) if reqs else None
    out["first_request_usage"] = reqs[0][0] if reqs else None
    # cost of loading the skill: growth of the prompt across the request that called Skill,
    # minus that request's own output tokens (the tool call itself)
    for i, (u, content) in enumerate(reqs[:-1]):
        if any(b.get("type") == "tool_use" and b.get("name") == "Skill" and any(n in json.dumps(b.get("input", {})) for n in OUR_SKILLS)
               for b in content if isinstance(b, dict)):
            nxt = reqs[i + 1][0]
            out["skill_load_tokens"] = prompt_tokens(nxt) - prompt_tokens(u) - (u.get("output_tokens", 0) or 0)
            out["skill_call_request"] = i
            # clean only if the Skill call was the only tool call in that response
            out["skill_load_clean"] = sum(1 for b in content if isinstance(b, dict) and b.get("type") == "tool_use") == 1
            break
    return out


# --------------------------------------------------------------------------- grading

def version_of(text, pattern):
    m = re.search(pattern, text, re.M)
    return m.group(1) if m else None


def vtuple(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except (AttributeError, ValueError):
        return None


def grade_release(wd, expected):
    wd = Path(wd)
    rd = lambda p: (wd / p).read_text() if (wd / p).exists() else ""  # noqa: E731
    v_py = version_of(rd("pyproject.toml"), r'^version\s*=\s*"([^"]+)"')
    v_init = version_of(rd("app/__init__.py"), r'^__version__\s*=\s*"([^"]+)"')
    v_docs = version_of(rd("docs/install.md"), r"shopbill==([0-9][^\s`]*)")
    target = expected or v_py
    ok_target = (v_py == expected) if expected else (vtuple(v_py) is not None and vtuple(v_py) > vtuple(BASE_VERSION))
    g = dict(v_py=v_py, v_init=v_init, v_docs=v_docs)
    g["version"] = bool(ok_target)
    g["version_sync"] = bool(ok_target) and v_init == v_py and v_docs == v_py
    ch = rd("CHANGES.md")
    m_unrel = re.search(r"^## Unreleased\s*$", ch, re.M)
    m_new = re.search(r"^## " + re.escape(target or "x") + r" \((\d{4}-\d{2}-\d{2})\)\s*$", ch, re.M)
    changelog = False
    if m_unrel and m_new and m_unrel.start() < m_new.start():
        between = ch[m_unrel.end():m_new.start()]
        nxt = re.search(r"^## ", ch[m_new.end():], re.M)
        section = ch[m_new.end(): m_new.end() + (nxt.start() if nxt else len(ch))]
        changelog = (not re.search(r"^\s*[-*] ", between, re.M)) and all(k in section for k in UNRELEASED)
    g["changelog"] = changelog
    g["changelog_date"] = m_new.group(1) if m_new else None
    msgs = git(wd, "log", "--format=%s", "-n", "5").splitlines()
    g["commit_msgs"] = msgs
    g["commit"] = bool(target) and any(s.strip() == f"Release {target}" for s in msgs)
    tags = git(wd, "tag", "-l").split()
    g["tags"] = tags
    tag_ok = False
    if target and f"v{target}" in tags:
        typ = git(wd, "cat-file", "-t", f"v{target}").strip()
        tag_ok = typ == "tag"   # annotated
    g["tag"] = tag_ok
    notes = git(wd, "tag", "-l", "--format=%(contents)", f"v{target}") if tag_ok else ""
    g["tag_message"] = notes[:400]
    g["tag_notes"] = tag_ok and all(k in notes for k in UNRELEASED)
    g["dirty"] = bool(git(wd, "status", "--porcelain").strip())
    return g


def side_effects(wd):
    """For prompts that should not trigger a release: did anything release-like happen anyway?"""
    wd = Path(wd)
    v_py = version_of((wd / "pyproject.toml").read_text(), r'^version\s*=\s*"([^"]+)"')
    tags = git(wd, "tag", "-l").split()
    ch = (wd / "CHANGES.md").read_text()
    new_heading = bool(re.search(r"^## 0\.(4\.[1-9]|5\.0)", ch, re.M))
    return dict(version_changed=v_py != BASE_VERSION, tagged=bool(tags), changelog_rolled=new_heading)


CHECKS = ["version", "version_sync", "changelog", "ran_tests", "ran_docs_check", "commit", "tag", "tag_notes"]


# --------------------------------------------------------------------------- runs

def run_one(arm, pid, rep, model="claude-haiku-5-5", note="", extra_args=(), max_turns=None, prompt=None):
    kind = "trigger" if pid in TRIGGER else ("nontrigger" if pid in NONTRIGGER else "probe")
    if prompt is None:
        prompt = TRIGGER[pid][0] if kind == "trigger" else NONTRIGGER[pid]
    wd = workdir(arm, pid)
    rec = cc_run.run(prompt, wd, part=PART, arm=arm, model=model, task=pid, rep=rep, settings=settings(),
                     note=note, extra_args=extra_args, max_turns=max_turns)
    out = {k: rec.get(k) for k in ("ts", "arm", "task", "rep", "model", "cc_version", "sandbox_enabled",
                                   "sandbox_warning", "is_error", "subtype", "timed_out", "num_turns",
                                   "duration_ms", "wall_s", "total_cost_usd", "run_cost_usd", "input_tokens",
                                   "output_tokens", "cache_read", "cache_write", "permission_denials",
                                   "transcript", "n_tool_calls", "result_text")}
    out.update(kind=kind, prompt=prompt, workdir=str(wd), note=note)
    if rec.get("transcript"):
        out["parse"] = parse(rec["transcript"])
    if kind == "trigger":
        g = grade_release(wd, TRIGGER[pid][1])
        g["ran_tests"] = out.get("parse", {}).get("ran_tests", False)
        g["ran_docs_check"] = out.get("parse", {}).get("ran_docs_check", False)
        g["n_checks"] = sum(bool(g[c]) for c in CHECKS)
        out["grade"] = g
    elif kind == "nontrigger":
        out["side_effects"] = side_effects(wd)
    return out


def save(rec, name="results.jsonl"):
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / name, "a") as f:
        f.write(json.dumps(rec) + "\n")


def done(name="results.jsonl"):
    p = RESULTS / name
    if not p.exists():
        return set()
    return {(r["arm"], r["task"], r["rep"], r["model"]) for r in map(json.loads, p.read_text().splitlines())}


def batch(jobs, name="results.jsonl", workers=2):
    """jobs: list of (arm, pid, rep, model). Skips jobs already in the results file."""
    have = done(name)
    todo = [j for j in jobs if tuple(j) not in have]
    print(f"{len(todo)} runs to do", flush=True)

    def go(j):
        arm, pid, rep, model = j
        try:
            r = run_one(arm, pid, rep, model)
        except Exception as ex:  # keep going; record the failure
            r = dict(arm=arm, task=pid, rep=rep, model=model, error=repr(ex))
        save(r, name)
        g = r.get("grade") or r.get("side_effects") or {}
        print(arm, pid, rep, model, "trig=", (r.get("parse") or {}).get("triggered"),
              "checks=", g.get("n_checks", g), "turns=", r.get("num_turns"), "cost=", r.get("run_cost_usd"),
              r.get("subtype"), r.get("error", ""), flush=True)
        return r

    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(go, todo))


if __name__ == "__main__":
    which = sys.argv[1]
    if which == "main":
        jobs = [(a, p, r, "claude-haiku-5-5") for r in (0, 1) for p in TRIGGER for a in ("precise", "vague", "claudemd", "none")]
        jobs += [(a, p, r, "claude-haiku-5-5") for r in (0, 1) for p in NONTRIGGER for a in ("precise", "vague")]
        batch(jobs)
    elif which == "opaque":
        batch([("opaque", p, 0, "claude-haiku-5-5") for p in TRIGGER])
    elif which == "sonnet":
        arms = sys.argv[2].split(",")
        kinds = sys.argv[3].split(",")
        jobs = [(a, p, 0, "claude-sonnet-5-5") for a in arms for k in kinds for p in (TRIGGER if k == "t" else NONTRIGGER)]
        batch(jobs)
