"""How many merged PRs before a pilot can answer? Baseline: the three months before it.
Usage: python3 pilot_size.py REVERT_SHARE PILOT_PRS_PER_MONTH [hours.txt]   (hours.txt: hours from opened to merged, one per line)"""
import math, statistics, sys

base, per_month = float(sys.argv[1]), float(sys.argv[2])
Z = statistics.NormalDist().inv_cdf
need, extra = Z(.975) + Z(.8), 1 + 1 / 3          # two-sided 5% test, 80% power; a baseline three times the pilot
show = lambda label, n: print(f"{label:34}{math.ceil(n):7,} pilot PRs = {n / per_month:5.1f} months")
for worse in (1.5, 2, 5):
    p = base * worse; mean = (p + 3 * base) / 4
    n = (Z(.975) * math.sqrt(mean * (1 - mean) * extra) + Z(.8) * math.sqrt(p * (1 - p) + base * (1 - base) / 3)) ** 2 / (p - base) ** 2
    show(f"reverts {base:.1%} -> {p:.1%}", n)
if len(sys.argv) > 3:
    spread = statistics.stdev(math.log(max(float(h), 1 / 60)) for h in open(sys.argv[3]) if h.strip())
    for drop in (.25, .5): show(f"median time {drop:.0%} lower (estimate)", need ** 2 * spread ** 2 * extra / math.log(1 - drop) ** 2)
bad, gain = 2 * base, math.log((1 - base) / (1 - 2 * base))          # stop line: tuned to catch reverts doubling
print("stop when reverts reach:", ", ".join(f"{math.ceil((math.log(20) + n * gain) / (math.log(bad / base) + gain))} in {n} PRs" for n in (25, 50, 100, 200, 500)))
