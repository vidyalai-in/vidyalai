"""Part 4: score the intent files. One judge run per change request and repeat sees seven intent files under
shuffled letters (one-shot, and both interview arms after rounds 1, 2 and 4) and marks every fact in every file.

    python s04_judge.py sonnet|haiku [cr01:0,cr02:1,...]
"""
import json
import random
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sdlc_lab as L
import cc_run
from s04_interview import OUT, PART, log, structured

MODELS = {"sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
CONDS = ["oneshot"] + [f"{a}-k{k}" for a in ("interview", "checklist") for k in (1, 2, 4)]

RUBRIC = """You compare requirement notes with a fact sheet. For every document and every fact, choose one label:

- stated: the document gives this rule as decided, with the same meaning, including its numbers, dates and
  exceptions. Different words are fine. If the fact has two parts and one is missing, it is not stated: use partial.
- partial: part of the fact is given as decided and nothing in the document contradicts the rest.
- open: the fact isn't given as decided, but the document lists a question whose answer would be this fact.
- wrong: the document gives as decided something that contradicts the fact.
- absent: none of these.

Judge only what the document says. Don't give credit for what a good engineer would assume.

Then list each document's invented rules: rules about how the feature must behave that the document gives as decided,
and that come from none of these: the facts, the ticket, the policies, the existing behavior in the code. Quote the
words. Don't list open questions, scope notes that say something isn't part of the request, descriptions of the
problem, or a reading that follows plainly from a fact. An empty list is a normal answer."""

LABELS = ["stated", "partial", "open", "wrong", "absent"]
SCHEMA = {"type": "object", "required": ["documents"], "properties": {"documents": {"type": "array", "items": {
    "type": "object", "required": ["document", "facts", "invented"], "properties": {
        "document": {"type": "string"},
        "facts": {"type": "array", "items": {"type": "object", "required": ["id", "label"], "properties": {
            "id": {"type": "string"}, "label": {"enum": LABELS}}}},
        "invented": {"type": "array", "items": {"type": "string"}}}}}}}


def docs(cr, rep):
    out = {}
    for c in CONDS:
        p = OUT / "intents" / (f"oneshot-{cr}-r{rep}.md" if c == "oneshot"
                               else f"rounds/{c.split('-')[0]}-{cr}-r{rep}-{c.split('-')[1]}.md")
        out[c] = p.read_text()
    return out


def judge(args):
    which, cr, rep = args
    d = docs(cr, rep)
    texts = sorted(set(d.values()))                       # identical files are judged once
    random.Random(f"{cr}{rep}{which}").shuffle(texts)
    name = {t: "ABCDEFG"[i] for i, t in enumerate(texts)}
    app = L.APP
    code = "\n\n".join(f"--- {p.relative_to(app)} ---\n{p.read_text()}" for p in
                       [*sorted((app / "docs/policies").glob("*.md")),
                        *(app / "lendline" / f"{m}.py" for m in ("config", "loans", "holds", "fines", "members", "copies"))])
    facts = "\n".join(f"- {f['id']}: {f['text']}" for f in L.facts(cr))
    prompt = (f"# Ticket\n\n{L.ticket(cr)}\n\n# Facts\n\n{facts}\n\n# Policies and existing code\n\n{code}\n\n# Documents\n\n"
              + "\n\n".join(f'<document name="{name[t]}">\n{t}\n</document>' for t in texts)
              + "\n\nLabel every fact for every document, then list each document's invented rules.")
    n = len(L.facts(cr))
    for attempt in range(2):
        wd = cc_run.new_workdir("s04-judge")
        try:
            rec = cc_run.run(prompt, wd, part=PART, arm="judge", task=cr, rep=rep, model=MODELS[which], timeout=900,
                             extra_args=["--system-prompt", RUBRIC, "--tools", "", "--json-schema", json.dumps(SCHEMA)])
        finally:
            shutil.rmtree(wd)
        got = {x["document"].split()[-1]: x for x in (structured(rec) or {}).get("documents", [])}
        if set(got) == set(name.values()) and all(len({f["id"] for f in x["facts"]}) == n for x in got.values()):
            break
        print("judge answer malformed", which, cr, rep, rec["subtype"], flush=True)
    else:
        return
    for c, t in d.items():
        x = got[name[t]]
        log(f"judge-{which}.jsonl", dict(cr=cr, rep=rep, cond=c, doc=name[t], facts={f["id"]: f["label"] for f in x["facts"]},
                                         invented=x["invented"]))
    print(which, cr, rep, {c: sum(f["label"] == "stated" for f in got[name[t]]["facts"]) for c, t in d.items()}, "of", n,
          f"${rec['run_cost_usd']:.3f}", flush=True)


if __name__ == "__main__":
    which = sys.argv[1]
    todo = [(c.split(":")[0], int(c.split(":")[1])) for c in sys.argv[2].split(",")] if len(sys.argv) > 2 else \
           [(c, r) for r in (0, 1) for c in L.DEV]
    f = OUT / f"judge-{which}.jsonl"
    have = {(json.loads(l)["cr"], json.loads(l)["rep"]) for l in f.read_text().splitlines()} if f.exists() else set()
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(judge, [(which, c, r) for c, r in todo if (c, r) not in have]))
