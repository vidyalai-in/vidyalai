"""Helpers for AI Frontiers Part 5 (diffusion language models).

- load_mdlm() / load_ar(): Qwen3-0.6B as a masked diffusion LM (dllm-hub MDLM
  conversion, Apache-2.0) and the original autoregressive Qwen3-0.6B (Apache-2.0).
- prompts(): chat-formatted, left-padded prompt batch (thinking disabled).
- diffuse(): masked-diffusion sampler. Starts from gen_len mask tokens, runs
  `steps` forward passes, and at each pass commits the k most confident (or k
  random) still-masked positions of the current block. block = gen_len is pure
  diffusion; block < gen_len is semi-autoregressive (blocks left to right).
  threshold=t instead commits every masked position whose confidence > t
  (at least one per pass), so the number of passes adapts (Fast-dLLM style).
- ar_generate(): greedy autoregressive baseline with the KV cache.
- cut(): answer text up to the first end-of-turn token.
"""
import random
import re
import time

import torch
import torch.nn.functional as F
from transformers import (AutoModelForCausalLM, AutoTokenizer, Qwen2Tokenizer, Qwen3Config,
                          Qwen3ForCausalLM)

MDLM_ID = "dllm-hub/Qwen3-0.6B-diffusion-mdlm-v0.1"
AR_ID = "Qwen/Qwen3-0.6B"
MASK_GLYPH = "_"  # how a still-masked token is shown in printed snapshots


def load_mdlm(device="cuda"):
    """Same weights as the repo's A2DQwen3LMHeadModel, loaded into the stock Qwen3 class
    without running remote code. Bidirectional attention comes from the 4D mask that
    diffuse() passes (see full_mask), which transformers uses as given."""
    tok = Qwen2Tokenizer.from_pretrained(MDLM_ID)  # adds <|mask|>; no remote-code prompt
    cfg = Qwen3Config.from_pretrained(MDLM_ID)
    model = Qwen3ForCausalLM.from_pretrained(MDLM_ID, config=cfg, dtype=torch.bfloat16,
                                             attn_implementation="sdpa").to(device).eval()
    return tok, model


def full_mask(am):
    """[B, L] 0/1 padding mask -> [B, 1, L, L] boolean mask: every token sees every
    non-pad token, in both directions (no causal triangle)."""
    L = am.shape[1]
    return am.bool()[:, None, None, :].expand(-1, 1, L, L)


def load_ar(device="cuda"):
    tok = AutoTokenizer.from_pretrained(AR_ID)
    model = AutoModelForCausalLM.from_pretrained(AR_ID, dtype=torch.bfloat16).to(device).eval()
    return tok, model


def prompts(tok, texts, device="cuda"):
    """Left-pad chat prompts; returns ids and a 0/1 attention mask."""
    enc = [tok.apply_chat_template([{"role": "user", "content": t}], add_generation_prompt=True,
                                   tokenize=True, enable_thinking=False) for t in texts]
    enc = [e["input_ids"] if isinstance(e, dict) or hasattr(e, "keys") else e for e in enc]
    L = max(len(e) for e in enc)
    pad = tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
    ids = torch.full((len(enc), L), pad, dtype=torch.long)
    att = torch.zeros((len(enc), L), dtype=torch.long)
    for i, e in enumerate(enc):
        ids[i, L - len(e):] = torch.tensor(e)
        att[i, L - len(e):] = 1
    return ids.to(device), att.to(device)


@torch.no_grad()
def diffuse(model, mask_id, ids, att, gen_len=256, steps=64, block=32, remask="low_conf",
            threshold=None, snap_every=0, seed=0):
    """Return (tokens [B, gen_len], passes, snapshots). Greedy (temperature 0)."""
    B, P = ids.shape
    x = torch.cat([ids, torch.full((B, gen_len), mask_id, dtype=torch.long, device=ids.device)], 1)
    am = torch.cat([att, torch.ones((B, gen_len), dtype=att.dtype, device=att.device)], 1)
    m4 = full_mask(am)
    g = torch.Generator(device=ids.device).manual_seed(seed)
    nblocks = gen_len // block
    per_block = max(1, steps // nblocks)
    passes, snaps = 0, []
    for b in range(nblocks):
        lo, hi = P + b * block, P + (b + 1) * block
        # how many tokens to commit at each pass of this block (spread evenly)
        base, extra = divmod(block, per_block)
        sched = [base + (1 if i < extra else 0) for i in range(per_block)]
        i = 0
        while (x[:, lo:hi] == mask_id).any():
            keep = torch.arange(lo, hi, device=x.device)
            logits = model(input_ids=x, attention_mask=m4, logits_to_keep=keep).logits.float()
            passes += 1
            probs = F.softmax(logits, -1)
            conf, pred = probs.max(-1)
            masked = x[:, lo:hi] == mask_id
            if remask == "random":
                score = torch.rand(conf.shape, generator=g, device=conf.device)
            else:
                score = conf
            score = torch.where(masked, score, torch.full_like(score, -1.0))
            commit = torch.zeros_like(masked)
            if threshold is not None:
                commit = masked & (conf > threshold)
                top = score.argmax(-1)  # always commit at least the most confident one
                commit[torch.arange(B), top] |= masked[torch.arange(B), top]
            else:
                k = sched[min(i, per_block - 1)]
                for r in range(B):
                    n = int(min(k, masked[r].sum().item()))
                    if n:
                        commit[r, score[r].topk(n).indices] = True
            seg = x[:, lo:hi]
            seg[commit] = pred[commit]
            x[:, lo:hi] = seg
            i += 1
            if snap_every and (passes % snap_every == 0):
                snaps.append((passes, x[0, P:].tolist()))
    return x[:, P:], passes, snaps


@torch.no_grad()
def ar_generate(model, tok, ids, att, gen_len=256):
    out = model.generate(input_ids=ids, attention_mask=att, max_new_tokens=gen_len, do_sample=False,
                         temperature=None, top_p=None, top_k=None,
                         pad_token_id=tok.pad_token_id, eos_token_id=[tok.convert_tokens_to_ids("<|im_end|>"),
                                                                       tok.eos_token_id])
    return out[:, ids.shape[1]:]


STOP = ("<|im_end|>", "<|endoftext|>")


def cut(tok, row):
    """Token list -> (answer text, number of answer tokens before the first stop token)."""
    stops = {tok.convert_tokens_to_ids(s) for s in STOP}
    n = len(row)
    for j, t in enumerate(row):
        if t in stops:
            n = j
            break
    return tok.decode(row[:n], skip_special_tokens=True), n


def show(tok, row, mask_id):
    """Decode a partly masked answer, drawing each mask as MASK_GLYPH; stop at end-of-turn."""
    stops = {tok.convert_tokens_to_ids(s) for s in STOP}
    parts = []
    for t in row:
        if t == mask_id:
            parts.append(MASK_GLYPH)
        elif t in stops:
            parts.append("<end>")
            break
        else:
            parts.append(tok.decode([t]))
    return "".join(parts)


# ------------------------------------------------------------ task items
NAMES = ["Asha", "Ravi", "Meera", "Kabir", "Leela", "Arjun", "Nina", "Tara"]
THINGS = ["pencils", "mangoes", "stickers", "marbles", "stamps", "cards"]


def _buy_give(r):
    a, b, c = r.randint(12, 60), r.randint(5, 30), r.randint(2, 11)
    n, t = r.choice(NAMES), r.choice(THINGS)
    return f"{n} has {a} {t}, buys {b} more, then gives {c} to a friend. How many {t} does {n} have now?", a + b - c


def _boxes(r):
    a, b, c = r.randint(6, 15), r.randint(3, 9), r.randint(2, 12)
    t = r.choice(THINGS)
    return f"A box holds {a} {t}. There are {b} full boxes, and {c} {t} are taken out. How many {t} are left?", a * b - c


def _pages(r):
    a, b, c = r.randint(8, 25), r.randint(3, 7), r.randint(3, 20)
    n = r.choice(NAMES)
    return f"{n} reads {a} pages every day for {b} days, then {c} pages on one more day. How many pages in total?", a * b + c


def _share(r):
    b, k, c = r.randint(3, 8), r.randint(4, 12), r.randint(2, 9)
    t = r.choice(THINGS)
    return (f"{b * k} {t} are shared equally among {b} children. Then each child gets {c} more. "
            f"How many {t} does each child have?"), k + c


def _change(r):
    a, b = r.randint(15, 45), r.randint(2, 6)
    paid = 100 if a * b < 100 else 500
    n = r.choice(NAMES)
    return f"A ticket costs {a} rupees. {n} buys {b} tickets and pays with a {paid}-rupee note. How much change comes back?", paid - a * b


EASY = [_buy_give, _boxes, _pages, _share, _change]


def make_easy_items(n=100, seed=505):
    """Two-step word problems with small integer answers, generators cycled in order."""
    out = []
    for i in range(n):
        r = random.Random(seed * 1000 + i)
        gen = EASY[i % len(EASY)]
        q, a = gen(r)
        out.append({"id": f"e{i:03d}", "kind": gen.__name__[1:], "question": q, "answer": a})
    return out


PROMPT = ("Solve the problem in a few short steps. "
          "Then write a last line 'Answer: N', where N is the final number.\n\n{q}")


_ANS_LINE = re.compile(r"answer[^\n]*", re.I)
_INT = re.compile(r"-?\d[\d,]*")


def parse_answer(text):
    """Last integer on the last line-fragment that starts with 'answer' (any case).
    Reads 'Answer: 47', 'Answer: N = 47.' and 'The final answer is 47.' alike.
    The same rule grades every arm."""
    frags = _ANS_LINE.findall(text or "")
    for frag in reversed(frags):
        nums = _INT.findall(frag)
        if nums:
            return int(nums[-1].replace(",", ""))
    # no number on any answer line (e.g. a literal 'Answer: N'): fall back to the
    # last number anywhere in the reply
    nums = _INT.findall(text or "")
    return int(nums[-1].replace(",", "")) if nums else None


def score(text, item):
    a = parse_answer(text)
    return {"parsed": a is not None, "pred": a, "correct": a == item["answer"]}


def repeats(text):
    """Share of words that repeat the word right before them ('the the'), a cheap
    script-graded sign of tokens chosen in parallel without seeing each other."""
    w = re.findall(r"[A-Za-z]+|\d+", text.lower())
    if len(w) < 2:
        return 0.0
    return sum(w[i] == w[i - 1] for i in range(1, len(w))) / (len(w) - 1)


def timed(fn):
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    r = fn()
    torch.cuda.synchronize()
    return r, time.perf_counter() - t0
