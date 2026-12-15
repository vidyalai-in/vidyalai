"""Repair run records logged before cc_run.run_totals existed (2026-12-15).

A run whose stream holds more than one result event (a background subagent or shell woke it
after it first finished) was logged with only the last segment's turns, tokens and, in fresh
sessions, cost. This recomputes those fields from the saved transcript. Records with one
result event are left alone. Pass --write to rewrite files (each original kept as .bak-multires)."""
import json, os, sys, pathlib
sys.path.insert(0, os.path.dirname(__file__))
from cc_run import run_totals

FIELDS = ("run_cost_usd", "num_turns", "input_tokens", "output_tokens", "cache_read", "cache_write")
_cache = {}

def totals(tp):
    if tp not in _cache:
        p = pathlib.Path(os.path.expanduser(tp))
        res = []
        if p.exists():
            for line in p.read_text().splitlines():
                try:
                    e = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if e.get("type") == "result":
                    res.append(e)
        _cache[tp] = run_totals(res) if len(res) > 1 else None
    return _cache[tp]

def fix(o, changes):
    if isinstance(o, dict):
        if "transcript" in o and "run_cost_usd" in o and isinstance(o["transcript"], str):
            t = totals(o["transcript"])
            if t:
                before = {k: o.get(k) for k in FIELDS}
                for k in FIELDS:
                    if k in o or k == "run_cost_usd":
                        o[k] = t[k]
                o["n_results"] = t["n_results"]
                if before != {k: o.get(k) for k in FIELDS}:
                    changes.append((o.get("part"), o.get("arm"), o.get("task"), before["run_cost_usd"], o["run_cost_usd"],
                                    before["num_turns"], o["num_turns"]))
        for v in o.values():
            fix(v, changes)
    elif isinstance(o, list):
        for v in o:
            fix(v, changes)

def main(paths, write):
    for f in paths:
        lines = open(f).read().splitlines()
        out, changes = [], []
        for line in lines:
            try:
                o = json.loads(line)
            except json.JSONDecodeError:
                out.append(line); continue
            fix(o, changes)
            out.append(json.dumps(o))
        if changes:
            print(f"{f}: {len(changes)} records")
            for c in changes:
                print("   ", c)
            if write:
                os.replace(f, f + ".bak-multires")
                open(f, "w").write("\n".join(out) + "\n")

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--write"]
    main(args, "--write" in sys.argv)
