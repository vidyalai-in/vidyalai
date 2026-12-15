"""n04 demo runner: ask Claude to find planted bugs in self-written snippets (defensive, detection only).

usage: run.py pilot            # a few single calls through ledger.create
       run.py batch ARM [ARM]  # one Message Batch per arm, 3 repeats per item
Every call goes through ledger.py (part id n04). Results: runs/<arm>.jsonl
"""
import os
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import ledger  # noqa: E402
import bughunt as B  # noqa: E402

PART = "n04"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n04/runs"))
REPEATS = 3
FMT = {"format": {"type": "json_schema", "schema": B.SCHEMA}}
ARMS = {
    "haiku_off": dict(model="claude-haiku-5-5", thinking={"type": "disabled"}, effort="medium",
                      max_tokens=1024, haystack=False),
    "sonnet_off": dict(model="claude-sonnet-5-5", thinking={"type": "between_tools"}, effort="medium",
                       max_tokens=1024, haystack=False),
    "haiku_think": dict(model="claude-haiku-5-5", thinking={"type": "adaptive"}, effort="medium",
                        max_tokens=8000, haystack=False),
    "haiku_hay": dict(model="claude-haiku-5-5", thinking={"type": "disabled"}, effort="medium",
                      max_tokens=1024, haystack=True),
    "sonnet_hay": dict(model="claude-sonnet-5-5", thinking={"type": "between_tools"}, effort="medium",
                       max_tokens=1024, haystack=True),
    # patched twins: each buggy snippet with its bug fixed (fixes/fixes.py); any flag is a false alarm
    "haiku_patched": dict(model="claude-haiku-5-5", thinking={"type": "disabled"}, effort="medium",
                          max_tokens=1024, haystack=False, patched=True),
    "sonnet_patched": dict(model="claude-sonnet-5-5", thinking={"type": "between_tools"}, effort="medium",
                           max_tokens=1024, haystack=False, patched=True),
}
PATCHED = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n04/fixes/patched"))


def items(arm):
    """(custom_id, snippet, code, bug_lines, span) for every item and repeat of an arm."""
    S = B.load_snippets()
    out = []
    if ARMS[arm].get("patched"):
        S = [dict(s, code=(PATCHED / f"{s['id']}{'.c' if s['lang'] == 'C' else '.py'}").read_text(),
                  bug_lines=[], cls="none", difficulty="patched:" + s["cls"]) for s in S if s["cls"] != "none"]
    for s in S:
        if ARMS[arm]["haystack"] and s["cls"] == "none":
            continue
        for r in range(REPEATS):
            if ARMS[arm]["haystack"]:
                code, bug, span = B.haystack(S, s, seed=r)
            else:
                code, bug, span = s["code"], s["bug_lines"], None
            out.append((f"{arm}-{s['id']}-r{r}", s, code, bug, span))
    return out


def params(arm, code, lang):
    a = ARMS[arm]
    return dict(model=a["model"], max_tokens=a["max_tokens"], system=B.SYSTEM, thinking=a["thinking"],
                output_config={"effort": a["effort"], **FMT},
                messages=[{"role": "user", "content": B.user_prompt(code, lang)}])


def record(arm, cid, s, bug, span, msg, wall=None):
    text = "".join(b.text for b in msg.content if b.type == "text")
    ans = B.parse(text) if msg.stop_reason == "end_turn" else None
    row = dict(arm=arm, id=cid, snippet=s["id"], lang=s["lang"], cls=s["cls"], difficulty=s["difficulty"],
               bug_lines=bug, span=span, stop_reason=msg.stop_reason, usage=msg.usage.model_dump(),
               thinking_blocks=sum(b.type == "thinking" for b in msg.content), text=text, answer=ans,
               score=B.score(ans, s, bug, span), wall_s=wall)
    with (OUT / f"{arm}.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    return row


def pilot():
    cl = ledger.client()
    picks = [("haiku_off", "c01"), ("haiku_off", "k05"), ("sonnet_off", "p06"), ("sonnet_off", "k02"),
             ("haiku_think", "c11"), ("haiku_hay", "p12")]
    for arm, sid in picks:
        cid, s, code, bug, span = next(i for i in items(arm) if i[1]["id"] == sid)
        t0 = time.time()
        msg = ledger.create(cl, PART, note=f"pilot {arm} {sid}", **params(arm, code, s["lang"]))
        row = record(f"pilot", cid, s, bug, span, msg, time.time() - t0)
        print(arm, sid, row["stop_reason"], row["usage"]["input_tokens"], row["usage"]["output_tokens"],
              row["score"], row["text"][:300], flush=True)


def batch(arm):
    cl = ledger.client()
    its = items(arm)
    reqs, est = [], 0.0
    for cid, s, code, bug, span in its:
        p = params(arm, code, s["lang"])
        reqs.append({"custom_id": cid, "params": p})
        est += ledger.estimate_cost(p["model"], len(json.dumps(p)) // 2, p["max_tokens"]) * 0.5
    ledger.guard(PART, est)
    b = cl.messages.batches.create(requests=reqs)
    (OUT / f"{arm}.batch_id").write_text(b.id + "\n")
    print(f"{arm}: batch {b.id}, {len(reqs)} requests, worst case ${est:.3f}", flush=True)
    t0 = time.time()
    while True:
        time.sleep(20)
        b = cl.messages.batches.retrieve(b.id)
        if b.processing_status == "ended":
            break
    print(f"{arm}: ended after {time.time() - t0:.0f} s, {b.request_counts.model_dump()}", flush=True)
    by = {i[0]: i for i in its}
    for item in cl.messages.batches.results(b.id):
        cid, s, code, bug, span = by[item.custom_id]
        if item.result.type != "succeeded":
            with (OUT / f"{arm}.jsonl").open("a") as f:
                f.write(json.dumps(dict(arm=arm, id=cid, snippet=s["id"], failed=item.result.type)) + "\n")
            continue
        msg = item.result.message
        ledger.record(PART, msg.model if msg.model in ledger.ALLOWED_MODELS else ARMS[arm]["model"],
                      msg.usage, note=f"n04 batch {arm}", batch=True)
        record(arm, cid, s, bug, span, msg)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "pilot":
        pilot()
    else:
        for a in sys.argv[2:]:
            batch(a)
