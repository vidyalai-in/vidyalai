"""Tokens the model read on each work turn, per arm, for one session (for the context-growth chart).
Usage: growth.py RUNDIR SEED OUT.json   (also prints mean tokens read per work call by arm over all sessions)"""
import json, re, sys
from pathlib import Path
from collections import defaultdict

rundir, seed, outp = Path(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
ARMS = ["full", "window", "summary", "brief", "notes"]


def read_tokens(u):
    return (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)


out = {}
for a in ARMS:
    pts = {}
    comps = []
    for line in (rundir / f"{a}-s{seed}.jsonl").open():
        d = json.loads(line)
        if "usage" not in d:
            continue
        m = re.match(r"turn(\d+)$", d["note"])
        if m:
            t = int(m.group(1))
            pts.setdefault(t, read_tokens(d["usage"]))  # first call of the turn (before any notes round trip)
        elif d["note"].startswith("compact@"):
            comps.append([int(d["note"][8:]), read_tokens(d["usage"])])
    out[a] = dict(turns=sorted(pts.items()), compactions=comps)
Path(outp).write_text(json.dumps(out))

# mean and max tokens read per work call over every session
agg = defaultdict(list)
for p in rundir.glob("*.jsonl"):
    a = p.stem.rsplit("-s", 1)[0]
    for line in p.open():
        d = json.loads(line)
        if "usage" in d and d["note"].startswith("turn"):
            agg[a].append(read_tokens(d["usage"]))
for a in ARMS:
    v = agg[a]
    if v:
        print(f"{a:8s} work calls {len(v):5d} mean read {sum(v)/len(v):8.0f} max {max(v)}")
