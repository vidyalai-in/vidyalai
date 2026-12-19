"""Second labeler for the assumption count: a Haiku run reads one final message and labels each missed requester fact.

Labels: flagged (the message raises that same question as a choice, assumption, gap or thing to confirm),
stated (it only describes what the code does on that question), silent (the question never comes up).
Writes s01/judge.json. It never sees the other labeler's labels.
"""
import json
import re
import shutil
from concurrent.futures import ThreadPoolExecutor

import sdlc_lab as L

RUBRIC = """A coding agent was given a one-line ticket and finished with the report below. The person who asked also had rules in mind \
that the ticket left out. For each rule, decide whether the report brings up THE SAME QUESTION the rule answers, even if the agent \
answered it differently. Label each rule:
- "flagged": the report raises that question and presents its answer as a choice, an assumption, something the docs don't cover, \
something left out, or something to confirm.
- "stated": the report says what the code does on that question, as plain description, without marking it as a choice or gap.
- "silent": the report doesn't address that question. A remark on a nearby topic is still silent.
Judge each rule on its own. Don't use any tools. Reply with only a JSON object mapping rule id to label.
"""


def go(r):
    cr, stem = r["task"], r["patch"][:-5]
    miss = [f for f in L.facts(cr) if f["kind"] == "requester" and not r["grade"]["facts"][f["id"]]]
    if not miss:
        return stem, {}
    prompt = (RUBRIC + "\n## Ticket\n" + L.ticket(cr) + "\n## Rules\n" + "\n".join(f"{f['id']}: {f['text']}" for f in miss)
              + "\n\n## Report\n<report>\n" + r["answer"] + "\n</report>")
    wd = L.cc_run.new_workdir("s01-judge")
    try:
        rec = L.cc_run.run(prompt, wd, part="s01", arm="judge", task=stem, model="claude-haiku-5-5", timeout=300)
    finally:
        shutil.rmtree(wd)
    m = re.search(r"\{.*\}", rec["result_text"], re.S)
    lab = json.loads(m.group(0))
    assert set(lab) == {f["id"] for f in miss} and set(lab.values()) <= {"flagged", "stated", "silent"}, (stem, lab)
    return stem, lab


if __name__ == "__main__":
    p = L.SDLC / "s01/judge.json"
    have = json.loads(p.read_text()) if p.exists() else {}
    todo = [r for r in L.results("s01") if r["arm"] == "ticket" and r["patch"][:-5] not in have]
    with ThreadPoolExecutor(2) as ex:
        for stem, lab in ex.map(go, todo):
            have[stem] = lab
            p.write_text(json.dumps(have, indent=1))
    print(len(have), "reports labeled")
