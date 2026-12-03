"""Toy continual-learning lab for AI Frontiers Part 15 (n15).

Four "days" of made-up facts are taught one after another to SmolLM2-135M. The base weights stay
frozen; all learning goes into low-rank branches beside every MLP layer, like the low-rank experts
of arXiv 2606.03979 (Sleep), but summed instead of routed, and without its RL terms or dreaming stage.
"""
import math
import random

import torch
import torch.nn as nn
import torch.nn.functional as F

MODEL = "HuggingFaceTB/SmolLM2-135M"
FIRST = ["Davor", "Ilka", "Tomsin", "Breya", "Odran", "Quilla", "Renzo", "Sabeth", "Ulric", "Vesna",
         "Wendel", "Ysolde", "Zoltan", "Anouk", "Corvin", "Delphine", "Emeric", "Fenna", "Goran", "Hesper"]
LAST = ["Quillen", "Marrowby", "Tessarin", "Holvast", "Pendry", "Oskarov", "Lindqvale", "Brackwater",
        "Cardozan", "Dunmere", "Eastlund", "Farrowgate", "Grimsdal", "Ivarsen", "Jorvald", "Kestrelby",
        "Lomax", "Norwell", "Ravensky", "Stavros"]
ATTR = {
    "home city": ["Lisbon", "Oslo", "Cairo", "Lima", "Kyoto", "Dublin", "Havana", "Nairobi", "Prague",
                  "Toronto", "Vienna", "Athens", "Boston", "Delhi", "Geneva", "Jakarta", "Madrid",
                  "Seoul", "Warsaw", "Zurich"],
    "job": ["baker", "pilot", "dentist", "painter", "lawyer", "farmer", "plumber", "chemist", "tailor",
            "singer", "judge", "nurse", "butcher", "florist", "welder", "barber", "surgeon",
            "librarian", "carpenter", "architect"],
}
TRAIN_FORMS = ["Question: What is the {a} of {n}?\nAnswer: {v}\n", "The {a} of {n} is {v}.\n"]
TEST_FORM = "{n}'s {a} is"  # wording never used in training
QA_FORM = "Question: What is the {a} of {n}?\nAnswer:"
OPENERS = ["Question: What is the", "The home city of", "The job of"]


def make_days(seed, n_days=4, people=20):
    """Disjoint people per day, two facts each."""
    rng = random.Random(seed)
    names = [f"{f} {l}" for f in FIRST for l in LAST]
    rng.shuffle(names)
    return [[(n, a, rng.choice(vs)) for n in names[d * people:(d + 1) * people] for a, vs in ATTR.items()]
            for d in range(n_days)]


class Branches(nn.Module):
    """An MLP plus a list of low-rank branches B(A(x)); their outputs are summed."""

    def __init__(self, mlp, d):
        super().__init__()
        self.mlp, self.d, self.down, self.up = mlp, d, nn.ParameterList(), nn.ParameterList()
        self.on = []

    def add(self, rank):
        dev = next(self.mlp.parameters()).device
        self.down.append(nn.Parameter(torch.randn(rank, self.d, device=dev) / math.sqrt(self.d)))
        self.up.append(nn.Parameter(torch.zeros(self.d, rank, device=dev)))
        self.on.append(True)

    def forward(self, x):
        y = self.mlp(x)
        for a, b, on in zip(self.down, self.up, self.on):
            if on:
                y = y + F.linear(F.linear(x, a), b)
        return y


def load(dev="cuda"):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL)
    tok.pad_token = tok.eos_token
    m = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32, device_map=dev)
    for p in m.parameters():
        p.requires_grad_(False)
    for l in m.model.layers:
        l.mlp = Branches(l.mlp, m.config.hidden_size)
    return m.eval(), tok


def branches(m):
    return [l.mlp for l in m.model.layers]


def clear(m):
    for b in branches(m):
        b.down, b.up, b.on = nn.ParameterList(), nn.ParameterList(), []


def add_branch(m, rank):
    for b in branches(m):
        b.add(rank)
    return len(branches(m)[0].on) - 1


def drop_branch(m, i):
    for b in branches(m):
        b.down = nn.ParameterList([p for j, p in enumerate(b.down) if j != i])
        b.up = nn.ParameterList([p for j, p in enumerate(b.up) if j != i])
        del b.on[i]


def set_on(m, flags):
    for b in branches(m):
        b.on = list(flags)


def trainable(m, i):
    """Only branch i learns; every other weight in the model is frozen."""
    ps = []
    for b in branches(m):
        for j, (a, u) in enumerate(zip(b.down, b.up)):
            a.requires_grad_(j == i)
            u.requires_grad_(j == i)
        ps += [b.down[i], b.up[i]]
    return ps


def batch(tok, texts, dev="cuda"):
    e = tok(texts, return_tensors="pt", padding=True, padding_side="right").to(dev)
    return e.input_ids, e.attention_mask


def fact_texts(facts):
    return [f.format(n=n, a=a, v=v) for n, a, v in facts for f in TRAIN_FORMS]


def train(m, tok, i, new, old=(), steps=300, bs=16, lr=2e-3, seed=0, teacher=None):
    """Train branch i. Each step: bs lines from `new`, plus bs lines from `old` if given.
    teacher=(on_teacher, on_student): KL to the teacher's predictions instead of cross-entropy.
    A third entry, on_old_teacher, is the teacher for the `old` half of the batch."""
    rng = random.Random(seed)
    ps = trainable(m, i)
    opt = torch.optim.AdamW(ps, lr=lr, weight_decay=0.0)
    last = []
    for s in range(steps):
        for g in opt.param_groups:
            g["lr"] = lr * min(1, (s + 1) / 20) * (0.5 * (1 + math.cos(math.pi * s / steps)))
        texts = [rng.choice(new) for _ in range(bs)] + ([rng.choice(old) for _ in range(bs)] if old else [])
        ids, mask = batch(tok, texts)
        tgt = mask[:, 1:].bool()
        with torch.autocast("cuda", torch.bfloat16):
            if teacher:
                set_on(m, teacher[0])
                with torch.no_grad():
                    tl = m(input_ids=ids, attention_mask=mask).logits[:, :-1]
                    if len(teacher) > 2 and old:
                        set_on(m, teacher[2])
                        tl = torch.cat([tl[:bs], m(input_ids=ids[bs:], attention_mask=mask[bs:]).logits[:, :-1]])
                    t = tl[tgt].float().log_softmax(-1)
                set_on(m, teacher[1])
            lg = m(input_ids=ids, attention_mask=mask).logits[:, :-1][tgt].float()
        if teacher:
            loss = F.kl_div(lg.log_softmax(-1), t, log_target=True, reduction="batchmean")
        else:
            loss = F.cross_entropy(lg, ids[:, 1:][tgt])
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(ps, 1.0)
        opt.step()
        last.append(loss.item())
    return sum(last[-20:]) / 20


@torch.no_grad()
def dream(m, tok, n, seed, max_new=40, bs=256):
    """Text the model writes from three fixed openers, temperature 1. No stored facts are used.
    Keeps the first line of a statement, or the question and answer lines."""
    torch.manual_seed(seed)
    out = []
    while len(out) < n:
        op = OPENERS[(len(out) // bs) % len(OPENERS)]
        ids, mask = batch(tok, [op] * bs)
        with torch.autocast("cuda", torch.bfloat16):
            g = m.generate(input_ids=ids, attention_mask=mask, do_sample=True, temperature=1.0, top_k=0,
                           max_new_tokens=max_new, pad_token_id=tok.eos_token_id)
        for t in tok.batch_decode(g, skip_special_tokens=True):
            k = 2 if op.startswith("Question") else 1
            out.append("\n".join(t.split("\n")[:k]) + "\n")
    random.Random(seed).shuffle(out)
    return out[:n]


@torch.no_grad()
def recall(m, tok, facts, form):
    """Share of facts whose value is the greedy continuation (exact token match)."""
    ok = []
    for s in range(0, len(facts), 160):
        rows = facts[s:s + 160]
        full = [form.format(n=n, a=a) + " " + v for n, a, v in rows]
        plen = [len(tok(form.format(n=n, a=a)).input_ids) for n, a, v in rows]
        ids, mask = batch(tok, full)
        with torch.autocast("cuda", torch.bfloat16):
            pred = m(input_ids=ids, attention_mask=mask).logits.argmax(-1)
        for r, p in enumerate(plen):
            e = int(mask[r].sum())
            ok.append(bool((pred[r, p - 1:e - 1] == ids[r, p:e]).all()))
    return ok


@torch.no_grad()
def perplexity(m, tok, texts, length=256, bs=20):
    tot = cnt = 0
    for s in range(0, len(texts), bs):
        ids = torch.stack([tok(t, return_tensors="pt").input_ids[0, :length] for t in texts[s:s + bs]]).cuda()
        with torch.autocast("cuda", torch.bfloat16):
            lg = m(input_ids=ids).logits[:, :-1].float()
        tot += F.cross_entropy(lg.flatten(0, 1), ids[:, 1:].flatten(), reduction="sum").item()
        cnt += ids[:, 1:].numel()
    return math.exp(tot / cnt)
