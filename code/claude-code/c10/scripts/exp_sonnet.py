"""Sonnet check: crowded-set skill trigger (3 prompts), crowded reviewer delegation (1), and first-request
tokens with no plugin vs the crowded set (1 each)."""
import os
import json, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c10/scripts"))
import c10_plugins as L
import c06_skills as S
M = "claude-sonnet-5-5"
PUB = ["feature-dev", "pr-review-toolkit", "plugin-dev", "code-modernization"]
CROWD = [L.VARIANTS / f"pub-{p}" for p in PUB] + [L.PLUGIN]
from exp_fire_common import ISSUE, plant_parse_bug, tests_pass  # noqa
out = []
for pid in ("t04", "t08", "t10"):
    prompt, exp = S.TRIGGER[pid]
    r = L.run("sonnet-crowd-skill", prompt, pid, plugin_dirs=CROWD, nonstrict=True, model=M, note="sonnet check")
    g = S.grade_release(r["workdir"], exp)
    p = r["parse"]
    g["ran_tests"] = any(re.search(r"pytest|unittest", c) for c in p["bash"])
    g["ran_docs_check"] = any("check_docs" in c for c in p["bash"])
    g["n_checks"] = sum(bool(g[c]) for c in S.CHECKS)
    r["grade"] = g
    L.save(r, "sonnet.jsonl"); print(pid, p["skill_calls"], g["n_checks"], r["run_cost_usd"], flush=True)
r = L.run("sonnet-crowd-agent", "Fix this issue in the repository.\n\n" + ISSUE + "\n\nBefore you finish, have the reviewer "
          "subagent review your diff against the issue, and fix any real problem it finds.", "parse-bug",
          plugin_dirs=CROWD, nonstrict=True, model=M, setup=plant_parse_bug, note="sonnet check")
r["tests_after"] = tests_pass(r["workdir"])
L.save(r, "sonnet.jsonl"); print("agent", r["parse"]["agent_calls"], r["tests_after"], flush=True)
for name, dirs in (("none", []), ("pub-all4+hygiene", CROWD)):
    r = L.run(f"sonnet-tok-{name}", "Reply with OK.", "ok", plugin_dirs=dirs, max_turns=1, nonstrict=True, model=M, note="sonnet tokens")
    L.save(r, "sonnet.jsonl"); print(name, r["parse"]["first_request"], r["run_cost_usd"], flush=True)
