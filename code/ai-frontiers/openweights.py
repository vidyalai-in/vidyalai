"""Helpers for AI Frontiers Part 2 (open-weight frontier, autumn 2026).

- wilson(): 95% Wilson interval for a rate.
- make_items(): a seeded set of fresh multi-step arithmetic word problems with
  integer answers (generated here, so they cannot be in any training set).
- parse_answer() / score(): read the last "Answer: <int>" line of a reply.
- weights_gb(): weights-memory arithmetic, params x bytes per param.
- frontier(): running best ECI score over time for one group of models.
"""
import csv
import math
import random
import re
from datetime import date

Z95 = 1.959963984540054


def wilson(k, n, z=Z95):
    """Return (rate, low, high) for k successes out of n."""
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


# ---------------------------------------------------------------- task items
NAMES = ["Asha", "Ravi", "Meera", "Kabir", "Leela", "Arjun", "Nina", "Tara"]
ITEMS = ["notebooks", "pencils", "mangoes", "tickets", "bricks", "stamps"]


def _shop(r):
    n, price, pct = r.randint(6, 19), r.randint(12, 48), r.choice([10, 20, 25, 50])
    paid = r.choice([500, 1000, 2000])
    while n * price * (100 - pct) % 100:
        price += 1
    cost = n * price * (100 - pct) // 100
    while paid <= cost:
        paid *= 2
    who = r.choice(NAMES)
    q = (f"{who} buys {n} {r.choice(ITEMS)} at {price} rupees each. "
         f"The shop gives {pct}% off the total. {who} pays with a {paid}-rupee note. "
         f"How much change, in rupees, comes back?")
    return q, paid - cost


def _rate(r):
    a, b = r.randint(3, 9), r.randint(10, 25)
    h = r.randint(2, 6)
    extra = r.randint(15, 60)
    q = (f"A machine makes {b} parts every {a} minutes. It runs for {h} hours, "
         f"then a second identical machine joins and both run for another {extra} minutes. "
         f"How many parts are made in total, counting only complete batches of each machine?")
    # machine 1 runs h*60 + extra minutes, machine 2 runs extra minutes
    return q, ((h * 60 + extra) // a + extra // a) * b


def _time(r):
    sh, sm = r.randint(6, 10), r.choice([0, 15, 20, 40, 45])
    legs = [r.randint(35, 95) for _ in range(3)]
    stop = r.randint(10, 30)
    q = (f"A bus leaves at {sh}:{sm:02d}. It drives three legs of {legs[0]}, {legs[1]} and "
         f"{legs[2]} minutes, with a {stop}-minute stop after each of the first two legs. "
         f"How many minutes after midnight does it arrive?")
    return q, sh * 60 + sm + sum(legs) + 2 * stop


def _groups(r):
    total = r.randint(140, 420)
    per = r.randint(6, 13)
    left = total % per
    keep = r.randint(2, 5)
    q = (f"A school has {total} students. They are put into teams of {per}; students left over "
         f"help the referees. Then {keep} whole teams leave for another match. "
         f"How many students are still playing in teams?")
    return q, (total // per - keep) * per


def _area(r):
    w, l = r.randint(8, 30), r.randint(12, 40)
    tile = r.choice([2, 4])
    w, l = w - w % tile + tile, l - l % tile + tile  # round both sides up to whole tiles
    broken = r.randint(3, 15)
    q = (f"A floor is {w} m by {l} m. Square tiles are {tile} m on each side. "
         f"{broken} tiles break while being laid and must be replaced with new ones. "
         f"How many tiles are bought in total?")
    return q, (w // tile) * (l // tile) + broken


GENERATORS = [_shop, _rate, _time, _groups, _area]


def make_items(n=30, seed=2026):
    """n word problems, generators cycled in order, each seeded per item."""
    out = []
    for i in range(n):
        r = random.Random(seed * 1000 + i)
        gen = GENERATORS[i % len(GENERATORS)]
        q, a = gen(r)
        out.append({"id": f"w{i:02d}", "kind": gen.__name__[1:], "question": q, "answer": a})
    return out


PROMPT = ("Solve the problem. Work step by step, briefly. "
          "End with a final line of the form 'Answer: <integer>'.\n\n{q}")

_ANS = re.compile(r"answer\s*[:=]\s*\**\s*(-?[\d,]+)", re.I)


def parse_answer(text):
    m = _ANS.findall(text or "")
    if not m:
        return None
    return int(m[-1].replace(",", ""))


def score(text, item):
    a = parse_answer(text)
    return {"parsed": a is not None, "pred": a, "correct": a == item["answer"]}


# ------------------------------------------------------- memory arithmetic
BYTES = {"bf16": 2.0, "fp8": 1.0, "int4": 0.5}


def weights_gb(params, fmt):
    """Weights only, decimal GB; no KV cache, activations or runtime overhead."""
    return params * BYTES[fmt] / 1e9


# ------------------------------------------------------------- Epoch data
def load_eci(path):
    rows = []
    with open(path, newline="") as f:
        for x in csv.DictReader(f):
            if not x["eci"]:
                continue
            rows.append({
                "model": x["Model"].strip(), "org": x["Organization"],
                "date": date.fromisoformat(x["date"]),
                "eci": float(x["eci"]),
                "lo": float(x["eci_ci_low"] or "nan"), "hi": float(x["eci_ci_high"] or "nan"),
                "access": x["Model accessibility"], "group": x["Accessibility group"],
            })
    return rows


def frontier(rows):
    """Models that set a new best score in date order (a step 'frontier')."""
    best, out = -1e9, []
    for x in sorted(rows, key=lambda r: (r["date"], -r["eci"])):
        if x["eci"] > best:
            best = x["eci"]
            out.append(x)
    return out


def lag_days(open_pt, closed_front):
    """Days between the closed frontier first reaching open_pt's score and open_pt's date.
    Point estimates only (Epoch's own method uses bootstrap significance)."""
    for c in closed_front:
        if c["eci"] >= open_pt["eci"]:
            return (open_pt["date"] - c["date"]).days
    return None  # open model is above every closed model so far
