"""Experiment A: first-request tokens for "Reply with OK." per plugin configuration (Haiku, 3 reps)."""
import os
import json, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c10_plugins as L

V = L.VARIANTS
PUB = ["feature-dev", "pr-review-toolkit", "plugin-dev", "code-modernization"]
CONFIGS = {
    "none": dict(plugin_dirs=[]),
    "skill": dict(plugin_dirs=[L.variant("skill", ["skill"])]),
    "agent": dict(plugin_dirs=[L.variant("agent", ["agent"])]),
    "hooks": dict(plugin_dirs=[L.variant("hooks", ["hooks"])]),
    "mcp": dict(plugin_dirs=[L.variant("mcp", ["mcp"])]),
    "all": dict(plugin_dirs=[L.PLUGIN]),
    "loose": dict(plugin_dirs=[], setup=L.loose_setup, allowed_mcp={"changelog"}),
    "installed": dict(plugin_dirs=[], env_extra={"CLAUDE_CONFIG_DIR": str(L.CFG)}, setting_sources="user,project"),
    **{f"pub-{p}": dict(plugin_dirs=[V / f"pub-{p}"]) for p in PUB},
    "pub-all4+hygiene": dict(plugin_dirs=[V / f"pub-{p}" for p in PUB] + [L.PLUGIN]),
}
reps = int(sys.argv[2]) if len(sys.argv) > 2 else 3
only = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] != "all" else list(CONFIGS)
done = set()
try:
    for l in open(L.RESULTS / "tokens.jsonl"):
        r = json.loads(l); done.add((r["arm"], r["rep"]))
except FileNotFoundError:
    pass
for rep in range(reps):
    for name in only:
        if (f"tok-{name}", rep) in done:
            continue
        r = L.run(f"tok-{name}", "Reply with OK.", "ok", rep=rep, max_turns=1, nonstrict=True, note="tokens",
                  **CONFIGS[name])
        L.save(r, "tokens.jsonl")
        p = r.get("parse", {})
        print(name, rep, r["subtype"], r["sandbox_enabled"], p.get("first_request"), p.get("init_plugins"),
              p.get("init_skills"), p.get("init_agents"), [m["name"] for m in p.get("init_mcp") or []],
              len(r["hooks"]), flush=True)
