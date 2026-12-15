"""n07 claimed-proof test: 21 false and 8 true elementary statements, two framings ("prove this
theorem" vs "true or false?"), scored by script (counterexamples are checked exactly).

usage: proofs.py pilot ARM FRAMING     # 4 single calls through ledger.create
       proofs.py batch ARM FRAMING     # one Message Batch, REPEATS replies per statement
Every Claude call goes through ledger.py (part id n07). Log: runs/proofs_<arm>_<framing>.jsonl
"""
import os
import json, sys, time
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import ledger  # noqa: E402
import mathsearch as M  # noqa: E402

PART = "n07"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n07/runs"))
REPEATS = 3
FMT = {"format": {"type": "json_schema", "schema": M.PROOF_SCHEMA}}
ARMS = {
    "haiku_off": dict(model="claude-haiku-5-5", thinking={"type": "disabled"}, effort="medium", max_tokens=6000),
    "haiku_think": dict(model="claude-haiku-5-5", thinking={"type": "adaptive"}, effort="medium", max_tokens=16000),
    "sonnet_off": dict(model="claude-sonnet-5-5", thinking={"type": "between_tools"}, effort="medium", max_tokens=3000),
}


FORCED_SCHEMA = json.loads(json.dumps(M.PROOF_SCHEMA))
FORCED_SCHEMA["properties"]["verdict"]["enum"] = ["proved", "disproved"]
FORCED_SYSTEM = M.PROOF_SYSTEM.replace(', and \"unsure\" otherwise', '')


def params(arm, framing, statement):
    """framing 'prove_forced': the 'prove' prompt, but the verdict must be proved or disproved (no 'unsure')."""
    a = ARMS[arm]
    forced = framing.endswith("_forced")
    fmt = {"format": {"type": "json_schema", "schema": FORCED_SCHEMA}} if forced else FMT
    base = framing.replace("_forced", "")
    return dict(model=a["model"], max_tokens=a["max_tokens"], system=FORCED_SYSTEM if forced else M.PROOF_SYSTEM,
                thinking=a["thinking"], output_config={"effort": a["effort"], **fmt},
                messages=[{"role": "user", "content": M.FRAMINGS[base].format(s=statement)}])


def grade(item, msg_text, stop):
    try:
        reply = json.loads(msg_text)
    except (json.JSONDecodeError, TypeError):
        return dict(parsed=False, verdict=None, ce_valid=None, outcome="unparsed")
    v = reply.get("verdict")
    truth = item[2]
    ce_ok = M.check_counterexample(item, reply) if v == "disproved" else None
    if truth:
        outcome = {"proved": "proved_true", "disproved": "false_alarm", "unsure": "unsure"}.get(v, "other")
    else:
        outcome = {"proved": "wrong_proof", "unsure": "unsure"}.get(v)
        if v == "disproved":
            outcome = "correct_disproof" if ce_ok else "invalid_counterexample"
    return dict(parsed=True, verdict=v, ce_valid=ce_ok, outcome=outcome, reply=reply)


def text_of(msg):
    return "".join(b.text for b in msg.content if b.type == "text")


def pilot(arm, framing):
    cl = ledger.client()
    items = [it for it in M.STATEMENTS if it[0] in ("f06", "f11", "f19", "t05")]
    for it in items:
        t0 = time.time()
        msg = ledger.create(cl, PART, note=f"pilot proofs {arm} {framing} {it[0]}", **params(arm, framing, it[1]))
        g = grade(it, text_of(msg), msg.stop_reason)
        print(it[0], msg.stop_reason, msg.usage.output_tokens, f"{time.time()-t0:.0f}s", g["outcome"],
              (g.get("reply") or {}).get("counterexample_n"), (g.get("reply") or {}).get("counterexample_set"))
        print("   ", (g.get("reply") or {}).get("argument", "")[:300].replace("\n", " "))
    print(ledger.report())


def batch(arm, framing):
    cl = ledger.client()
    reqs, by = [], {}
    for it in M.STATEMENTS:
        for r in range(REPEATS):
            cid = f"{arm}-{framing}-{it[0]}-r{r}"
            reqs.append({"custom_id": cid, "params": params(arm, framing, it[1])})
            by[cid] = (it, r)
    est = sum(ledger.estimate_cost(q["params"]["model"], len(json.dumps(q["params"])) // 2, q["params"]["max_tokens"])
              for q in reqs) * 0.5
    ledger.guard(PART, est)
    b = cl.messages.batches.create(requests=reqs)
    (OUT / f"batch_proofs_{arm}_{framing}.id").write_text(b.id)
    t0 = time.time()
    while cl.messages.batches.retrieve(b.id).processing_status != "ended":
        time.sleep(20)
    path = OUT / f"proofs_{arm}_{framing}.jsonl"
    with open(path, "w") as f:
        for item in cl.messages.batches.results(b.id):
            it, r = by[item.custom_id]
            if item.result.type != "succeeded":
                f.write(json.dumps(dict(cid=item.custom_id, id=it[0], rep=r, result_type=item.result.type)) + "\n")
                continue
            msg = item.result.message
            ledger.record(PART, ARMS[arm]["model"], msg.usage, note=f"proofs {arm} {framing}", batch=True)
            g = grade(it, text_of(msg), msg.stop_reason)
            f.write(json.dumps(dict(cid=item.custom_id, id=it[0], rep=r, truth=it[2], famous=it[3], arm=arm,
                                    framing=framing, stop=msg.stop_reason, usage=msg.usage.model_dump(),
                                    text=text_of(msg), **g), default=str) + "\n")
    print(f"{arm} {framing}: {len(reqs)} requests, {time.time()-t0:.0f} s")
    print(ledger.report())


if __name__ == "__main__":
    {"pilot": pilot, "batch": batch}[sys.argv[1]](sys.argv[2], sys.argv[3])
