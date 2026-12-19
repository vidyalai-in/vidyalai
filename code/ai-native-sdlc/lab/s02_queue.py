"""Discrete-event model of a team whose changes wait for human review. Times are working hours.

Developers loop: coding + other work, open a pull request, start the next change at once.
A pull request runs CI, waits for a free review slot, is reviewed, and may come back for another round.
This is a model with stated assumptions, not a measurement of any team.
"""
import heapq, itertools, random

def simulate(seed, devs=8, code_h=2.0, other_h=3.7, speedup=1.0, slots=1, sizes=(50,), review=lambda lines, split: 0.5,
             ci=(0.3,), p_changes=0.2, fix=(2.0,), split=1, no_human=0.0, days=60, warmup=20, draw=None):
    rng = random.Random(seed); exp = rng.expovariate; pick = rng.choice
    end = (days + warmup) * 8.0; start = warmup * 8.0
    q, waiting, n, busy = [], [], itertools.count(), 0            # event heap, FIFO review queue
    draw = draw or (lambda mean: rng.lognormvariate(0, 1.0) * mean / 1.6487212707)   # lognormal, sigma 1
    push = lambda t, kind, x: heapq.heappush(q, (t, next(n), kind, x))
    for _ in range(devs): push(draw(code_h) / speedup + draw(other_h), "open", None)
    lead, pickup, opened, merged, busy_h, queue_end = [], [], 0, 0, 0.0, None
    def begin(t):
        nonlocal busy, busy_h
        while waiting and busy < slots:
            pr = waiting.pop(0); busy += 1
            if pr["round"] == 0 and pr["t0"] >= start: pickup.append(t - pr["ready"])
            h = review(pr["lines"], split) * (0.5 if pr["round"] else 1.0)
            busy_h += max(0.0, min(t + h, end) - max(t, start))
            push(t + h, "reviewed", pr)
    while q:
        t, _, kind, x = heapq.heappop(q)
        if t > end and queue_end is None: queue_end = len(waiting)    # after the last day nothing new starts; the queue drains,
        if kind == "open":                                            # so changes still waiting are timed too, not dropped
            if t > end: continue
            lines = pick(sizes); auto = rng.random() < no_human
            for _ in range(split):
                opened += t >= start
                push(t + pick(ci), "ready", dict(t0=t, lines=max(1, lines / split), round=0, auto=auto))
            push(t + draw(code_h) / speedup + draw(other_h), "open", None)
        elif kind == "ready":
            if x["auto"]: push(t, "merge", x)
            else: x["ready"] = t; waiting.append(x); begin(t)
        elif kind == "reviewed":
            busy -= 1
            if x["round"] < 3 and rng.random() < p_changes: x["round"] += 1; push(t + pick(fix) + pick(ci), "ready", x)
            else: push(t, "merge", x)
            begin(t)
        else:
            if x["t0"] >= start: lead.append(t - x["t0"])
            merged += start <= t <= end
    return dict(lead=lead, pickup=pickup, opened=opened / split, merged=merged / split, queue_end=queue_end or 0, util=busy_h / (slots * days * 8))

if __name__ == "__main__":                                       # check the queue against the Erlang C formula
    import math, statistics
    for c, lam, mu in ((1, 0.7, 1.0), (2, 1.6, 1.0), (3, 2.4, 1.0)):
        a = lam / mu; rho = a / c
        pw = (a**c / math.factorial(c) / (1 - rho)) / (sum(a**k / math.factorial(k) for k in range(c)) + a**c / math.factorial(c) / (1 - rho))
        theory = pw / (c * mu - lam)
        waits = []
        for s in range(160):
            r = random.Random(1000 + s)
            waits += simulate(s, devs=400, code_h=0.0, other_h=400 / lam, slots=c, review=lambda *_: r.expovariate(mu), ci=(0.0,), p_changes=0, days=400, warmup=100, draw=lambda m: r.expovariate(1 / m) if m else 0.0)["pickup"]
        print(f"c={c} load={rho:.2f}  Erlang C mean wait {theory:.3f} h  simulated {statistics.mean(waits):.3f} h  (n={len(waits)})")
