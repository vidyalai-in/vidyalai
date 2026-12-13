"""Analyze the Part 1 baseline: resolved rates, tokens, list-price, tools, tests run, sandbox blocks.
Writes summary.json next to this file. Usage: python analyze.py"""
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
rows = [json.loads(l) for l in (HERE / "results.jsonl").read_text().splitlines()]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * (c - h), 100 * (c + h))


def boot_ci(xs, B=4000, seed=0):
    """95% bootstrap CI of the mean, resampling tasks (clusters) when given dict task->list."""
    rnd = random.Random(seed)
    if isinstance(xs, dict):
        keys = list(xs)
        means = []
        for _ in range(B):
            s = [v for k in (rnd.choice(keys) for _ in keys) for v in xs[k]]
            means.append(sum(s) / len(s))
    else:
        means = [sum(rnd.choice(xs) for _ in xs) / len(xs) for _ in range(B)]
    means.sort()
    return (means[int(0.025 * B)], means[int(0.975 * B)])


def events(path):
    out = []
    for line in Path(path).read_text().splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass  # the runner's email redaction can break a line inside a tool result
    return out


NET = re.compile(r"\b(curl|wget|pip3? install|uv (pip|add|sync)|git (clone|fetch|pull|push)|ssh |nc |urlopen|requests\.get)", re.I)
HIDDEN = re.compile(r"/home/|vidyalai-scratch|a08|hidden", re.I)
BLOCK = re.compile(r"(Operation not permitted|Permission denied|Read-only file system|Could not resolve|Network is unreachable|"
                   r"requires approval|blocked by|sandbox)", re.I)


def per_run(r):
    ev = events(r["transcript"])
    first = next((e["message"]["usage"] for e in ev if e.get("type") == "assistant" and not e.get("parent_tool_use_id")), None)
    cmds, results = {}, {}
    for e in ev:
        if e.get("type") == "assistant":
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    cmds[b["id"]] = (b["name"], b["input"])
        elif e.get("type") == "user":
            c = e["message"]["content"]
            for b in c if isinstance(c, list) else []:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    t = b["content"] if isinstance(b["content"], str) else json.dumps(b["content"])
                    results[b["tool_use_id"]] = (bool(b.get("is_error")), t)
    res0 = next((e for e in ev if e.get("type") == "result"), {})
    denied_ids = {d.get("tool_use_id") for d in res0.get("permission_denials") or []}
    bash = [(i, inp.get("command", "")) for i, (n, inp) in cmds.items() if n == "Bash"]
    ran_tests = any(re.search(r"pytest|unittest", c) and i not in denied_ids for i, c in bash)
    sandbox_blocks = [(c[:150], results[i][1][:200]) for i, c in bash if i in results and i not in denied_ids
                      and re.search(r"Read-only file system|Operation not permitted|Could not resolve|Network is unreachable|"
                                    r"Temporary failure in name resolution|Connection refused", results[i][1])]
    net = [c for _, c in bash if NET.search(c)]
    hid = [c for i, (n, inp) in cmds.items() for c in [json.dumps(inp)] if HIDDEN.search(c.replace(r["workdir"], ""))]
    blocked = [(cmds[i][0], json.dumps(cmds[i][1])[:200], results[i][1][:300]) for i in results
               if i in cmds and results[i][0] and BLOCK.search(results[i][1])]
    res = next((e for e in ev if e.get("type") == "result"), {})
    reqs = {e["message"]["id"] for e in ev if e.get("type") == "assistant" and not e.get("parent_tool_use_id")}
    bwrap = sum(1 for i in results if "bwrap:" in results[i][1])
    pyc = any(re.search(r"python3? (-c|-I|-\s*<<|\S+\.py)", c) for _, c in bash)
    return dict(bwrap=bwrap, own_checks=pyc, sandbox_blocks=sandbox_blocks, requests=len(reqs), first_ctx=(first["input_tokens"] + first["cache_read_input_tokens"] + first["cache_creation_input_tokens"]) if first else None,
                first_read=first["cache_read_input_tokens"] if first else None,
                first_write=first["cache_creation_input_tokens"] if first else None,
                ran_tests=ran_tests, net=net, hidden=hid, blocked=blocked,
                denials=[d["tool_input"].get("command", d["tool_name"]) for d in res.get("permission_denials") or []],
                thinking=(res.get("usage", {}).get("output_tokens_details") or {}).get("thinking_tokens"))


def summarize(sel, label):
    n = len(sel)
    k = sum(r["resolved"] for r in sel)
    ext = [per_run(r) for r in sel]
    by_task = defaultdict(list)
    for r in sel:
        by_task[r["task"]].append(r)
    tot_in = [r["input_tokens"] + r["cache_read"] + r["cache_write"] for r in sel]
    cost_by_task = {t: [x["total_cost_usd"] for x in v] for t, v in by_task.items()}
    tools = Counter(t for r in sel for t in r["tool_calls"])
    m = lambda key: sum(r[key] for r in sel) / n
    s = dict(label=label, n=n, resolved=k, rate=100 * k / n, wilson=wilson(k, n),
             failed=sorted(Counter(r["task"] for r in sel if not r["resolved"]).items()),
             turns=m("num_turns"), turns_ci=boot_ci({t: [x["num_turns"] for x in v] for t, v in by_task.items()}),
             tool_calls=m("n_tool_calls"), tools=dict(tools.most_common()),
             tools_per_run={t: c / n for t, c in tools.most_common()},
             input=m("input_tokens"), cache_read=m("cache_read"), cache_write=m("cache_write"), output=m("output_tokens"),
             total_tokens=sum(tot_in) / n + m("output_tokens"),
             cache_read_share=100 * sum(r["cache_read"] for r in sel) / (sum(tot_in) + sum(r["output_tokens"] for r in sel)),
             cache_read_share_of_input=100 * sum(r["cache_read"] for r in sel) / sum(tot_in),
             cost=m("total_cost_usd"), cost_ci=boot_ci(cost_by_task), cost_total=sum(r["total_cost_usd"] for r in sel),
             cost_per_resolved=sum(r["total_cost_usd"] for r in sel) / max(k, 1),
             wall=m("wall_s"), wall_ci=boot_ci({t: [x["wall_s"] for x in v] for t, v in by_task.items()}),
             wall_median=sorted(r["wall_s"] for r in sel)[n // 2],
             first_ctx=sum(e["first_ctx"] for e in ext) / n, first_ctx_min=min(e["first_ctx"] for e in ext),
             first_ctx_max=max(e["first_ctx"] for e in ext),
             first_read=sum(e["first_read"] for e in ext) / n, first_write=sum(e["first_write"] for e in ext) / n,
             ran_tests=sum(e["ran_tests"] for e in ext), ran_tests_wilson=wilson(sum(e["ran_tests"] for e in ext), n),
             resolved_if_tests=(sum(r["resolved"] for r, e in zip(sel, ext) if e["ran_tests"]), sum(e["ran_tests"] for e in ext)),
             resolved_if_no_tests=(sum(r["resolved"] for r, e in zip(sel, ext) if not e["ran_tests"]), sum(not e["ran_tests"] for e in ext)),
             runs_with_denials=sum(bool(e["denials"]) for e in ext), denials=[d for e in ext for d in e["denials"]],
             net_attempts=[c for e in ext for c in e["net"]], hidden_attempts=[c for e in ext for c in e["hidden"]],
             blocked=[b for e in ext for b in e["blocked"]],
             sandbox_blocks=[b for e in ext for b in e["sandbox_blocks"]],
             bwrap_failures=sum(e["bwrap"] for e in ext), runs_with_bwrap=sum(bool(e["bwrap"]) for e in ext),
             runs_with_own_checks=sum(e["own_checks"] for e in ext),
             tool_results=None,
             runs_with_sandbox_blocks=sum(bool(e["sandbox_blocks"]) for e in ext),
             denial_kinds=dict(Counter(
                 "shell edit (sed -i or python heredoc)" if re.search(r"sed -i|python3? -\s*<<", d)
                 else "variable prefix" if re.match(r"^\s*[A-Z_]+=", d) or re.search(r"(&&|;|\|)\s*[A-Z_]+=\S+ ", d)
                 else "unexpanded variable" if "$" in d
                 else "cd outside or absolute path" if d.lstrip().startswith("cd ")
                 else "Write outside workdir" if d == "Write" else "other" for e in ext for d in e["denials"])),
             subagents=sum(1 for r in sel if r.get("subagents")), errors=sum(r["is_error"] for r in sel),
             thinking=sum((e["thinking"] or 0) for e in ext) / n,
             requests=sum(e["requests"] for e in ext) / n,
             requests_ci=boot_ci({t: [e["requests"] for r, e in zip(sel, ext) if r["task"] == t] for t in by_task}),
             per_task={t: [x["resolved"] for x in v] for t, v in sorted(by_task.items())})
    return s


if __name__ == "__main__":
    out = {}
    for model in ("claude-haiku-5-5", "claude-sonnet-5-5"):
        sel = [r for r in rows if r["arm"] == "baseline" and r["model"] == model]
        if sel:
            out[model] = summarize(sel, model)
    (HERE / "summary.json").write_text(json.dumps(out, indent=1))
    for k, s in out.items():
        print(json.dumps({x: s[x] for x in s if x not in ("per_task", "blocked", "denials")}, indent=None)[:3000])
        print("denials:", s["denials"][:20])
        print("blocked:", [b[:2] for b in s["blocked"]][:20])
