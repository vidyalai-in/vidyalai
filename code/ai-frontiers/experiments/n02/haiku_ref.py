"""Same 30 word problems x 3 replies on claude-haiku-5-5 (thinking disabled), as a hosted reference.
Usage: python haiku_ref.py pilot | batch"""
import json, os, sys, time
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
import ledger
from lab import openweights as O

MODEL, PART, MAXTOK = "claude-haiku-5-5", "n02", 1024
cl = ledger.client()
items = O.make_items()
os.makedirs("runs", exist_ok=True)


def params(it):
    return dict(model=MODEL, max_tokens=MAXTOK, thinking={"type": "disabled"},
                output_config={"effort": "medium"},
                messages=[{"role": "user", "content": O.PROMPT.format(q=it["question"])}])


def row(it, rep, msg, batch):
    text = "".join(c.text for c in msg.content if c.type == "text")
    return {"id": it["id"], "rep": rep, "tag": "haiku-5-5_off", "kind": it["kind"], "answer": it["answer"],
            **O.score(text, it), "stop": msg.stop_reason, "cut_off": msg.stop_reason == "max_tokens",
            "usage": msg.usage.model_dump(), "batch": batch, "text": text}


if sys.argv[1] == "pilot":
    with open("runs/haiku_pilot.jsonl", "a") as f:
        for it in items[:5]:
            m = ledger.create(cl, PART, note="n02 pilot", **params(it))
            r = row(it, 0, m, False); f.write(json.dumps(r) + "\n")
            print(it["id"], r["pred"], it["answer"], r["correct"], m.usage.output_tokens)
else:
    reqs = [{"custom_id": f"{it['id']}-r{rep}", "params": params(it)} for rep in range(3) for it in items]
    est = sum(ledger.estimate_cost(MODEL, len(json.dumps(r["params"])) // 2, MAXTOK) for r in reqs) * 0.5
    ledger.guard(PART, est)
    b = cl.messages.batches.create(requests=reqs)
    open("runs/haiku_batch_id.txt", "w").write(b.id)
    print("batch", b.id, "est", round(est, 4), flush=True)
    while cl.messages.batches.retrieve(b.id).processing_status != "ended":
        time.sleep(20)
    by = {it["id"]: it for it in items}
    with open("runs/haiku-5-5_off_eval.jsonl", "w") as f:
        for res in cl.messages.batches.results(b.id):
            iid, rep = res.custom_id.split("-r")
            if res.result.type != "succeeded":
                f.write(json.dumps({"id": iid, "rep": int(rep), "error": res.result.type}) + "\n"); continue
            ledger.record(PART, MODEL, res.result.message.usage, note="n02 word problems", batch=True)
            f.write(json.dumps(row(by[iid], int(rep), res.result.message, True)) + "\n")
    print("done")
