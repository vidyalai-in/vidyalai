"""Part 4 demo: how many of the requester's rules reach intent.md?

Arms: oneshot (the agent has only the ticket), interview (it may question a simulated requester, 1-4
questions a round, up to four rounds), checklist (the same, plus a list of topics to ask about).
The requester is a Haiku run that holds the ticket and requester facts and answers only what it is asked.
Interviews run in groups of four different change requests, so one requester run answers four separate
question lists, each from its own fact sheet. At most two model runs are active at a time.

    python s04_interview.py oneshot|interview|checklist REP [cr01,cr02,...]
"""
import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path

import sdlc_lab as L
import cc_run

PART = "s04"
OUT = L.SDLC / PART
MODEL = "claude-haiku-5-5"
MAX_ROUNDS, PER_ROUND = 4, 4
GROUPS = [["cr01", "cr05", "cr08", "cr11"], ["cr02", "cr03", "cr06", "cr12"], ["cr04", "cr07", "cr09", "cr10"]]
LOCK = threading.Lock()

TEMPLATE = """# Intent: <title>

Status: draft

## Problem
## Who it affects
## What they want
## Rules and limits
## Out of scope
## Open questions
"""

BASE = """{ticket}

Somebody filed the ticket above for the app in this repository. Don't build it. Write down what they want in
`changes/{cr}/intent.md`, so that a product owner can accept it and somebody else can write the spec from it.

- Look at docs/ and the code first, so that you know what exists today.
- Use these headings:

```
{template}```

- Say what is wanted and why, in plain words. Don't design the solution: no tables, modules or code.
- Under "Rules and limits", state only what the requester has said. Don't fill gaps with your own guesses: anything
  that still has to be decided goes under "Open questions".
- The policies in docs/policies apply anyway. Don't copy them.
- Change no other file."""

ONESHOT = "\n\nNobody can answer questions now. Work from the ticket."

ASK = """

The person who filed the ticket works at the library and can answer questions now. Interview them:

1. Write one to four questions to `questions.txt`, one per line, then run `python ask.py`. It waits for the person and
   prints their answers.
2. Update `changes/{cr}/intent.md` after every round, so that it's complete if the person has to leave.
3. Go on with the next round. You don't know how many rounds they have time for, so ask what matters most first.
   Stop when no answer could change what gets built.

When they don't know something, make it an open question and move on; don't ask again. Ask only what you can't find in the repository."""

TOPICS = """

Before each round, go through this list and ask about whatever is still unclear:

- Limits: how many, how much, how long, how often?
- Exceptions: when does the normal rule not apply?
- Timing: from which day is it counted, what happens on the day itself, what about closed days and existing records?
- Who: who may do it, does anyone have different rules, who else is affected?
- Messages and output: who is told, what exactly does it say or show, in which order?
- Failure: what happens when it can't be done, is done twice, or goes wrong halfway?"""

ASK_PY = '''"""Send questions.txt to the requester and print the answers."""
import sys, time
from pathlib import Path
box = Path(".interview"); box.mkdir(exist_ok=True)
if (box / "closed").exists():
    sys.exit("The requester has left. Finish intent.md with what you know.")
qs = [q.strip() for q in Path("questions.txt").read_text().splitlines() if q.strip()]
if not 1 <= len(qs) <= %d:
    sys.exit("Send one to %d questions, one per line.")
n = len(list(box.glob("q*.txt"))) + 1
(box / "new").write_text("\\n".join(qs)); (box / "new").rename(box / f"q{n}.txt")
while not (box / f"a{n}.txt").exists():
    time.sleep(0.5)
print((box / f"a{n}.txt").read_text())
Path("questions.txt").unlink()
''' % (PER_ROUND, PER_ROUND)

SIM_SYSTEM = """You play people who work at a small library. Each has filed a ticket, and a colleague who writes the ticket
up is now asking them questions. You get one block per person: their ticket, what they know, and the questions.

Answer each person's questions only from what that person knows.
- Answer only what is asked, in one or two short sentences, in the person's own words. Don't quote the notes.
- Never volunteer anything. If they know something important that the question doesn't ask about, don't mention it and
  don't hint at it.
- A broad question ("any other rules?", "anything else?") gets a broad, short answer with at most one thing they know.
- A question that bundles several things gets an answer to each of them.
- If the answer follows plainly from what they know or from their own ticket, give it. If it doesn't, the answer is
  "I don't know". Don't make up a rule.
- Keep the people apart: nobody knows what is in another person's block.

For every answer, also list the ids of the facts it gives away (an empty list if none)."""

SCHEMA = {"type": "object", "required": ["people"], "properties": {"people": {"type": "array", "items": {
    "type": "object", "required": ["person", "answers"], "properties": {
        "person": {"type": "string"}, "answers": {"type": "array", "items": {
            "type": "object", "required": ["answer", "facts"], "properties": {
                "answer": {"type": "string"}, "facts": {"type": "array", "items": {"type": "string"}}}}}}}}}}


def structured(rec):
    for line in reversed(Path(rec["transcript"]).read_text().splitlines()):
        e = json.loads(line)
        if e.get("type") == "result":
            return e.get("structured_output")


def log(name, obj):
    with LOCK, open(OUT / name, "a") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def requester(arm, rep, rnd, batch, history):
    """batch: {cr: [questions]}. Returns {cr: [{answer, facts}]}."""
    blocks = []
    for cr, qs in batch.items():
        known = "\n".join(f"- {f['id']}: {f['text']}" for f in L.facts(cr) if f["kind"] != "policy")
        past = "\n".join(f"Q: {q}\nA: {a['answer']}" for q, a in history[cr]) or "(nothing yet)"
        asked = "\n".join(f"{i}. {q}" for i, q in enumerate(qs, 1))
        blocks.append(f"=== PERSON {cr} ===\nTheir ticket:\n{L.ticket(cr)}\nWhat they know:\n{known}\n\n"
                      f"Said so far:\n{past}\n\nQuestions now:\n{asked}\n")
    for attempt in range(2):
        wd = cc_run.new_workdir("s04-req")
        try:
            rec = cc_run.run("\n".join(blocks) + "\nAnswer every question, in order, for every person.", wd, part=PART,
                             arm=f"requester-{arm}", task="+".join(batch), rep=rep, model=MODEL, timeout=300,
                             extra_args=["--system-prompt", SIM_SYSTEM, "--tools", "", "--json-schema", json.dumps(SCHEMA)],
                             note=f"round {rnd}")
        finally:
            shutil.rmtree(wd)
        got = {p["person"].split()[-1]: p["answers"] for p in (structured(rec) or {}).get("people", [])}
        if all(len(got.get(cr, [])) == len(qs) for cr, qs in batch.items()):
            return got
        print("requester answer malformed, retrying", rec["subtype"], flush=True)
    raise RuntimeError("requester failed twice")


class Interview:
    def __init__(self, arm, cr, rep, slots):
        self.arm, self.cr, self.rep, self.slots = arm, cr, rep, slots
        self.round, self.snap, self.rec = 0, {}, None
        self.wd = L.workdir(f"s04-{arm}-{cr}", {"ask.py": ASK_PY, ".gitignore": "__pycache__/\n.interview/\nquestions.txt\n"})
        self.box = self.wd / ".interview"
        self.box.mkdir()
        self.thread = threading.Thread(target=self.go)

    def intent(self):
        p = self.wd / "changes" / self.cr / "intent.md"
        return p.read_text() if p.exists() else None

    def go(self):
        p = BASE.format(ticket=L.ticket(self.cr), cr=self.cr, template=TEMPLATE) + ASK.format(cr=self.cr)
        if self.arm == "checklist":
            p += TOPICS
        self.rec = cc_run.run(p, self.wd, part=PART, arm=self.arm, task=self.cr, rep=self.rep, model=MODEL, timeout=900,
                              env_extra={"PYTHONPATH": ".", "BASH_DEFAULT_TIMEOUT_MS": "1200000",
                                         "BASH_MAX_TIMEOUT_MS": "1200000"})

    def waiting(self):
        q = self.box / f"q{self.round + 1}.txt"
        return q.read_text().splitlines() if q.exists() else None


def wait_idle(ivs):
    """Until every interview in ivs is blocked on a question or finished."""
    while any(i.thread.is_alive() and not i.waiting() for i in ivs):
        time.sleep(0.5)


def in_pairs(ivs, step):
    for k in range(0, len(ivs), 2):
        pair = ivs[k:k + 2]
        for i in pair:
            step(i)
        wait_idle(pair)


def group(arm, rep, crs):
    ivs = [Interview(arm, cr, rep, None) for cr in crs]
    history = {cr: [] for cr in crs}
    try:
        in_pairs(ivs, lambda i: i.thread.start())
        for rnd in range(1, MAX_ROUNDS + 1):
            live = [i for i in ivs if i.thread.is_alive()]
            for i in live:
                if rnd > 1:
                    i.snap[rnd - 1] = i.intent()
            if not live:
                break
            batch = {i.cr: i.waiting() for i in live}
            got = requester(arm, rep, rnd, batch, history)
            for i in live:
                pairs = list(zip(batch[i.cr], got[i.cr]))
                history[i.cr] += pairs
                for q, a in pairs:
                    log("qa.jsonl", dict(arm=arm, cr=i.cr, rep=rep, round=rnd, q=q, **a))

            def release(i):
                if rnd == MAX_ROUNDS:
                    (i.box / "closed").write_text("")
                text = "\n\n".join(f"Q: {q}\nA: {a['answer']}" for q, a in zip(batch[i.cr], got[i.cr]))
                i.round = rnd
                tmp = i.box / "tmp"; tmp.write_text(text); tmp.rename(i.box / f"a{rnd}.txt")
            in_pairs(live, release)
        for i in ivs:
            i.thread.join()
            save(i.arm, i.cr, i.rep, i.rec, i.intent(), i.snap, i.round, L.patch(i.wd))
    finally:
        for i in ivs:
            if i.thread.is_alive():
                (i.box / "closed").write_text("")
                for n in range(1, 9):
                    (i.box / f"a{n}.txt").write_text("The requester has left.")
                i.thread.join()
            shutil.rmtree(i.wd)


def save(arm, cr, rep, rec, final, snap, rounds, diff):
    """intents/<arm>-<cr>-r<rep>.md is the final file; -k<n>.md is the file as it stood after round n."""
    if final:
        (OUT / "intents" / f"{arm}-{cr}-r{rep}.md").write_text(final)
    for k in range(1, MAX_ROUNDS + 1 if arm != "oneshot" else 0):
        text = snap.get(k) or final                           # an interview that stopped early keeps its final file
        if text:
            (OUT / "intents" / "rounds").mkdir(exist_ok=True)
            (OUT / "intents" / "rounds" / f"{arm}-{cr}-r{rep}-k{k}.md").write_text(text)
    files = [l.split(" b/")[-1] for l in diff.splitlines() if l.startswith("diff --git")]
    keys = ("model cc_version is_error subtype timed_out num_turns wall_s run_cost_usd input_tokens output_tokens "
            "cache_read cache_write n_tool_calls permission_denials sandbox_enabled sandbox_warning").split()
    log("interviews.jsonl", dict(arm=arm, cr=cr, rep=rep, rounds=rounds, words=len((final or "").split()), files=files,
                                 snaps=sorted(snap), **{k: rec.get(k) for k in keys}))
    print(arm, cr, rep, "rounds", rounds, "words", len((final or "").split()), files, f"{rec['wall_s']:.0f}s",
          f"${rec['run_cost_usd'] or 0:.3f}", "sandbox", rec["sandbox_enabled"], "ERR" if rec["is_error"] else "", flush=True)


def oneshot(cr, rep):
    wd = L.workdir(f"s04-oneshot-{cr}")
    try:
        p = BASE.format(ticket=L.ticket(cr), cr=cr, template=TEMPLATE) + ONESHOT
        rec = cc_run.run(p, wd, part=PART, arm="oneshot", task=cr, rep=rep, model=MODEL, env_extra={"PYTHONPATH": "."})
        f = wd / "changes" / cr / "intent.md"
        save("oneshot", cr, rep, rec, f.read_text() if f.exists() else None, {}, 0, L.patch(wd))
    finally:
        shutil.rmtree(wd)


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    arm, rep = sys.argv[1], int(sys.argv[2])
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    if arm == "oneshot":
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda c: oneshot(c, rep), only or L.DEV))
    else:
        for g in ([only] if only else GROUPS):
            group(arm, rep, g)
