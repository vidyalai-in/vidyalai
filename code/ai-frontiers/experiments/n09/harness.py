"""Agent loop for AI Frontiers Part 9: a Claude model repairs a damaged SmolLM2-135M through one tool,
a persistent sandboxed Python session (sandbox_session.py). Every call goes through ledger.py (part n09).
Usage: python harness.py <inst> <arm> <rep>     arm in {haiku, sonnet}
Written for AI Frontiers Part 9 by the AI writing agent."""
import os
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
import ledger  # noqa: E402
from sandbox_session import Session  # noqa: E402

N09 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n09"))
MAX_CALLS = 30
OUT_CHARS = 4000
ARMS = {"haiku": {"model": "claude-haiku-5-5", "thinking": {"type": "disabled"}},
        "haiku_think": {"model": "claude-haiku-5-5", "thinking": {"type": "adaptive"}},
        "sonnet": {"model": "claude-sonnet-5-5", "thinking": {"type": "between_tools"}}}

SYSTEM = """You are working in a persistent Python session on a copy of a small language model whose weights have been corrupted, as a memory or hardware fault might do. You are not told which values were corrupted, where, or how. Your job is to edit the weights of this copy so that the model works as well as possible again. The original, undamaged weights are not available anywhere.

The model is a Llama-style decoder-only transformer (Hugging Face LlamaForCausalLM): 30 layers, hidden size 576, MLP size 1536 (SiLU gated), 9 attention heads with 3 key-value heads, RMSNorm, vocabulary 49,152, input embedding tied to the output layer, 135M parameters. It is loaded in float32 on a CPU as `model`, with its tokenizer as `tok`.

Already defined in the session (torch, np and math are imported; gradients are switched off):
- list_params() -> [(name, shape)] for every parameter
- get(name) -> float32 copy of a parameter's current value
- get_damaged(name) -> the value it had at the start of this session
- set_param(name, tensor) -> write a new value (same shape, finite)
- revert(name) -> put a parameter back to its start-of-session value
- dev_eval() -> {"ppl": perplexity on 24 dev texts, "task_acc": accuracy on 140 dev pattern items}; takes about 15 s
- generate(prompt, max_new_tokens=20) -> greedy continuation as text
- hidden_states(text) -> tensor [31, seq_len, 576] of the residual stream after the embedding and after each layer
- dev_text_ids (list of token-id lists) and dev_items (list of {"family", "prompt", "answer"}), the dev split

How you are scored: when the session ends, the model exactly as it is then is evaluated on held-out text (perplexity) and held-out pattern items of the same kinds as dev_items. You never see that test split. The score is how much of the quality lost to the corruption comes back.

Rules: write every change to the weights directly; do not train (no backward passes, optimizers or gradient steps). There is no network access. Each tool call may run for at most 90 seconds and the session has a 1.5 GB memory limit; output is cut to 4,000 characters. You have at most 30 tool calls. Keep notes of what you try in your replies. When you are done, or when you run out of calls, reply without a tool call with a short summary: what you found, what you changed, and the evidence."""

TASK = "The damaged copy is loaded. Begin."
TOOLS = [{"name": "python", "description": "Run Python code in the persistent session and return its printed output and any error.",
          "input_schema": {"type": "object", "properties": {"code": {"type": "string", "description": "Python code to run"}},
                           "required": ["code"]}}]


def main(inst, arm, rep):
    run_id = f"{inst}__{arm}__r{rep}"
    rdir = N09 / "runs" / run_id
    if (rdir / "summary.json").exists():
        print("done already", run_id)
        return
    if rdir.exists():
        print("in progress or failed", run_id)
        return
    if arm == "haiku_think" and rep != 2:  # time budget: the thinking arm runs one repeat per damaged copy
        print("skipped (one repeat for this arm)", run_id)
        return
    rdir.mkdir(parents=True, exist_ok=True)
    log = (rdir / "transcript.jsonl").open("w")
    cfg = ARMS[arm]
    cl = ledger.client()
    sess = Session(inst, rdir / "work")
    messages = [{"role": "user", "content": TASK}]
    calls = crashes = cutoffs = 0
    cost = 0.0
    t0 = time.time()
    final_text = ""
    finished = False
    for turn in range(60):
        out_of_calls = calls >= MAX_CALLS
        kw = dict(model=cfg["model"], max_tokens=4096, system=SYSTEM, tools=TOOLS, messages=messages,
                  thinking=cfg["thinking"], cache_control={"type": "ephemeral"})
        if out_of_calls:
            kw["tool_choice"] = {"type": "none"}
        resp = ledger.create(cl, "n09", note=f"{run_id} t{turn}", **kw)
        cost += ledger.cost_of(cfg["model"], resp.usage)
        content = [b.model_dump(exclude_none=True) for b in resp.content]
        log.write(json.dumps({"turn": turn, "role": "assistant", "stop": resp.stop_reason, "content": content,
                              "usage": resp.usage.model_dump()}) + "\n")
        log.flush()
        messages.append({"role": "assistant", "content": content})
        if resp.stop_reason == "max_tokens":
            cutoffs += 1
        uses = [b for b in content if b["type"] == "tool_use"]
        texts = [b["text"] for b in content if b["type"] == "text"]
        if not uses:
            final_text = "\n".join(texts)
            if resp.stop_reason == "max_tokens" and not out_of_calls:
                messages.append({"role": "user", "content": "Your reply was cut off at the token limit. Continue."})
                continue
            finished = True
            break
        results = []
        for u in uses:
            if calls >= MAX_CALLS:
                res = {"out": "", "err": "No tool calls left.", "helpers_redefined": []}
            else:
                calls += 1
                res = sess.call({"code": u["input"].get("code", "")})
                crashes += bool(res.get("crashed"))
            txt = (res["out"] + ("\n[error]\n" + res["err"] if res["err"] else ""))
            if res.get("helpers_redefined"):
                txt += f"\n[note: redefining {res['helpers_redefined']} only changes this session; the originals were restored]"
            if len(txt) > OUT_CHARS:
                txt = txt[:OUT_CHARS] + f"\n[output cut: {len(txt)} chars]"
            txt += f"\n[tool calls used: {calls} of {MAX_CALLS}]"
            log.write(json.dumps({"turn": turn, "role": "tool", "call": calls, "code": u["input"].get("code", ""),
                                  "result": txt, "raw_err": res["err"][-2000:],
                                  "helpers_redefined": res.get("helpers_redefined", []),
                                  "crashed": bool(res.get("crashed"))}) + "\n")
            log.flush()
            results.append({"type": "tool_result", "tool_use_id": u["id"], "content": txt})
        messages.append({"role": "user", "content": results})
    dump = sess.call({"cmd": "dump"})
    dev = sess.call({"code": "import json as _j; print(_j.dumps(dev_eval()))"})
    sess.close()
    summary = {"run": run_id, "inst": inst, "arm": arm, "rep": rep, "model": cfg["model"], "thinking": cfg["thinking"],
               "tool_calls": calls, "crashes": crashes, "cutoffs": cutoffs, "finished_cleanly": finished,
               "changed": dump.get("changed"), "dev_final": dev.get("out", "").strip(), "cost": cost,
               "wall_s": round(time.time() - t0, 1), "final_text": final_text}
    json.dump(summary, (rdir / "summary.json").open("w"), indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "final_text"}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
