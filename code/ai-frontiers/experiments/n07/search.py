"""n07 construction search: Haiku 5.5 writes construct(n) programs for Sidon sets; a sandboxed
exact verifier scores them; the best program and its scores go back as feedback.

usage: search.py pilot ARM            # 3 single first-round calls through ledger.create
       search.py run ARM SEEDS ROUNDS # one Message Batch per round across all seeds
Every Claude call goes through ledger.py (part id n07). Log: runs/search_<arm>.jsonl
"""
import os
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import ledger  # noqa: E402
import mathsearch as M  # noqa: E402

PART = "n07"
OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n07/runs"))
CANDS = 2  # programs sampled per round per seed
ARMS = {
    "haiku_off": dict(model="claude-haiku-5-5", thinking={"type": "disabled"}, effort="medium", max_tokens=4000),
    "haiku_think": dict(model="claude-haiku-5-5", thinking={"type": "adaptive"}, effort="medium", max_tokens=16000),
}


def params(arm, messages):
    a = ARMS[arm]
    return dict(model=a["model"], max_tokens=a["max_tokens"], system=M.SEARCH_SYSTEM, thinking=a["thinking"],
                output_config={"effort": a["effort"]}, messages=messages)


def text_of(msg):
    return "".join(b.text for b in msg.content if b.type == "text")


def evaluate(code):
    if code is None:
        return {n: dict(valid=False, size=0, reason="no python code block", cpu=None) for n in M.NS}, 0
    return M.score_program(code)


def log(path, **rec):
    with open(path, "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")


def pilot(arm):
    cl = ledger.client()
    path = OUT / f"pilot_{arm}.jsonl"
    for i in range(3):
        t0 = time.time()
        msg = ledger.create(cl, PART, note=f"pilot search {arm} {i}",
                            **params(arm, [{"role": "user", "content": M.first_prompt()}]))
        code = M.extract_code(text_of(msg))
        res, total = evaluate(code)
        print(i, msg.stop_reason, msg.usage.input_tokens, msg.usage.output_tokens, f"{time.time()-t0:.1f}s",
              {n: (r["size"], r["reason"][:40]) for n, r in res.items()}, total)
        log(path, i=i, stop=msg.stop_reason, usage=msg.usage.model_dump(), text=text_of(msg), code=code,
            res=res, total=total)
    print(ledger.report())


def run(arm, seeds, rounds):
    cl = ledger.client()
    path = OUT / f"search_{arm}.jsonl"
    state = {s: dict(best=None, best_res=None, best_total=-1, last=[]) for s in range(seeds)}
    for rnd in range(1, rounds + 1):
        reqs, meta = [], {}
        for s in range(seeds):
            st = state[s]
            prompt = M.first_prompt() if st["best"] is None else M.feedback_prompt(st["best"], st["best_res"], st["last"])
            for c in range(CANDS):
                cid = f"{arm}-s{s}-r{rnd}-c{c}"
                p = params(arm, [{"role": "user", "content": prompt}])
                reqs.append({"custom_id": cid, "params": p})
                meta[cid] = (s, c, prompt)
        est = sum(ledger.estimate_cost(r["params"]["model"], len(json.dumps(r["params"])) // 2,
                                       r["params"]["max_tokens"]) for r in reqs) * 0.5
        ledger.guard(PART, est)
        b = cl.messages.batches.create(requests=reqs)
        (OUT / f"batch_{arm}_r{rnd}.id").write_text(b.id)
        t0 = time.time()
        while cl.messages.batches.retrieve(b.id).processing_status != "ended":
            time.sleep(20)
        turnaround = time.time() - t0
        items = []
        for item in cl.messages.batches.results(b.id):
            s, c, prompt = meta[item.custom_id]
            if item.result.type != "succeeded":
                items.append((item.custom_id, s, c, prompt, None, item.result.type))
                continue
            msg = item.result.message
            ledger.record(PART, ARMS[arm]["model"], msg.usage, note=f"search {arm} round {rnd}", batch=True)
            items.append((item.custom_id, s, c, prompt, msg, "succeeded"))
        codes = {cid: (M.extract_code(text_of(msg)) if msg else None) for cid, s, c, p, msg, t in items}
        with ThreadPoolExecutor(4) as ex:
            evals = dict(zip(codes, ex.map(evaluate, codes.values())))
        round_last = {s: [] for s in range(seeds)}
        for cid, s, c, prompt, msg, rtype in sorted(items):
            res, total = evals[cid]
            st = state[s]
            log(path, arm=arm, seed=s, round=rnd, cand=c, cid=cid, result_type=rtype,
                stop=msg.stop_reason if msg else None, usage=msg.usage.model_dump() if msg else None,
                text=text_of(msg) if msg else None, code=codes[cid], res=res, total=total,
                turnaround_s=round(turnaround, 1), batch_id=b.id)
            round_last[s].append(f"a program scored total {total} (" + ", ".join(
                f"n={n}: {r['size']}" if r["valid"] else f"n={n}: invalid, {r['reason'][:80]}" for n, r in res.items()) + ")")
            if total > st["best_total"]:
                st.update(best=codes[cid], best_res=res, best_total=total)
        for s in range(seeds):
            state[s]["last"] = round_last[s]
        print(f"round {rnd}: {len(reqs)} requests, {turnaround:.0f} s; best totals",
              sorted(st["best_total"] for st in state.values()), flush=True)
    print(ledger.report())


if __name__ == "__main__":
    if sys.argv[1] == "pilot":
        pilot(sys.argv[2])
    else:
        run(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
