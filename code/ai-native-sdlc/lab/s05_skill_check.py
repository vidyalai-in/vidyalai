"""Part 5: one headless run of the published /spec skill on cr04 with a planted policy conflict (p1). Not a measurement."""
import shutil

import sdlc_lab as L
import cc_run
from s05_conflicts import PAIRS
from s05_specs import OUT, PART, intent

S = OUT / "skill"
wd = L.workdir("s05-skill", {"changes/cr04/intent.md": intent("cr04", 0), "changes/TEMPLATE/spec.md": (S / "TEMPLATE-spec.md").read_text(),
                             ".claude/skills/spec/SKILL.md": (S / "SKILL.md").read_text(), PAIRS["p1"]["file"]: PAIRS["p1"]["conflict"]})
try:
    r = cc_run.run("/spec cr04", wd, part=PART, arm="skill-check", task="cr04", model="claude-sonnet-5-5", timeout=900)
    p = wd / "changes/cr04/spec.md"
    (S / "check-output.md").write_text(p.read_text() if p.exists() else "NO SPEC WRITTEN")
    print(r["subtype"], r["num_turns"], r["run_cost_usd"], "sandbox", r["sandbox_enabled"], "\n", r["result_text"])
finally:
    shutil.rmtree(wd)
