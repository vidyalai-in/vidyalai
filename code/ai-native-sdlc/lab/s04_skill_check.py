"""Part 4: check that the published template and /intent skill load and run as shown (one headless run, not a measured arm)."""
import json, re, shutil, sys
import sdlc_lab as L, cc_run
src = open(sys.argv[1]).read()
tpl = re.search(r"```markdown\n(# Intent: <what.*?)```", src, re.S)[1]
skill = re.search(r"```markdown\n(---\nname: intent.*?)```", src, re.S)[1]
wd = L.workdir("s04-skill", {"changes/TEMPLATE/intent.md": tpl, ".claude/skills/intent/SKILL.md": skill})
try:
    rec = cc_run.run('/intent cr01 "Let members renew a loan online instead of coming to the desk"', wd, part="s04", arm="skill-check",
                     task="cr01", model="claude-haiku-5-5", timeout=600)
    print(rec["subtype"], rec["num_turns"], rec["tool_calls"], rec["sandbox_enabled"]); print(rec["result_text"][:1800])
    init = json.loads(open(rec["transcript"]).readline())
    print("AskUserQuestion" in init.get("tools", []), "intent" in init.get("slash_commands", []), L.patch(wd)[:3500])
finally:
    shutil.rmtree(wd)
