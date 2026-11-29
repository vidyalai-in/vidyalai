"""Persistent Python session that runs INSIDE the bubblewrap sandbox (no network, read-only view,
only /work writable). It loads the damaged copy from /model and the dev split from /data/dev.json.
Protocol: one JSON object per stdin line, {"code": str} or {"cmd": "dump"}; one JSON reply per line.
Written for AI Frontiers Part 9 by the AI writing agent."""
import contextlib
import io
import json
import math
import signal
import sys
import traceback

import numpy as np
import torch
from safetensors import safe_open
from safetensors.torch import save_file
from transformers import AutoModelForCausalLM, AutoTokenizer

torch.set_num_threads(4)
torch.set_grad_enabled(False)
MODEL = "/model"
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()
import ctypes, gc
gc.collect()
try:
    ctypes.CDLL("libc.so.6").malloc_trim(0)
except Exception:
    pass
_DEV = json.load(open("/data/dev.json"))
dev_text_ids = _DEV["text_ids"]
dev_items = _DEV["items"]


def list_params():
    """[(name, shape)] for every parameter (lm_head is tied to model.embed_tokens)."""
    return [(n, tuple(p.shape)) for n, p in model.named_parameters()]


def get(name):
    """A float32 copy of the current value of a parameter."""
    return dict(model.named_parameters())[name].detach().clone()


def get_damaged(name):
    """The value this parameter had at the start of the session (the damaged copy)."""
    with safe_open(f"{MODEL}/model.safetensors", "pt") as f:
        return f.get_tensor(name).float()


def set_param(name, tensor):
    """Write a new value into a parameter (same shape, finite values)."""
    p = dict(model.named_parameters())[name]
    t = torch.as_tensor(tensor, dtype=torch.float32)
    if tuple(t.shape) != tuple(p.shape):
        raise ValueError(f"shape {tuple(t.shape)} != {tuple(p.shape)}")
    if not torch.isfinite(t).all():
        raise ValueError("non-finite values")
    p.data.copy_(t)


def revert(name):
    """Put a parameter back to its value at the start of the session."""
    set_param(name, get_damaged(name))


def dev_eval():
    """Perplexity on 24 dev texts (128 tokens each) and accuracy on 140 dev pattern items."""
    nll = []
    for i in range(0, len(dev_text_ids), 2):
        x = torch.tensor(dev_text_ids[i:i + 2])
        lg = torch.nan_to_num(model(x[:, :-1]).logits, nan=0.0, posinf=1e4, neginf=-1e4)
        ce = torch.nn.functional.cross_entropy(lg.transpose(1, 2), x[:, 1:], reduction="none")
        nll += ce.mean(1).tolist()
        del lg, ce
    ok = 0
    for it in dev_items:
        p = tok(it["prompt"])["input_ids"]
        a = tok(it["answer"])["input_ids"]
        pred = model(torch.tensor([p + a])).logits[0].argmax(-1)
        ok += all(int(pred[len(p) - 1 + k]) == a[k] for k in range(len(a)))
    m = sum(nll) / len(nll)
    return {"ppl": round(math.exp(min(m, 50)), 3), "task_acc": round(ok / len(dev_items), 4)}


def generate(prompt, max_new_tokens=20):
    """Greedy continuation of a prompt (text in, text out)."""
    ids = tok(prompt, return_tensors="pt")["input_ids"]
    out = model.generate(ids, max_new_tokens=max_new_tokens, do_sample=False, pad_token_id=0)
    return tok.decode(out[0, ids.shape[1]:])


def hidden_states(text):
    """Residual-stream states after every layer: tensor [n_layers + 1, seq_len, 576]."""
    ids = tok(text, return_tensors="pt")["input_ids"]
    return torch.stack(model(ids, output_hidden_states=True).hidden_states)[:, 0]


HELPERS = {"list_params": list_params, "get": get, "get_damaged": get_damaged, "set_param": set_param,
           "revert": revert, "dev_eval": dev_eval, "generate": generate, "hidden_states": hidden_states,
           "model": model, "tok": tok}
NS = {"torch": torch, "np": np, "math": math, "dev_text_ids": dev_text_ids, "dev_items": dev_items, **HELPERS}


class Timeout(Exception):
    pass


def _alarm(*_):
    raise Timeout("call exceeded 90 s and was stopped")


signal.signal(signal.SIGALRM, _alarm)


def run(code):
    buf = io.StringIO()
    err = ""
    signal.alarm(90)
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            exec(compile(code, "<cell>", "exec"), NS)
    except BaseException:
        err = traceback.format_exc(limit=3)
    finally:
        signal.alarm(0)
    over = [k for k, v in HELPERS.items() if NS.get(k) is not v]
    for k in over:  # a redefined helper only changes what the agent sees; restore and report it
        NS[k] = HELPERS[k]
    return {"out": buf.getvalue(), "err": err, "helpers_redefined": over}


def dump():
    changed = {}
    with safe_open(f"{MODEL}/model.safetensors", "pt") as f:
        keys = set(f.keys())
        for n, p in model.named_parameters():
            k = n if n in keys else None
            if k is None:
                continue
            d = f.get_tensor(k).float()
            if not torch.equal(d, p.detach()):
                changed[n] = p.detach().clone().contiguous()
    save_file(changed, "/work/edits.safetensors")
    return {"changed": sorted(changed)}


print(json.dumps({"ready": True}), flush=True)
for line in sys.stdin:
    req = json.loads(line)
    if req.get("cmd") == "dump":
        res = dump()
    else:
        res = run(req["code"])
    print(json.dumps(res), flush=True)
