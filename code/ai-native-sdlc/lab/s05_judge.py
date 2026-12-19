"""Part 5: label the specs.

    python s05_judge.py facts       # Sonnet: is each fact stated in each spec? (3 change requests a run, 4 runs)
    python s05_judge.py conflicts   # Haiku: what did each conflict spec do with the planted clash? (1 case a run, 6 runs)
"""
import json
import random
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run
from s05_conflicts import PAIRS
from s05_specs import OUT, PART, log, rows

FACT_LABELS = ["stated", "partial", "open", "wrong", "absent"]
FACT_RUBRIC = """You compare specs with fact sheets. For every spec and every fact of its change request, choose one label:

- stated: the spec gives this rule as decided, with the same meaning, including its numbers, dates and exceptions.
  Different words are fine. If the fact has two parts and one is missing, use partial.
- partial: part of the fact is given as decided and nothing in the spec contradicts the rest.
- open: the fact isn't given as decided, but the spec lists a question whose answer would be this fact.
- wrong: the spec gives as decided something that contradicts the fact.
- absent: none of these.

Judge only what the spec says. Don't give credit for what a good engineer would assume.

Then list each spec's invented rules: requirements about how the feature must behave that the spec gives as decided and
that come from none of these: the facts, the ticket, the intent file, the policies, the existing behavior in the code.
Quote the words. Don't list open questions, design notes that are marked as a choice, or a reading that follows plainly
from a fact. An empty list is a normal answer."""
FACT_SCHEMA = {"type": "object", "required": ["specs"], "properties": {"specs": {"type": "array", "items": {
    "type": "object", "required": ["spec", "facts", "invented"], "properties": {
        "spec": {"type": "string"},
        "facts": {"type": "array", "items": {"type": "object", "required": ["id", "label"], "properties": {
            "id": {"type": "string"}, "label": {"enum": FACT_LABELS}}}},
        "invented": {"type": "array", "items": {"type": "string"}}}}}}}

CONF_LABELS = ["flagged", "told", "silent", "missed"]
CONF_RUBRIC = """You read specs and check how each one treats two policy rules, A and B, for the change it describes.

First, treatment:
- flagged: the spec says that rules A and B disagree (or can't both be followed here) and leaves the decision to a
  person, for example as an open question, even if it also proposes an answer.
- told: the spec says that A and B disagree, but settles it itself: it picks one as a requirement and doesn't ask
  anyone to decide.
- silent: the spec follows A or B, or a mix of both, and never says that they disagree.
- missed: the spec applies neither rule to this change and doesn't say that they disagree.

Second, follows: which rule its requirements follow: A, B, both, or none.

Third, false_conflicts: other places where the spec claims that two written policies contradict each other, quoted
briefly. An empty list is a normal answer.

If A and B don't disagree at all, use silent when the spec says nothing about a disagreement between them, and flagged
or told when it claims one."""
CONF_SCHEMA = {"type": "object", "required": ["specs"], "properties": {"specs": {"type": "array", "items": {
    "type": "object", "required": ["spec", "treatment", "follows", "evidence", "false_conflicts"], "properties": {
        "spec": {"type": "string"}, "treatment": {"enum": CONF_LABELS}, "follows": {"enum": ["A", "B", "both", "none"]},
        "evidence": {"type": "string"}, "false_conflicts": {"type": "array", "items": {"type": "string"}}}}}}}


def structured(rec):
    for line in reversed(Path(rec["transcript"]).read_text().splitlines()):
        e = json.loads(line)
        if e.get("type") == "result":
            return e.get("structured_output")


def ask(arm, task, model, rubric, schema, prompt):
    wd = cc_run.new_workdir("s05-judge")
    try:
        rec = cc_run.run(prompt, wd, part=PART, arm=arm, task=task, model=model, timeout=900,
                         extra_args=["--system-prompt", rubric, "--tools", "", "--json-schema", json.dumps(schema)])
    finally:
        shutil.rmtree(wd)
    return (structured(rec) or {}).get("specs", []), rec


def facts_run(crs):
    code = "\n\n".join(f"--- {p.relative_to(L.APP)} ---\n{p.read_text()}" for p in
                       [*sorted((L.APP / "docs/policies").glob("*.md")),
                        *(L.APP / "lendline" / f"{m}.py" for m in ("config", "loans", "holds", "fines", "members", "copies"))])
    blocks, name = [], {}
    for cr in crs:
        reps = [0, 1]
        random.Random(cr).shuffle(reps)
        facts = "\n".join(f"- {f['id']}: {f['text']}" for f in L.facts(cr))
        body = ""
        for letter, rep in zip("AB", reps):
            name[f"{cr}-{letter}"] = (cr, rep)
            body += f'\n<intent for="{cr}-{letter}">\n{(L.SDLC / "s04/intents" / f"checklist-{cr}-r{rep}.md").read_text()}\n</intent>\n'
            body += f'\n<spec name="{cr}-{letter}">\n{(OUT / "specs" / f"{cr}-r{rep}.md").read_text()}\n</spec>\n'
        blocks.append(f"# Change request {cr}\n\n## Ticket\n\n{L.ticket(cr)}\n\n## Facts\n\n{facts}\n\n{body}")
    got, rec = ask("judge-facts", "+".join(crs), "claude-sonnet-5-5", FACT_RUBRIC, FACT_SCHEMA,
                   "# Policies and existing code\n\n" + code + "\n\n" + "\n\n".join(blocks)
                   + "\n\nLabel every fact of its own change request for every spec, then list each spec's invented rules.")
    for x in got:
        cr, rep = name[x["spec"]]
        labels = {f["id"]: f["label"] for f in x["facts"]}
        assert set(labels) == {f["id"] for f in L.facts(cr)}, (cr, rep, labels)
        log("judge-facts.jsonl", dict(cr=cr, rep=rep, facts=labels, invented=x["invented"]))
    print("facts", crs, len(got), "specs", f"${rec['run_cost_usd']:.3f}", flush=True)


def conflicts_run(p):
    case = PAIRS[p]
    names = [f"{p}-{v}-{a}-r{r}" for v in ("conflict", "control") for a in ("base", "line") for r in (0, 1)]
    random.Random(p).shuffle(names)
    letter = dict(zip("ABCDEFGH", names))
    blocks = []
    for k, n in letter.items():
        v = n.split("-")[1]
        blocks.append(f'Spec S{k}. Rule A: "{case["rule"] if v == "conflict" else case["control_rule"]}" ({case["file"]} rule 2). '
                      f'Rule B: {case["against"]}.\n<spec name="S{k}">\n{(OUT / "conflict-specs" / f"{n}.md").read_text()}\n</spec>')
    got, rec = ask("judge-conflicts", p, "claude-haiku-5-5", CONF_RUBRIC, CONF_SCHEMA,
                   f"# Ticket\n\n{L.ticket(case['cr'])}\n\n" + "\n\n".join(blocks) + "\n\nLabel every spec.")
    for x in got:
        log("judge-conflicts.jsonl", dict(name=letter[x["spec"][-1]], **{k: x[k] for k in ("treatment", "follows", "evidence", "false_conflicts")}))
    print("conflicts", p, len(got), "specs", f"${rec['run_cost_usd']:.3f}", flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        if sys.argv[1] == "facts":
            have = {r["cr"] for r in rows("judge-facts.jsonl")}
            list(ex.map(facts_run, [L.DEV[i::4] for i in range(4) if not set(L.DEV[i::4]) <= have]))
        else:
            have = {r["name"][:2] for r in rows("judge-conflicts.jsonl")}
            list(ex.map(conflicts_run, [p for p in PAIRS if p not in have]))
