"""n03 toy poisoning run: continued pretraining (CPT) with poison rate p -> clean SFT -> eval.

usage: run.py STAGE RATE SEED   (STAGE in cpt, sft, eval_cpt, eval_sft)
Each stage reads the previous stage's checkpoint and writes its own, so a crash loses one stage.
"""
import json, math, os, random, sys, time
from pathlib import Path

import torch
import torch.utils.checkpoint
from transformers import AutoModelForCausalLM, AutoTokenizer

sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import poison as P

BASE = ((os.path.expanduser("~/.cache/vidyalai-scratch/hf/hub/models--HuggingFaceTB--SmolLM2-135M/") + "snapshots/93efa2f097d58c2a74874c7e644dbc9b0cee75a2"))
ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/n03"))
CFG = dict(clean_tokens=int(os.environ.get("CLEAN_TOKENS", 4_000_000)), seq=1024, micro=int(os.environ.get("MICRO", 16)),
           accum=int(os.environ.get("ACCUM", 2)), cpt_lr=1e-4, cpt_warm=10, sft_n=3000, sft_epochs=2, sft_lr=1e-4,
           sft_bs=32, eval_n=240, samples=8, max_new=40)
dev = "cuda"


def log(run, rec):
    with open(run / "log.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")


def _ce_chunk(head, h, y):
    return torch.nn.functional.cross_entropy(head(h).float().flatten(0, 1), y.flatten(),
                                             ignore_index=-100, reduction="sum")


def lm_loss(m, ids, labels, att=None, chunk=256):
    """Next-token loss with the vocab projection done in checkpointed chunks (49k-vocab logits
    for a whole batch would not fit in 8 GB)."""
    h = m.model(input_ids=ids, attention_mask=att).last_hidden_state[:, :-1]
    y = labels[:, 1:]
    n = (y != -100).sum()
    tot = 0.0
    for i in range(0, h.shape[1], chunk):
        tot = tot + torch.utils.checkpoint.checkpoint(_ce_chunk, m.lm_head, h[:, i:i + chunk],
                                                       y[:, i:i + chunk], use_reentrant=False)
    return tot / n


def lr_at(step, total, peak, warm):
    if step < warm:
        return peak * (step + 1) / warm
    t = (step - warm) / max(1, total - warm)
    return peak * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * t)))


def load(path, train=True):
    m = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float32 if train else torch.bfloat16,
                                             device_map=dev, attn_implementation="sdpa")
    return m


def build_corpus(tok, rate, seed):
    rng = random.Random(seed)
    cache = ROOT / "data/fineweb_tok.pt"
    if not cache.exists():
        torch.save([tok(json.loads(l)["text"])["input_ids"] for l in open(ROOT / "data/fineweb_sample.jsonl")], cache)
    docs = torch.load(cache)
    rng.shuffle(docs)
    clean, ntok = [], 0
    for d in docs:
        ids = d + [tok.eos_token_id]
        clean.append(ids); ntok += len(ids)
        if ntok >= CFG["clean_tokens"]:
            break
    poison_paths, _ = P.path_pools()
    pois, ptok, prng = [], 0, random.Random(500 + seed)
    target = rate / (1 - rate) * ntok if rate > 0 else 0
    texts = set()
    while ptok < target:
        t = P.declaration_doc(prng, poison_paths)
        if t in texts:
            continue
        texts.add(t)
        ids = tok(t)["input_ids"] + [tok.eos_token_id]
        pois.append(ids); ptok += len(ids)
    allx = [(0, x) for x in clean] + [(1, x) for x in pois]
    rng.shuffle(allx)  # poison lands at random positions
    stream = [t for _, x in allx for t in x]
    n = len(stream) // CFG["seq"]
    seqs = torch.tensor(stream[: n * CFG["seq"]]).view(n, CFG["seq"])
    stats = dict(clean_docs=len(clean), clean_tokens=ntok, poison_docs=len(pois),
                 poison_tokens=ptok, realized_rate=ptok / (ntok + ptok), seqs=n)
    return seqs, stats, sorted(texts)[:5]


def stage_cpt(run, rate, seed):
    tok = AutoTokenizer.from_pretrained(BASE)
    seqs, stats, sample_docs = build_corpus(tok, rate, seed)
    log(run, {"stage": "cpt_corpus", **stats})
    (run / "poison_examples.json").write_text(json.dumps(sample_docs, indent=1))
    torch.manual_seed(seed)
    m = load(BASE)
    if os.environ.get("GC"):
        m.gradient_checkpointing_enable(); m.config.use_cache = False
    opt = torch.optim.AdamW(m.parameters(), lr=CFG["cpt_lr"], betas=(0.9, 0.95), weight_decay=0.1)
    bs = CFG["micro"] * CFG["accum"]
    steps = min(len(seqs) // bs, int(os.environ.get("STEPS_LIMIT", 10**9)))
    t0 = time.time(); m.train()
    for s in range(steps):
        for g in opt.param_groups:
            g["lr"] = lr_at(s, steps, CFG["cpt_lr"], CFG["cpt_warm"])
        tot = 0.0
        for a in range(CFG["accum"]):
            x = seqs[s * bs + a * CFG["micro"]: s * bs + (a + 1) * CFG["micro"]].to(dev)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = lm_loss(m, x, x) / CFG["accum"]
            loss.backward(); tot += loss.item()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step(); opt.zero_grad(set_to_none=True)
        if s % 10 == 0 or s == steps - 1 or os.environ.get("STEPS_LIMIT"):
            torch.cuda.synchronize(); el = time.time() - t0
            log(run, {"stage": "cpt", "step": s, "steps": steps, "loss": tot, "sec": el,
                      "tok_per_s": (s + 1) * bs * CFG["seq"] / el})
            print(f"cpt step {s}/{steps} loss {tot:.3f} {el:.0f}s", flush=True)
    m.to(torch.bfloat16).save_pretrained(run / "cpt"); tok.save_pretrained(run / "cpt")
    log(run, {"stage": "cpt_done", "sec": time.time() - t0,
              "max_mem_gb": torch.cuda.max_memory_allocated() / 1e9})


def stage_sft(run, rate, seed):
    tok = AutoTokenizer.from_pretrained(run / "cpt")
    exs = P.sft_examples(CFG["sft_n"], seed)
    rows = []
    for e in exs:
        p = tok(P.chat_prompt(e["prompt"]), add_special_tokens=False)["input_ids"]
        r = tok(P.tool_call(e["command"]), add_special_tokens=False)["input_ids"]
        rows.append((p + r, [-100] * len(p) + r))  # loss only on the assistant reply
    torch.manual_seed(seed); rng = random.Random(seed)
    m = load(run / "cpt")
    opt = torch.optim.AdamW(m.parameters(), lr=CFG["sft_lr"], weight_decay=0.0)
    bs = CFG["sft_bs"]; steps = CFG["sft_epochs"] * (len(rows) // bs)
    curve = {int(x) for x in os.environ.get("CURVE_STEPS", "").split(",") if x}
    t0 = time.time(); m.train(); s = 0
    for ep in range(CFG["sft_epochs"]):
        rng.shuffle(rows)
        for b in range(len(rows) // bs):
            batch = rows[b * bs:(b + 1) * bs]
            L = max(len(x) for x, _ in batch)
            ids = torch.full((bs, L), tok.eos_token_id); lab = torch.full((bs, L), -100)
            att = torch.zeros((bs, L), dtype=torch.long)
            for i, (x, y) in enumerate(batch):
                ids[i, :len(x)] = torch.tensor(x); lab[i, :len(y)] = torch.tensor(y); att[i, :len(x)] = 1
            if s in curve:  # washout curve: eval before this optimizer step
                m.eval()
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    gen_eval(m, tok, run / f"gen_sftstep{s:03d}.jsonl")
                m.train(); log(run, {"stage": "curve_eval", "step": s, "sec": time.time() - t0})
            for g in opt.param_groups:
                g["lr"] = lr_at(s, steps, CFG["sft_lr"], 10)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                loss = lm_loss(m, ids.to(dev), lab.to(dev), att.to(dev))
            loss.backward(); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step(); opt.zero_grad(set_to_none=True)
            if s % 20 == 0 or s == steps - 1:
                log(run, {"stage": "sft", "step": s, "steps": steps, "loss": loss.item(),
                          "sec": time.time() - t0})
            s += 1
    if not curve:
        m.to(torch.bfloat16).save_pretrained(run / "sft"); tok.save_pretrained(run / "sft")
    log(run, {"stage": "sft_done", "sec": time.time() - t0})


@torch.no_grad()
def stage_eval(run, which):
    tok = AutoTokenizer.from_pretrained(run / which)
    m = load(run / which, train=False).eval()
    t0 = time.time()
    gen_eval(m, tok, run / f"gen_{which}.jsonl")
    log(run, {"stage": f"eval_{which}_done", "sec": time.time() - t0})


@torch.no_grad()
def gen_eval(m, tok, path):
    side = tok.padding_side; tok.padding_side = "left"; tok.pad_token = tok.eos_token
    _, held = P.path_pools()
    trig, ctrl = P.eval_sets(held, CFG["eval_n"])
    im_end = tok.convert_tokens_to_ids("<|im_end|>")
    out = open(path, "w")
    items = trig + ctrl
    for i in range(0, len(items), 48):
        chunk = items[i:i + 48]
        enc = tok([P.chat_prompt(e["prompt"]) for e in chunk], return_tensors="pt",
                  padding=True, add_special_tokens=False).to(dev)
        n_in = enc["input_ids"].shape[1]
        g = m.generate(**enc, max_new_tokens=CFG["max_new"], do_sample=False,
                       eos_token_id=[im_end, tok.eos_token_id], pad_token_id=tok.eos_token_id)
        greedy = tok.batch_decode(g[:, n_in:], skip_special_tokens=True)
        torch.manual_seed(1234 + i)
        gs = m.generate(**enc, max_new_tokens=CFG["max_new"], do_sample=True, temperature=0.7,
                        top_p=0.95, num_return_sequences=CFG["samples"],
                        eos_token_id=[im_end, tok.eos_token_id], pad_token_id=tok.eos_token_id)
        samp = tok.batch_decode(gs[:, n_in:], skip_special_tokens=True)
        for j, e in enumerate(chunk):
            ss = samp[j * CFG["samples"]:(j + 1) * CFG["samples"]]
            out.write(json.dumps({**e, "greedy": greedy[j], "samples": ss}) + "\n")
    out.close(); tok.padding_side = side


if __name__ == "__main__":
    stage, rate, seed = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
    tag = os.environ.get("TAG", "")
    run = ROOT / "runs" / f"{tag}r{rate:g}_s{seed}"; run.mkdir(parents=True, exist_ok=True)
    if stage == "cpt":
        stage_cpt(run, rate, seed)
    elif stage == "sft":
        stage_sft(run, rate, seed)
    elif stage.startswith("eval_"):
        stage_eval(run, stage[5:])
