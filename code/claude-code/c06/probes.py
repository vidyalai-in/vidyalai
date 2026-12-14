"""Part 6 probes: startup tokens per arm, a typed /release-checklist in -p, a legacy command file,
a disable-model-invocation skill and a skill with a long body. Results go to results/probes.jsonl."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c06_skills as c  # noqa: E402

OK = "Reply with the word OK and nothing else."
JOBS = [
    # (arm, pid, prompt or None for the trigger prompt, max_turns, note, expected version to grade or None)
    *[(arm, "p_ok", OK, 1, "startup tokens", None)
      for arm in ("none", "precise", "vague", "opaque", "claudemd", "hidden", "bigbody")],
    ("precise", "p_slash", "/release-checklist 0.4.1", None, "typed slash command in -p", "0.4.1"),
    ("command", "t01", None, None, "legacy .claude/commands file, model invocation", "any"),
    ("hidden", "t01", None, None, "disable-model-invocation: true", "any"),
    ("bigbody", "t01", None, None, "skill with a 200-line appendix", "any"),
]


def go(job):
    arm, pid, prompt, mt, note, expected = job
    r = c.run_one(arm, pid, 0, note=note, prompt=prompt, max_turns=mt)
    if expected and "grade" not in r:
        g = c.grade_release(r["workdir"], None if expected == "any" else expected)
        g["ran_tests"] = r.get("parse", {}).get("ran_tests", False)
        g["ran_docs_check"] = r.get("parse", {}).get("ran_docs_check", False)
        g["n_checks"] = sum(bool(g[k]) for k in c.CHECKS)
        r["grade"] = g
    c.save(r, "probes.jsonl")
    p = r.get("parse", {})
    print(arm, pid, note, "| first", p.get("first_request"), "trig", p.get("triggered"), p.get("skill_calls"),
          "load", p.get("skill_load_tokens"), "checks", (r.get("grade") or {}).get("n_checks"),
          "init_has", "release-checklist" in (p.get("init_skills") or []),
          "slash_has", "release-checklist" in (p.get("init_slash") or []), r.get("subtype"), flush=True)


if __name__ == "__main__":
    sel = sys.argv[1:]
    jobs = [j for j in JOBS if not sel or f"{j[0]}:{j[1]}" in sel]
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(go, jobs))
