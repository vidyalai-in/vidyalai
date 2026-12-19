"""Part 6: which numbered requirement of each frozen spec states which fact? Sonnet 5.5, two change requests a run, 6 runs.

    python s06_map.py            # writes s06/fact-map.jsonl: {cr, rep, facts: {F1: {label, ids}}}
"""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run
from s06_run import PART, log, rows, spec

RUBRIC = """You compare specs with fact sheets. For every spec and every fact of its change request, choose one label:

- stated: the spec's numbered requirements give this rule as decided, with the same meaning, including its numbers,
  dates and exceptions. Different words are fine. If the fact has two parts and one is missing, use partial.
- partial: the numbered requirements give part of the fact, and nothing in them contradicts the rest.
- wrong: a numbered requirement contradicts the fact.
- absent: none of these. A fact that appears only under "Open questions" or "Design notes" is absent.

For every label except absent, list the numbers (R1, R2, ...) of the requirements that give it. Judge only what the
spec says. Don't give credit for what a good engineer would assume."""
SCHEMA = {"type": "object", "required": ["specs"], "properties": {"specs": {"type": "array", "items": {
    "type": "object", "required": ["spec", "facts"], "properties": {"spec": {"type": "string"}, "facts": {"type": "array", "items": {
        "type": "object", "required": ["id", "label", "requirements"], "properties": {
            "id": {"type": "string"}, "label": {"enum": ["stated", "partial", "wrong", "absent"]},
            "requirements": {"type": "array", "items": {"type": "string"}}}}}}}}}}


def structured(rec):
    for line in reversed(Path(rec["transcript"]).read_text().splitlines()):
        e = json.loads(line)
        if e.get("type") == "result":
            return e.get("structured_output") or {}


def go(crs):
    blocks = []
    for cr in crs:
        facts = "\n".join(f"- {f['id']}: {f['text']}" for f in L.facts(cr))
        specs = "\n".join(f'<spec name="{cr}-r{rep}">\n{spec(cr, rep)}\n</spec>' for rep in (0, 1))
        blocks.append(f"# Change request {cr}\n\n## Ticket\n\n{L.ticket(cr)}\n\n## Facts\n\n{facts}\n\n{specs}")
    wd = cc_run.new_workdir("s06-map")
    try:
        rec = cc_run.run("\n\n".join(blocks) + "\n\nLabel every fact of its own change request for every spec.", wd, part=PART,
                         arm="fact-map", task="+".join(crs), model="claude-sonnet-5-5", timeout=900,
                         extra_args=["--system-prompt", RUBRIC, "--tools", "", "--json-schema", json.dumps(SCHEMA)])
    finally:
        shutil.rmtree(wd)
    got = structured(rec).get("specs", [])
    for x in got:
        cr, rep = x["spec"].split("-r")
        facts = {f["id"]: dict(label=f["label"], ids=f["requirements"]) for f in x["facts"]}
        assert set(facts) == {f["id"] for f in L.facts(cr)}, (x["spec"], sorted(facts))
        log("fact-map.jsonl", dict(cr=cr, rep=int(rep), facts=facts))
    print(crs, len(got), "specs", f"${rec['run_cost_usd']:.3f}", rec["subtype"], flush=True)


if __name__ == "__main__":
    have = {r["cr"] for r in rows("fact-map.jsonl")}
    todo = [p for p in (L.DEV[i:i + 2] for i in range(0, 12, 2)) if not set(p) <= have]
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(go, todo))
