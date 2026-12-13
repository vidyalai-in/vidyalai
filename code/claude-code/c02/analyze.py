"""Analyse c02 results.jsonl -> summary.json (+ printed tables)."""
import os
import json, math, random, re, sys
from collections import defaultdict
from pathlib import Path

OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c02"))
ARMS = ["vague", "vague_verify", "full", "full_verify", "vague_plan"]
TEST_RE = re.compile(r"\bpytest\b|\bunittest\b|\btox\b")

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z*z/n; c = p + z*z/(2*n); h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))
    return ((c-h)/d, (c+h)/d)

def mcnemar_exact(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k+1)) / 2**n
    return min(1.0, 2*p)

def boot_ci(xs, B=5000, seed=0):
    r = random.Random(seed); n = len(xs)
    if n == 0: return (None, None)
    ms = sorted(sum(r.choice(xs) for _ in range(n))/n for _ in range(B))
    return (ms[int(0.025*B)], ms[int(0.975*B)-1])

def events(path):
    out = []
    for line in Path(path).read_text().splitlines():
        try: out.append(json.loads(line))
        except json.JSONDecodeError:
            # cc_run's email redaction turns "\\n@pytest.mark..." into "\\<email>", breaking the JSON escape
            try: out.append(json.loads(line.replace("\\<email>", "\\n<email>")))
            except json.JSONDecodeError: out.append({"_bad": line})
    return out

def tool_uses(evs):
    for e in evs:
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use":
                    yield b

def is_test_path(p):
    p = p or ""
    return "/tests/" in p or "/test/" in p or Path(p).name.startswith("test_") or p.endswith("_test.py")

def run_features(rec, src_files):
    evs = events(rec["transcript"])
    f = dict(ran_tests=False, tests_before_edit=False, wrote_test=False, edits_src=0, n_bash=0,
             bash_cmds=[], first_src_edit=None, ran_python_before_edit=False)
    step = 0
    for b in tool_uses(evs):
        step += 1
        name, inp = b["name"], b.get("input", {})
        if name == "Bash":
            cmd = inp.get("command", ""); f["n_bash"] += 1; f["bash_cmds"].append(cmd[:200])
            if TEST_RE.search(cmd):
                f["ran_tests"] = True
                if f["first_src_edit"] is None: f["tests_before_edit"] = True
            if re.search(r"\bpython3?\b", cmd) and f["first_src_edit"] is None:
                f["ran_python_before_edit"] = True
        if name in ("Edit", "Write", "MultiEdit"):
            p = inp.get("file_path", "")
            if is_test_path(p): f["wrote_test"] = True
            elif p.endswith(".py"):
                f["edits_src"] += 1
                if f["first_src_edit"] is None: f["first_src_edit"] = step
    return f

def run_cost(rec):
    """Per-run list-price estimate. On a --resume run, total_cost_usd is the whole session's running
    total, so use the result event's model_usage_since_last_result (sum of costUSD per model)."""
    for e in reversed(events(rec["transcript"])):
        if e.get("type") == "result":
            mu = e.get("model_usage_since_last_result")
            if mu:
                return sum(v.get("costUSD") or 0 for v in mu.values())
            return e.get("total_cost_usd") or 0
    return rec.get("total_cost_usd") or 0

def load():
    rows = [json.loads(l) for l in (OUT / "results.jsonl").read_text().splitlines()]
    tasks = {}
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
    import cc_run
    for t in cc_run.load_tasks(): tasks[t["id"]] = t
    for r in rows:
        r["ok"] = bool(r["grade"].get("resolved"))
        rs = r["runs"]
        for x in rs:
            x["total_cost_usd"] = run_cost(x)
        r["error"] = any(x.get("is_error") for x in rs)
        for k in ("num_turns", "total_cost_usd", "input_tokens", "output_tokens", "cache_read", "cache_write", "wall_s", "n_tool_calls"):
            r[k] = sum((x.get(k) or 0) for x in rs)
        feats = [run_features(x, tasks[r["task"]]["src_files"]) for x in rs]
        ex = feats[-1]  # the run that edits (exec run for the plan arm)
        r["ran_tests"] = any(f["ran_tests"] for f in feats)
        r["ran_tests_exec"] = ex["ran_tests"]
        r["tests_before_edit"] = ex["tests_before_edit"] or (len(feats) > 1 and feats[0]["ran_tests"])
        r["wrote_test"] = any(f["wrote_test"] for f in feats)
        r["repro_before_edit"] = ex["ran_python_before_edit"] or (len(feats) > 1 and feats[0]["ran_python_before_edit"])
        r["denials"] = sum(x.get("permission_denials") or 0 for x in rs)
        r["subagents"] = sum((x.get("subagents") or 0) for x in rs)
        if r["arm"] == "vague_plan":
            pd = [l for l in r.get("plan_diff", "").splitlines() if l.strip() and ".plans" not in l]
            r["plan_touched_tree"] = bool(pd)
            r["plan_cost"] = rs[0].get("total_cost_usd") or 0
            r["plan_turns"] = rs[0].get("num_turns") or 0
    return rows, tasks

def main():
    rows, tasks = load()
    by = defaultdict(dict)
    for r in rows: by[r["arm"]][r["task"]] = r
    common = sorted(set.intersection(*[set(by[a]) for a in ARMS if by[a]])) if all(by[a] for a in ARMS) else None
    summ = {"arms": {}, "pairs": {}, "n_tasks_common": len(common) if common else 0}
    print(f"{'arm':14s} {'n':>3s} {'res':>4s} {'rate':>6s} {'CI':>13s} {'turns':>6s} {'cost':>8s} {'tests%':>6s} {'wall':>6s}")
    for a in ARMS:
        rs = list(by[a].values())
        if not rs: continue
        n = len(rs); k = sum(r["ok"] for r in rs); lo, hi = wilson(k, n)
        mean = lambda key: sum(r[key] for r in rs) / n
        d = dict(n=n, resolved=k, rate=k/n, ci=[lo, hi], errors=sum(r["error"] for r in rs),
                 turns=mean("num_turns"), turns_ci=boot_ci([r["num_turns"] for r in rs]),
                 cost=mean("total_cost_usd"), cost_ci=boot_ci([r["total_cost_usd"] for r in rs]),
                 input=mean("input_tokens"), output=mean("output_tokens"), cache_read=mean("cache_read"),
                 cache_write=mean("cache_write"), wall=mean("wall_s"), tool_calls=mean("n_tool_calls"),
                 ran_tests=sum(r["ran_tests"] for r in rs), ran_tests_exec=sum(r["ran_tests_exec"] for r in rs),
                 tests_before_edit=sum(r["tests_before_edit"] for r in rs),
                 repro_before_edit=sum(r["repro_before_edit"] for r in rs),
                 wrote_test=sum(r["wrote_test"] for r in rs), denials=sum(r["denials"] for r in rs),
                 subagents=sum(r["subagents"] for r in rs), total_cost=sum(r["total_cost_usd"] for r in rs),
                 failed=[r["task"] for r in rs if not r["ok"]])
        if a == "vague_plan":
            d["plan_touched_tree"] = sum(r["plan_touched_tree"] for r in rs)
            d["plan_cost"] = sum(r["plan_cost"] for r in rs) / n
            d["plan_turns"] = sum(r["plan_turns"] for r in rs) / n
        summ["arms"][a] = d
        print(f"{a:14s} {n:3d} {k:4d} {k/n:6.1%} ({lo:.2f}-{hi:.2f}) {d['turns']:6.1f} {d['cost']:8.4f} {d['ran_tests']/n:6.0%} {d['wall']:6.1f}")
    for a, b in [("vague", "full"), ("vague", "vague_verify"), ("full", "full_verify"), ("vague", "vague_plan"),
                 ("vague_verify", "vague_plan"), ("vague_verify", "full"), ("vague", "full_verify")]:
        ts = sorted(set(by[a]) & set(by[b]))
        if not ts: continue
        bw = sum(1 for t in ts if by[b][t]["ok"] and not by[a][t]["ok"])
        aw = sum(1 for t in ts if by[a][t]["ok"] and not by[b][t]["ok"])
        dc = [by[b][t]["total_cost_usd"] - by[a][t]["total_cost_usd"] for t in ts]
        summ["pairs"][f"{a}->{b}"] = dict(n=len(ts), b_wins=bw, a_wins=aw, p=mcnemar_exact(aw, bw),
                                          dcost=sum(dc)/len(dc), dcost_ci=boot_ci(dc))
        print(f"{a}->{b}: n={len(ts)} {b} wins {bw}, {a} wins {aw}, McNemar p={mcnemar_exact(aw, bw):.3f}, dcost={sum(dc)/len(dc):+.4f}")
    # per-task matrix
    summ["matrix"] = {t: {a: by[a][t]["ok"] for a in ARMS if t in by[a]} for t in sorted({r["task"] for r in rows})}
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))
    for t, m in summ["matrix"].items():
        if not all(m.values()): print(t, {a: int(v) for a, v in m.items()})

if __name__ == "__main__":
    main()
