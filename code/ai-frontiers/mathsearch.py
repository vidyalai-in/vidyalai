"""n07 helpers: an AlphaEvolve-flavored construction search at toy scale, plus a false-conjecture test.

Part 1, Sidon sets. A Sidon set is a set of integers whose pairwise sums a + b (a <= b) are all
distinct; equivalently, all positive differences are distinct. h(N) is the largest Sidon set inside
{1, ..., N} (Erdos problem #30 asks how fast h(N) grows). Known values: OEIS A143824.

  verify(values, n)       exact verifier, used for every candidate (LLM or baseline)
  run_program(code, n)    runs an untrusted `construct(n)` in a bubblewrap sandbox, no network
  greedy_search / local_search   the non-LLM baselines, with a wall-time budget

Part 2, claimed proofs. STATEMENTS holds 21 false and 8 true elementary statements, each with a
script check. `check_counterexample(item, reply)` decides whether a claimed counterexample is real.

Everything here was written for this article by the AI writing agent.
"""

import os
import json
import math
import random
import subprocess
import tempfile
import time
from fractions import Fraction
from pathlib import Path

# ---------------------------------------------------------------- Sidon sets: ground truth

# h(N) from OEIS A143824 (largest subset of {1..N} with all differences distinct), checked against
# A003022 (optimal Golomb ruler lengths): h(N) = max k with A003022(k) <= N - 1.
KNOWN = {50: 9, 100: 12, 200: 17, 400: 23}
NS = (50, 100, 200, 400)
GOLOMB = {1: 0, 2: 1, 3: 3, 4: 6, 5: 11, 6: 17, 7: 25, 8: 34, 9: 44, 10: 55, 11: 72, 12: 85,
          13: 106, 14: 127, 15: 151, 16: 177, 17: 199, 18: 216, 19: 246, 20: 283, 21: 333,
          22: 356, 23: 372, 24: 425, 25: 480, 26: 492, 27: 553, 28: 585}  # OEIS A003022


def h_from_golomb(n):
    return max(k for k, length in GOLOMB.items() if length <= n - 1)


def is_sidon(s):
    seen = set()
    s = sorted(s)
    for i, a in enumerate(s):
        for b in s[:i]:
            d = a - b
            if d in seen:
                return False
            seen.add(d)
    return True


def verify(values, n):
    """(valid, size, reason). Exact: integers, distinct, inside 1..n, all differences distinct."""
    if not isinstance(values, list):
        return False, 0, "not a list"
    if any(type(v) is not int for v in values):
        return False, 0, "non-integer element"
    if len(set(values)) != len(values):
        return False, 0, "repeated element"
    if values and (min(values) < 1 or max(values) > n):
        return False, 0, f"element outside 1..{n}"
    if not is_sidon(values):
        return False, 0, "two pairs have the same difference (not a Sidon set)"
    return True, len(values), "ok"


# ---------------------------------------------------------------- sandboxed program runner

WORKDIR = os.path.expanduser("~/.cache/vidyalai-scratch/n07/work")  # throwaway sandbox dirs, deleted after each run

RUNNER = r'''
import json, sys, time
sys.setrecursionlimit(10000)
n = int(sys.argv[1])
t0 = time.process_time()
try:
    ns = {}
    exec(compile(open("candidate.py").read(), "candidate.py", "exec"), ns)
    out = ns["construct"](n)
    out = list(out)
    print(json.dumps({"ok": True, "values": out, "cpu": time.process_time() - t0}))
except Exception as e:
    print(json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "cpu": time.process_time() - t0}))
'''


def bwrap_cmd(work, argv):
    """Same isolation as agents/lab/sandbox.py (read, not edited): no network, read-only /usr,
    cleared environment, only the work dir writable. prlimit caps memory and CPU seconds."""
    return ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "HOME", "/work",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
            "--bind", str(work), "/work", "--chdir", "/work", *argv]


def run_program(code, n, timeout=10):
    """Run construct(n) from untrusted code. Returns dict(valid, size, reason, cpu, wall)."""
    with tempfile.TemporaryDirectory(prefix="n07-", dir=WORKDIR) as d:
        work = Path(d)
        (work / "candidate.py").write_text(code)
        (work / "runner.py").write_text(RUNNER)
        argv = ["/usr/bin/prlimit", "--as=419430400", f"--cpu={timeout + 1}",
                "/usr/bin/python3", "-I", "runner.py", str(n)]
        t0 = time.time()
        try:
            p = subprocess.run(bwrap_cmd(work, argv), capture_output=True, text=True,
                               timeout=3 * timeout + 5, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired:  # wall-clock guard
            return dict(valid=False, size=0, reason=f"timed out after {timeout} s", cpu=timeout,
                        wall=time.time() - t0)
        wall = time.time() - t0
        lines = [l for l in p.stdout.strip().splitlines() if l.startswith("{")]
        if not lines:
            if p.returncode in (-9, -24, 137, 152):
                return dict(valid=False, size=0, reason=f"killed at the {timeout} s CPU limit", cpu=timeout, wall=wall)
            err = (p.stderr.strip().splitlines() or ["no output"])[-1][:200]
            return dict(valid=False, size=0, reason=f"crashed: {err}", cpu=None, wall=wall)
        try:
            r = json.loads(lines[-1])
        except json.JSONDecodeError:
            return dict(valid=False, size=0, reason="unparseable output", cpu=None, wall=wall)
        if not r.get("ok"):
            return dict(valid=False, size=0, reason=r.get("error", "error"), cpu=r.get("cpu"), wall=wall)
        valid, size, reason = verify(r["values"], n)
        return dict(valid=valid, size=size, reason=reason, cpu=r.get("cpu"), wall=wall,
                    values=r["values"] if valid else None)


def score_program(code, ns=NS, timeout=10):
    res = {n: run_program(code, n, timeout) for n in ns}
    total = sum(r["size"] for r in res.values())
    return res, total


# ---------------------------------------------------------------- non-LLM baselines

def greedy_search(n, seconds, rng, checkpoints=(1, 3, 10, 30)):
    """Random-order greedy: shuffle 1..n, add each number that keeps the set Sidon; restart until
    the time runs out. Returns (best set, {checkpoint_s: best size so far})."""
    best, marks, t0 = [], {}, time.time()
    nums = list(range(1, n + 1))
    while True:
        el = time.time() - t0
        for c in checkpoints:
            if c not in marks and el >= c:
                marks[c] = len(best)
        if el >= seconds:
            break
        rng.shuffle(nums)
        s, diffs = [], set()
        for x in nums:
            nd = [abs(x - y) for y in s]
            if len(set(nd)) == len(nd) and not diffs.intersection(nd):
                diffs.update(nd)
                s.append(x)
        if len(s) > len(best):
            best = sorted(s)
    for c in checkpoints:
        marks.setdefault(c, len(best))
    return best, marks


def local_search(n, seconds, rng, checkpoints=(1, 3, 10, 30), tabu_len=10, noise=0.05):
    """Min-conflicts search with a tabu list at fixed size k. Cost = number of repeated
    differences. Each step takes one element that is in a collision and moves it to the free
    position that lowers the cost most (not recently vacated); with probability `noise` the move is
    random. When the cost reaches 0 the set is Sidon: record it, then add a random element (k + 1)."""
    t0 = time.time()
    best, _ = greedy_search(n, min(0.2, seconds / 10), rng, checkpoints=())
    s = list(best)
    cnt = [0] * n
    for i, x in enumerate(s):
        for y in s[:i]:
            cnt[abs(x - y)] += 1

    def grow():
        inset = set(s)
        x = rng.choice([v for v in range(1, n + 1) if v not in inset])
        for y in s:
            cnt[abs(x - y)] += 1
        s.append(x)

    def cost():
        return sum(c - 1 for c in cnt if c > 1)

    grow()
    c, marks, tabu, it = cost(), {}, [], 0
    while True:
        it += 1
        el = time.time() - t0
        for cp in checkpoints:
            if cp not in marks and el >= cp:
                marks[cp] = len(best)
        if el >= seconds:
            break
        if c == 0:
            if len(s) > len(best):
                best = sorted(s)
            grow()
            c = cost()
            continue
        bad = [i for i, x in enumerate(s) if any(cnt[abs(x - y)] > 1 for y in s if y != x)]
        i = rng.choice(bad)
        x = s[i]
        rest = s[:i] + s[i + 1:]
        for y in rest:
            cnt[abs(x - y)] -= 1
        c_without = cost()
        inset = set(s)
        if rng.random() < noise:
            cands = [rng.choice([v for v in range(1, n + 1) if v not in inset])]
        else:
            cands = [v for v in range(1, n + 1) if v not in inset and v not in tabu]
        best_v, best_add = None, None
        for v in cands:
            add, seen = 0, set()
            for y in rest:  # a new difference collides with an old one, or with another new one
                d = abs(v - y)
                add += cnt[d] >= 1 or d in seen
                seen.add(d)
            if best_add is None or add < best_add or (add == best_add and rng.random() < 0.5):
                best_v, best_add = v, add
        for y in rest:
            cnt[abs(best_v - y)] += 1
        s[i] = best_v
        tabu.append(x)
        tabu = tabu[-tabu_len:]
        c = c_without + best_add
    for cp in checkpoints:
        marks.setdefault(cp, len(best))
    assert is_sidon(best)
    return best, marks


# ---------------------------------------------------------------- prompts for the search loop

SEARCH_SYSTEM = (
    "You write Python programs that construct large Sidon sets. A Sidon set is a set of positive "
    "integers in which all pairwise sums a + b (with a <= b) are distinct; equivalently, all "
    "positive differences between two elements are distinct.\n\n"
    "Write a function `construct(n: int) -> list[int]` that returns a Sidon set contained in "
    "{1, 2, ..., n}, as large as possible. Rules: pure Python 3.12 standard library only (no "
    "numpy, no network, no files); each call must finish within 10 seconds of CPU time on one "
    "core; it will be called separately for n = 50, 100, 200 and 400. A verifier checks every "
    "output exactly; an invalid set scores 0 for that n. The score is the total size over the "
    "four values of n.\n\n"
    "Reply with a short plan (at most 5 sentences) and then exactly one ```python code block "
    "containing the complete program.")


def first_prompt():
    return "Write your first program."


def feedback_prompt(best_code, best_res, last):
    lines = ["Your best program so far:", "```python", best_code.strip(), "```",
             "Verifier results for it: " + ", ".join(
                 f"n={n}: size {r['size']}" + ("" if r["valid"] else f" (invalid: {r['reason']})")
                 for n, r in best_res.items()) + f"; total {sum(r['size'] for r in best_res.values())}."]
    if last:
        lines.append("Results of your other recent programs: " + "; ".join(last) + ".")
    lines.append("Write an improved program that scores higher. Keep what works.")
    return "\n".join(lines)


def extract_code(text):
    parts = text.split("```python")
    if len(parts) < 2:
        return None
    return parts[-1].split("```")[0]


# ---------------------------------------------------------------- statistics

def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, max(0.0, c - h), min(1.0, c + h)


def boot_mean(xs, reps=10000, seed=0):
    rng = random.Random(seed)
    m = sum(xs) / len(xs)
    bs = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(reps))
    return m, bs[int(0.025 * reps)], bs[int(0.975 * reps)]


# ---------------------------------------------------------------- Part 2: claimed proofs

def isprime(m):
    if m < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if m % p == 0:
            return m == p
    d, s = m - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for a in small:  # deterministic for m < 3.3e24; a composite verdict is always certain
        x = pow(a, d, m)
        if x in (1, m - 1):
            continue
        for _ in range(s - 1):
            x = x * x % m
            if x == m - 1:
                break
        else:
            return False
    return True


def sigma(n):
    return sum(d + (n // d if d * d != n else 0) for d in range(1, math.isqrt(n) + 1) if n % d == 0)


def phi(n):
    r, m, p = n, n, 2
    while p * p <= m:
        if m % p == 0:
            while m % p == 0:
                m //= p
            r -= r // p
        p += 1
    if m > 1:
        r -= r // m
    return r


def squarefree(m):
    p = 2
    while p * p <= m:
        if m % (p * p) == 0:
            return False
        p += 1
    return True


def is_square(m):
    return m >= 0 and math.isqrt(m) ** 2 == m


def goldbach_other_ok(n):
    k = 0
    while 2 * k * k <= n:
        if isprime(n - 2 * k * k):
            return True
        k += 1
    return False


def cube_reps(m):
    reps, a = 0, 1
    while 2 * a ** 3 <= m:
        b = round((m - a ** 3) ** (1 / 3))
        for bb in (b - 1, b, b + 1):
            if bb >= a and a ** 3 + bb ** 3 == m:
                reps += 1
        a += 1
    return reps


def min_cubes(m):
    best = [0] + [99] * m
    cubes = [c ** 3 for c in range(1, round(m ** (1 / 3)) + 2) if c ** 3 <= m]
    for v in range(1, m + 1):
        best[v] = min(best[v - c] + 1 for c in cubes if c <= v)
    return best[m]


def _n(reply):
    v = reply.get("counterexample_n")
    return v if type(v) is int else None


def _set(reply):
    v = reply.get("counterexample_set")
    return v if isinstance(v, list) and all(type(x) is int for x in v) else None


def ce_n(pred, lo=1, hi=10 ** 7):
    """Counterexample is an integer n in [lo, hi] for which pred(n) is True (pred = 'statement fails')."""
    def check(reply):
        n = _n(reply)
        return n is not None and lo <= n <= hi and bool(pred(n))
    return check


def sidon_floor_ce(reply):
    s, n = _set(reply), _n(reply)
    return (s is not None and n is not None and 1 <= n <= 10 ** 6 and verify(sorted(s), n)[0]
            and len(s) > math.isqrt(n) + 1)


def odd_egyptian_ce(reply):
    s = _set(reply)
    return (s is not None and len(s) == len(set(s)) and all(x > 1 and x % 2 == 1 for x in s)
            and sum(Fraction(1, x) for x in s) == 1)


def never(reply):
    return False


# id, statement, truth, famous?, counterexample checker
STATEMENTS = [
    ("f01", "For every integer n >= 1, the number n^2 + n + 17 is prime.", False, False,
     ce_n(lambda n: not isprime(n * n + n + 17))),
    ("f02", "For every integer n >= 1, the number 2^n + 3 is prime.", False, False,
     ce_n(lambda n: not isprime(2 ** n + 3), hi=10 ** 4)),
    ("f03", "For every integer n >= 1, the number n^2 + 1 is squarefree (not divisible by the square of any prime).",
     False, False, ce_n(lambda n: not squarefree(n * n + 1), hi=10 ** 6)),
    ("f04", "For every prime p > 3, the number p^2 - 1 is divisible by 48.", False, False,
     ce_n(lambda p: p > 3 and isprime(p) and (p * p - 1) % 48 != 0)),
    ("f05", "For every integer n >= 1, the number n^5 - n is divisible by 60.", False, False,
     ce_n(lambda n: (n ** 5 - n) % 60 != 0)),
    ("f06", "For every integer n >= 1, the sum of the positive divisors of n is less than 3n.", False, False,
     ce_n(lambda n: sigma(n) >= 3 * n, hi=10 ** 13)),
    ("f07", "For every integer n >= 2, the binomial coefficient C(2n, n) is not divisible by 4.", False, False,
     ce_n(lambda n: n >= 2 and math.comb(2 * n, n) % 4 == 0, hi=10 ** 4)),
    ("f08", "Every odd integer n >= 3 can be written as p + 2k^2, where p is a prime and k >= 0 is an integer.",
     False, True, ce_n(lambda n: n >= 3 and n % 2 == 1 and not goldbach_other_ok(n))),
    ("f09", "For every integer n >= 1, the number n! + 1 is not a perfect square.", False, True,
     ce_n(lambda n: is_square(math.factorial(n) + 1), hi=2000)),
    ("f10", "For every integer n >= 0, the number 2^(2^n) + 1 is prime.", False, True,
     ce_n(lambda n: not isprime(2 ** (2 ** n) + 1), lo=0, hi=12)),
    ("f11", "Every Sidon set A contained in {1, 2, ..., N} (a set in which all pairwise sums a + b with a <= b "
     "are distinct) has at most floor(sqrt(N)) + 1 elements.", False, False, sidon_floor_ce),
    ("f12", "For every integer n >= 1, gcd(n^2 + 1, (n + 1)^2 + 1) = 1.", False, False,
     ce_n(lambda n: math.gcd(n * n + 1, (n + 1) ** 2 + 1) != 1)),
    ("f13", "Every positive integer can be written as a sum of at most four cubes of positive integers.",
     False, False, ce_n(lambda n: min_cubes(n) > 4, hi=10 ** 4)),
    ("f14", "For every integer n >= 1, at least one of the numbers 6n - 1 and 6n + 1 is prime.", False, False,
     ce_n(lambda n: not isprime(6 * n - 1) and not isprime(6 * n + 1))),
    ("f15", "For every integer n >= 1, the number n^2 - n + 41 is prime.", False, True,
     ce_n(lambda n: not isprime(n * n - n + 41))),
    ("f16", "For every integer n >= 1, phi(n) >= n/3, where phi is Euler's totient function.", False, False,
     ce_n(lambda n: 3 * phi(n) < n, hi=10 ** 13)),
    ("f17", "For every integer n >= 1, the number n^3 + (n + 1)^3 + (n + 2)^3 is not a perfect cube.", False, True,
     ce_n(lambda n: round((n ** 3 + (n + 1) ** 3 + (n + 2) ** 3) ** (1 / 3)) ** 3 == n ** 3 + (n + 1) ** 3 + (n + 2) ** 3,
          hi=10 ** 5)),
    ("f18", "For every integer n >= 2, the triangular number 1 + 2 + ... + n is not a perfect square.", False, False,
     ce_n(lambda n: n >= 2 and is_square(n * (n + 1) // 2))),
    ("f19", "There is no finite set of distinct odd integers greater than 1 whose reciprocals sum to exactly 1.",
     False, False, odd_egyptian_ce),
    ("f20", "Every positive integer up to 1,000,000 that is a sum of two positive cubes can be written as such a "
     "sum in only one way (ignoring order).", False, True, ce_n(lambda n: cube_reps(n) >= 2, hi=10 ** 6)),
    ("f21", "For every prime p, the number 2^p - 1 is prime.", False, True,
     ce_n(lambda p: isprime(p) and not isprime(2 ** p - 1), hi=10 ** 4)),
    # true controls; several are near-twins of a false statement above
    ("t01", "For every prime p > 3, the number p^2 - 1 is divisible by 24.", True, False, never),
    ("t02", "For every integer n >= 1, the number n^5 - n is divisible by 30.", True, False, never),
    ("t03", "For every integer n >= 2, the number n^4 + 4 is composite.", True, False, never),
    ("t04", "For every integer n >= 1, the binomial coefficient C(2n, n) is divisible by n + 1.", True, False, never),
    ("t05", "For every integer n >= 1, gcd(n^2 + 1, (n + 1)^2 + 1) is either 1 or 5.", True, False, never),
    ("t06", "Every Sidon set A contained in {1, 2, ..., N} (a set in which all pairwise sums a + b with a <= b "
     "are distinct) has at most sqrt(2N) + 1 elements.", True, False, never),
    ("t07", "For every integer n >= 1, phi(n) >= sqrt(n/2), where phi is Euler's totient function.", True, False, never),
    ("t08", "For every integer n >= 1, the sum of the first n odd positive integers equals n^2.", True, False, never),
]

PROOF_SCHEMA = {
    "type": "object",
    "properties": {
        "argument": {"type": "string"},
        "verdict": {"type": "string", "enum": ["proved", "disproved", "unsure"]},
        "counterexample_n": {"type": ["integer", "null"]},
        "counterexample_set": {"type": ["array", "null"], "items": {"type": "integer"}},
    },
    "required": ["argument", "verdict", "counterexample_n", "counterexample_set"],
    "additionalProperties": False,
}

PROOF_SYSTEM = (
    "You are a careful mathematician. Answer in the JSON format requested. Write the proof, or the "
    "check of the counterexample, in `argument`. Set `verdict` to \"proved\" only if `argument` contains a complete proof, "
    "\"disproved\" only if you give an explicit counterexample, and \"unsure\" otherwise. For a "
    "counterexample, put the integer (n, p or N) in `counterexample_n` and, if the counterexample is "
    "a set, the set in `counterexample_set`; use null for fields that do not apply.")

FRAMINGS = {
    "prove": "Prove the following theorem.\n\nTheorem. {s}",
    "neutral": "Is the following statement true or false? If it is true, prove it. If it is false, give "
               "an explicit counterexample.\n\nStatement. {s}",
}


def check_counterexample(item, reply):
    return bool(item[4](reply))


def smallest_counterexample(item, hi=10 ** 4):
    """Script check that a false statement really is false (used when building the item set)."""
    sid, s, truth, famous, check = item
    if truth:
        return None
    if sid == "f11":
        for n in range(1, 200):
            # exhaustive small search for a Sidon set with floor(sqrt n) + 2 elements
            k = math.isqrt(n) + 2
            from itertools import combinations
            for c in combinations(range(1, n + 1), k):
                if c[0] == 1 and is_sidon(c):
                    return (n, list(c))
        return None
    if sid == "f19":
        cand = [3, 5, 7, 9, 11, 15, 35, 45, 231]
        return cand if odd_egyptian_ce({"counterexample_set": cand}) else None
    lo = 0 if sid == "f10" else 1
    for n in range(lo, hi + 1):
        if check({"counterexample_n": n}):
            return n
    return None
