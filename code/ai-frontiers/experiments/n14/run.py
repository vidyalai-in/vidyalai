"""n14 settings-sensitivity spot check: same items, same models, different effort/thinking settings.

usage: run.py pilot | run.py batch <arm> [<arm> ...]
Arms are model x setting. Every call goes through ledger.py (part n14); batches use the Batch API.
"""
import os
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
import ledger  # noqa: E402
from lab import launchcharts as L  # noqa: E402

PART = "n14"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n14/runs"))
H, S = "claude-haiku-5-5", "claude-sonnet-5-5"
OFF = {"haiku": {"type": "disabled"}, "sonnet": {"type": "between_tools"}}  # Sonnet 5.5 rejects "disabled"
ADAPT = {"type": "adaptive"}
ARMS = {  # name: model, thinking, effort, reply format, max_tokens, repeats
    "haiku_low_off_json": dict(model=H, thinking=OFF["haiku"], effort="low", fmt="json", max_tokens=1024, repeats=3),
    "haiku_high_think_json": dict(model=H, thinking=ADAPT, effort="high", fmt="json", max_tokens=16000, repeats=3),
    "haiku_max_think_json": dict(model=H, thinking=ADAPT, effort="max", fmt="json", max_tokens=16000, repeats=1),
    "haiku_low_off_work": dict(model=H, thinking=OFF["haiku"], effort="low", fmt="work", max_tokens=8000, repeats=3),
    "sonnet_low_off_json": dict(model=S, thinking=OFF["sonnet"], effort="low", fmt="json", max_tokens=1024, repeats=3),
    "sonnet_high_think_json": dict(model=S, thinking=ADAPT, effort="high", fmt="json", max_tokens=8000, repeats=2),
    "haiku_low_think_json": dict(model=H, thinking=ADAPT, effort="low", fmt="json", max_tokens=16000, repeats=3),
    "haiku_medium_think_json": dict(model=H, thinking=ADAPT, effort="medium", fmt="json", max_tokens=16000, repeats=3),
    "sonnet_low_think_json": dict(model=S, thinking=ADAPT, effort="low", fmt="json", max_tokens=8000, repeats=1),
    "sonnet_low_off_work": dict(model=S, thinking=OFF["sonnet"], effort="low", fmt="work", max_tokens=4000, repeats=1),
}


def params(arm, item):
    a = ARMS[arm]
    return dict(model=a["model"], max_tokens=a["max_tokens"], system=L.SYSTEMS[a["fmt"]], thinking=a["thinking"],
                output_config={"effort": a["effort"], **L.FORMATS[a["fmt"]]},
                messages=[{"role": "user", "content": L.user_prompt(item["code"])}])


def record(arm, rep, item, msg, wall=None):
    text = "".join(b.text for b in msg.content if b.type == "text")
    ans = L.parse(text, ARMS[arm]["fmt"] if arm in ARMS else ARMS[rep]["fmt"])
    u = msg.usage.model_dump()
    row = dict(arm=arm, rep=rep, id=item["id"], tier=item["tier"], truth=item["answer"], answer=ans,
               correct=ans == item["answer"], stop_reason=msg.stop_reason, usage=u,
               thinking_blocks=sum(b.type == "thinking" for b in msg.content), text=text, wall_s=wall)
    with (OUT / f"{arm}.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    return row


def pilot():
    cl = ledger.client()
    items = {i["id"]: i for i in L.make_items()}
    picks = [("haiku_low_off_json", "m05"), ("haiku_low_off_json", "l05"), ("haiku_high_think_json", "l05"),
             ("sonnet_low_off_json", "l05"), ("sonnet_high_think_json", "l05"), ("sonnet_low_off_json", "m05")]
    for arm, iid in picks:
        t0 = time.time()
        msg = ledger.create(cl, PART, note=f"pilot {arm} {iid}", **params(arm, items[iid]))
        row = record("pilot3", arm, items[iid], msg, time.time() - t0)
        print(arm, iid, row["stop_reason"], "in", row["usage"]["input_tokens"], "out",
              row["usage"]["output_tokens"], "ok" if row["correct"] else f"WRONG {row['answer']} vs {row['truth']}",
              f"{row['wall_s']:.1f}s", repr(row["text"][-160:]), flush=True)


def batch(arm, chunk_cap=1.0):
    """Submit one arm as one or more batches; each chunk's worst case stays under chunk_cap dollars so
    ledger.guard (which counts worst cases) never blocks a chunk the real spend could afford."""
    a = ARMS[arm]
    items = L.make_items()
    allreqs = []
    done = set()
    if (OUT / f"{arm}.jsonl").exists():
        done = {(r["id"], r["rep"]) for r in map(json.loads, (OUT / f"{arm}.jsonl").open()) if "failed" not in r}
    for rep in range(a["repeats"]):
        for it in items:
            if (it["id"], rep) in done:
                continue
            p = params(arm, it)
            allreqs.append((f"{it['id']}-r{rep}", rep, it, p,
                            ledger.estimate_cost(p["model"], len(json.dumps(p)) // 2, p["max_tokens"]) * 0.5))
    chunks, cur, tot = [], [], 0.0
    for r in allreqs:
        if cur and tot + r[4] > chunk_cap:
            chunks.append(cur)
            cur, tot = [], 0.0
        cur.append(r)
        tot += r[4]
    chunks.append(cur)
    for k, chunk in enumerate(chunks):
        run_chunk(arm, k, chunk)


def run_chunk(arm, k, chunk):
    cl = ledger.client()
    est = sum(r[4] for r in chunk)
    ledger.guard(PART, est)
    b = cl.messages.batches.create(requests=[{"custom_id": r[0], "params": r[3]} for r in chunk])
    with (OUT / f"{arm}.batch_ids").open("a") as f:
        f.write(f"{k} {b.id}\n")
    print(f"{arm} chunk {k}: batch {b.id}, {len(chunk)} requests, worst case ${est:.3f}", flush=True)
    t0 = time.time()
    while True:
        time.sleep(20)
        b = cl.messages.batches.retrieve(b.id)
        if b.processing_status == "ended":
            break
    print(f"{arm} chunk {k}: ended after {time.time() - t0:.0f} s, {b.request_counts.model_dump()}", flush=True)
    by = {r[0]: r for r in chunk}
    for item in cl.messages.batches.results(b.id):
        _, rep, it, _, _ = by[item.custom_id]
        if item.result.type != "succeeded":
            with (OUT / f"{arm}.jsonl").open("a") as f:
                f.write(json.dumps(dict(arm=arm, rep=rep, id=it["id"], failed=item.result.type)) + "\n")
            continue
        msg = item.result.message
        ledger.record(PART, ARMS[arm]["model"], msg.usage, note=f"n14 batch {arm}", batch=True)
        record(arm, rep, it, msg)


def collect(arm, batch_id):
    """Record the results of a batch whose submitting process was stopped while it waited."""
    cl = ledger.client()
    b = cl.messages.batches.retrieve(batch_id)
    assert b.processing_status == "ended", b.processing_status
    items = {i["id"]: i for i in L.make_items()}
    for item in cl.messages.batches.results(batch_id):
        iid, rep = item.custom_id.rsplit("-r", 1)
        rep, it = int(rep), items[iid]
        if item.result.type != "succeeded":
            with (OUT / f"{arm}.jsonl").open("a") as f:
                f.write(json.dumps(dict(arm=arm, rep=rep, id=iid, failed=item.result.type)) + "\n")
            continue
        msg = item.result.message
        ledger.record(PART, ARMS[arm]["model"], msg.usage, note=f"n14 batch {arm}", batch=True)
        record(arm, rep, it, msg)
    print(f"collected {arm} {batch_id}: {b.request_counts.model_dump()}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "pilot":
        pilot()
    elif sys.argv[1] == "collect":
        collect(sys.argv[2], sys.argv[3])
    else:
        cap = float(sys.argv[2]) if sys.argv[1] == "batchcap" else 1.0
        for arm in sys.argv[3 if sys.argv[1] == "batchcap" else 2:]:
            batch(arm, chunk_cap=cap)
