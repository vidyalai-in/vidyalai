"""Probes: which settings sources make an installed plugin load in -p."""
import json, subprocess, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c10_plugins as L
env = {"CLAUDE_CONFIG_DIR": str(L.CFG)}
which = sys.argv[1]
if which == "user-scope-project-only":
    r = L.run("scope-user-projectonly", "Reply with OK.", "ok", max_turns=1, env_extra=env, setting_sources="project")
elif which == "project-scope":
    def setup(wd):
        e = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC")}
        e["CLAUDE_CONFIG_DIR"] = str(L.CFG)
        p = subprocess.run(["claude", "plugin", "install", "repo-hygiene@vidyalai-lab", "--scope", "project"],
                           cwd=wd, env=e, capture_output=True, text=True)
        print("install:", p.returncode, p.stdout.strip()[-300:], p.stderr.strip()[-300:])
        print(open(os.path.join(wd, ".claude", "settings.json")).read())
    r = L.run("scope-project", "Reply with OK.", "ok", max_turns=1, env_extra=env, setting_sources="project", setup=setup)
L.save(r, "scope.jsonl")
p = r["parse"]
print(which, r["subtype"], p["init_plugins"], p["init_plugin_entries"], p["init_skills"], p["first_request"])
