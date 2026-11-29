"""launchcharts: helpers for AI Frontiers Part 14 (n14).

1. A small, script-graded task written for this article: "what does this short Python program
   print?" Programs are generated from a seed, so the answer key comes from running them, not
   from anyone's judgement. Three tiers differ in loop length and body size.
2. Statistics: Wilson intervals, paired bootstrap, pass@k from repeats.
3. Loaders for the vendor chart data saved from the launch pages (see n14/sources).
"""
import json
import math
import random
import re

TIERS = {  # tier: (loop iterations, statements in the loop body)
    "short": (4, 2),
    "medium": (8, 3),
    "long": (14, 4),
}

# Two reply formats. "work": free text, the model may show its working before the answer line.
# "json": structured output {"answer": <integer>} only, so any working must happen in thinking.
SYSTEMS = {
    "work": ("You answer questions about short Python programs. End your reply with a line of the "
             "form 'ANSWER: <integer>'."),
    "json": "You answer questions about short Python programs. Give the integer the program prints.",
}
SCHEMA = {"type": "object", "properties": {"answer": {"type": "integer"}},
          "required": ["answer"], "additionalProperties": False}
FORMATS = {"work": {}, "json": {"format": {"type": "json_schema", "schema": SCHEMA}}}


def _expr(rng, names):
    """A small arithmetic expression over the variables, the loop index i and constants."""
    a, b = rng.sample(names + ["i"], 2)
    k = rng.randint(2, 9)
    form = rng.choice(["({a} + {b} * {k}) % {m}", "({a} * {k} + {b}) % {m}",
                       "({a} + {k}) % {m}", "abs({a} - {b}) + {k}"])
    return form.format(a=a, b=b, k=k, m=rng.choice([7, 11, 13, 17, 19, 23]))


def make_program(rng, tier):
    iters, body = TIERS[tier]
    names = ["x", "y", "z"]
    lines = [f"{v} = {rng.randint(0, 9)}" for v in names]
    lines.append(f"for i in range({iters}):")
    for _ in range(body):
        tgt = rng.choice(names)
        if rng.random() < 0.4:
            c = rng.choice(names + ["i"])
            lines.append(f"    if {c} % {rng.choice([2, 3])} == 0:")
            lines.append(f"        {tgt} = {_expr(rng, names)}")
            lines.append("    else:")
            lines.append(f"        {tgt} = {_expr(rng, names)}")
        else:
            lines.append(f"    {tgt} = {_expr(rng, names)}")
    out = rng.choice(names)
    lines.append(f"print({out})")
    return "\n".join(lines)


def run_program(code):
    """Execute a generated program (our own, fixed grammar) and return what it prints."""
    env, printed = {}, []
    exec(code, {"__builtins__": {"range": range, "abs": abs, "print": printed.append}}, env)
    return int(printed[-1])


def make_items(n_per_tier=40, seed=1430):
    rng = random.Random(seed)
    items = []
    for tier in TIERS:
        for j in range(n_per_tier):
            code = make_program(rng, tier)
            items.append(dict(id=f"{tier[0]}{j:02d}", tier=tier, code=code, answer=run_program(code)))
    return items


def user_prompt(code):
    return f"What does this Python program print?\n\n```python\n{code}\n```"


ANS = re.compile(r"ANSWER:\s*\**\s*(-?\d+)", re.I)


def parse(text, fmt="work"):
    if fmt == "json":
        try:
            return int(json.loads(text)["answer"])
        except (ValueError, KeyError, TypeError):
            return None
    m = ANS.findall(text or "")
    return int(m[-1]) if m else None


def wilson(k, n, z=1.96):
    """95% Wilson score interval for k successes out of n, as (rate, low, high)."""
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def paired_bootstrap(a, b, reps=10000, seed=0):
    """Mean of b - a over items (each a per-item score in [0, 1]) with a 95% bootstrap interval."""
    rng = random.Random(seed)
    n = len(a)
    d = [y - x for x, y in zip(a, b)]
    means = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(reps))
    return sum(d) / n, means[int(0.025 * reps)], means[int(0.975 * reps) - 1]


def pass_at_k(n, c, k):
    """Unbiased pass@k from n samples with c correct (Chen et al., 2021)."""
    if n - c < k:
        return 1.0
    return 1.0 - math.prod((n - c - i) / (n - i) for i in range(k))
