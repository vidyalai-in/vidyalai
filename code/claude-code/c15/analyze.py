"""Part 15 analysis: resolved rates (Wilson), wall time, requests, tokens per arm on the 14-task set.
Writes c15/summary.json. Pilots (note == "pilot") are excluded."""
import os
import json
import math
import random
import statistics as st
from pathlib import Path

C15 = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c15"))
rows = [json.loads(l) for l in (C15 / "results.jsonl").read_text().splitlines()]
rows = [r for r in rows if not r.get("note", "").startswith("pilot") and not r.get("invalid")]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0, c - h), min(1, c + h))


def boot(vals, iters=5000, seed=0):
    rnd = random.Random(seed)
    if not vals:
        return (None, None)
    ms = sorted(st.mean(rnd.choices(vals, k=len(vals))) for _ in range(iters))
    return (ms[int(0.025 * iters)], ms[int(0.975 * iters)])


def summarize(arm):
    rs = [r for r in rows if r["arm"] == arm]
    if not rs:
        return None
    k = sum(r["resolved"] for r in rs)
    out = dict(arm=arm, n=len(rs), resolved=k, rate=k / len(rs), wilson=wilson(k, len(rs)))
    wall = [r["wall_s"] for r in rs]
    out.update(wall_mean=st.mean(wall), wall_median=st.median(wall), wall_ci=boot(wall),
               timeouts=sum(bool(r.get("timed_out")) for r in rs))
    if arm == "cc-haiku":
        out.update(turns=st.mean(r["num_turns"] for r in rs), cost=st.mean(r["run_cost_usd"] for r in rs),
                   cost_ci=boot([r["run_cost_usd"] for r in rs]),
                   cache_read=st.mean(r["cache_read"] for r in rs), cache_write=st.mean(r["cache_write"] for r in rs),
                   input=st.mean(r["input_tokens"] for r in rs), output=st.mean(r["output_tokens"] for r in rs),
                   tool_calls=st.mean(r["n_tool_calls"] for r in rs))
    else:
        pr = [r["proxy"] for r in rs]
        out.update(model_requests=st.mean(p["model_requests"] for p in pr),
                   prompt_tokens=st.mean(p["prompt_tokens"] for p in pr),
                   output_tokens=st.mean(p["output_tokens"] for p in pr),
                   creds=sorted({c for p in pr for c in p["creds_seen"]}),
                   models=sorted({m for p in pr for m in p["models_seen"]}),
                   paths=sorted({x for p in pr for x in p["paths"]}))
        if arm == "cc-local":
            out.update(turns=st.mean((r["num_turns"] or 0) for r in rs),
                       subtypes={s: sum(r.get("subtype") == s for r in rs) for s in {r.get("subtype") for r in rs}},
                       api_key_source=sorted({str(r.get("api_key_source")) for r in rs}),
                       sandbox=sorted({str(r.get("sandbox_enabled")) for r in rs}),
                       tool_calls=st.mean(r["n_tool_calls"] for r in rs))
        else:
            out.update(steps=st.mean(r["oc_steps"] for r in rs), tool_calls=st.mean(len(r["oc_tools"]) for r in rs))
    out["per_task"] = {r["task"] + f":r{r['rep']}": r["resolved"] for r in rs}
    return out


summary = {a: summarize(a) for a in ("cc-haiku", "oc-local", "cc-local")}
(C15 / "summary.json").write_text(json.dumps(summary, indent=1))
for a, s in summary.items():
    if s:
        print(a, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items() if k != "per_task"})
