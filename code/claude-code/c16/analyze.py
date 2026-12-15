"""Part 16 analysis: results.jsonl (+ transcripts) -> summary.json. Main runs only (rep < 90).

Usage: python analyze.py [results.jsonl] [summary.json]
"""
import os
import json
import math
import random
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RES = Path(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.cache/vidyalai-scratch/c16/results.jsonl"))
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/.cache/vidyalai-scratch/c16/summary.json"))
ARMS = ["default", "configured", "haiku_high", "sonnet_default", "sonnet_configured"]


def wilson(k, n, z=1.96):
    if n == 0:
        return [0, 0]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def boot(xs, f=st.mean, b=4000, seed=1):
    if len(xs) < 2:
        return [xs[0], xs[0]] if xs else [0, 0]
    r = random.Random(seed)
    v = sorted(f([r.choice(xs) for _ in xs]) for _ in range(b))
    return [v[int(0.025 * b)], v[int(0.975 * b) - 1]]


PYTEST = re.compile(r"\bpytest\b")


def bash_stats(transcript):
    """Test commands, whole-folder test runs, scratch-dir use, first-request tokens."""
    n_test = whole = scratch_tmp = scratch_repo = 0
    first = None
    if not transcript or not Path(transcript).exists():
        return {}
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") != "assistant":
            continue
        u = e.get("message", {}).get("usage") or {}
        if first is None and u:
            first = (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
        for b in e["message"].get("content", []):
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            inp = b.get("input") or {}
            cmd = inp.get("command") or ""
            path = inp.get("file_path") or ""
            if b["name"] == "Bash" and PYTEST.search(cmd):
                n_test += 1
                tail = cmd[PYTEST.search(cmd).end():].split("|")[0].split("&&")[0]
                if not re.search(r"\.py\b|::", tail):
                    whole += 1
            if "/tmp/" in cmd or path.startswith("/tmp/"):
                scratch_tmp += 1
            if ".scratch/" in cmd or ".scratch/" in path:
                scratch_repo += 1
    return dict(test_cmds=n_test, whole_runs=whole, tmp_refs=scratch_tmp, scratch_refs=scratch_repo, first_req_tokens=first)


def summarize(rows):
    k = sum(r["resolved"] for r in rows)
    n = len(rows)
    costs = [r["cost"] for r in rows]
    out = dict(n=n, resolved=k, rate=round(100 * k / n, 1) if n else 0, ci=wilson(k, n))
    if not n:
        return out
    out.update(
        cost_mean=st.mean(costs), cost_ci=boot(costs), cost_median=st.median(costs), cost_total=sum(costs),
        cost_per_resolved=(sum(costs) / k) if k else None,
        turns_mean=st.mean(r["num_turns"] or 0 for r in rows), turns_median=st.median(r["num_turns"] or 0 for r in rows),
        wall_mean=st.mean(r["wall_s"] for r in rows), wall_ci=boot([r["wall_s"] for r in rows]),
        wall_median=st.median(r["wall_s"] for r in rows),
        input_mean=st.mean(r.get("input_tokens") or 0 for r in rows),
        cache_read_mean=st.mean(r.get("cache_read") or 0 for r in rows),
        cache_write_mean=st.mean(r.get("cache_write") or 0 for r in rows),
        output_mean=st.mean(r.get("output_tokens") or 0 for r in rows),
        timeouts=sum(bool(r["timed_out"]) for r in rows),
        grader_timeouts=sum(bool(r.get("grader_timeout")) for r in rows),
        denials_mean=st.mean(r.get("permission_denials") or 0 for r in rows),
        runs_with_denial=sum(1 for r in rows if r.get("permission_denials")),
        test_cmds_mean=st.mean(r["bs"].get("test_cmds", 0) for r in rows),
        whole_runs_runs=sum(1 for r in rows if r["bs"].get("whole_runs")),
        tmp_runs=sum(1 for r in rows if r["bs"].get("tmp_refs")),
        scratch_runs=sum(1 for r in rows if r["bs"].get("scratch_refs")),
        first_req_median=st.median([r["bs"].get("first_req_tokens") or 0 for r in rows]),
        versions=sorted({r.get("cc_version") or "?" for r in rows}),
        sandbox_all=all(r.get("sandbox_enabled") is True for r in rows),
        key_none_all=all(r.get("api_key_source") in (None, "none") for r in rows),
    )
    return out


def wlt(by, a, b, tasks):
    w = l = t = 0
    for task in tasks:
        ra = [x["resolved"] for x in by[(task, a)]]
        rb = [x["resolved"] for x in by[(task, b)]]
        if not ra or not rb:
            continue
        pa, pb = sum(ra) / len(ra), sum(rb) / len(rb)
        w += pa > pb
        l += pa < pb
        t += pa == pb
    return [w, l, t]


def main():
    rows = [json.loads(l) for l in RES.read_text().splitlines()]
    rows = [r for r in rows if r["rep"] < 90 and r["arm"] in ARMS]
    for r in rows:
        r["cost"] = r.get("run_cost_usd") if r.get("run_cost_usd") is not None else (r.get("total_cost_usd") or 0)
        r["bs"] = bash_stats(r.get("transcript"))
    tasks = sorted({r["task"] for r in rows})
    hard = sorted({r["task"] for r in rows if r["hard"]})
    by = defaultdict(list)
    for r in rows:
        by[(r["task"], r["arm"])].append(r)
    S = {"arms": {}, "per_task": {}, "wlt": {}}
    for a in ARMS:
        ar = [r for r in rows if r["arm"] == a]
        S["arms"][a] = dict(all=summarize(ar), hard=summarize([r for r in ar if r["hard"]]),
                            other=summarize([r for r in ar if not r["hard"]]))
    for t in tasks:
        S["per_task"][t] = {a: [int(x["resolved"]) for x in by[(t, a)]] for a in ARMS}
        S["per_task"][t]["cost"] = {a: round(st.mean(x["cost"] for x in by[(t, a)]), 4) for a in ARMS if by[(t, a)]}
    S["wlt"]["configured_vs_default_all"] = wlt(by, "configured", "default", tasks)
    S["wlt"]["configured_vs_default_hard"] = wlt(by, "configured", "default", hard)
    S["wlt"]["high_vs_default_all"] = wlt(by, "haiku_high", "default", tasks)
    S["wlt"]["high_vs_default_hard"] = wlt(by, "haiku_high", "default", hard)
    S["wlt"]["sonnet_vs_default_all"] = wlt(by, "sonnet_default", "default", tasks)
    S["wlt"]["sonnet_vs_default_hard"] = wlt(by, "sonnet_default", "default", hard)
    S["wlt"]["sonnet_cfg_vs_sonnet_hard"] = wlt(by, "sonnet_configured", "sonnet_default", hard)
    S["hard_tasks"] = hard
    S["n_rows"] = len(rows)
    OUT.write_text(json.dumps(S, indent=1, default=float))
    for a in ARMS:
        d = S["arms"][a]
        if not d["all"]["n"]:
            continue
        x = d["all"]
        print(f"{a:18s} all {x['resolved']}/{x['n']} {x['ci']} hard {d['hard']['resolved']}/{d['hard']['n']} {d['hard']['ci']} "
              f"other {d['other']['resolved']}/{d['other']['n']} cost mean ${x['cost_mean']:.4f} {[round(c,4) for c in x['cost_ci']]} "
              f"med ${x['cost_median']:.4f} per-resolved ${x['cost_per_resolved'] or 0:.4f} turns {x['turns_mean']:.1f} "
              f"wall med {x['wall_median']:.0f}s tests {x['test_cmds_mean']:.1f} whole {x['whole_runs_runs']} "
              f"deny {x['denials_mean']:.2f} ({x['runs_with_denial']}) tmp {x['tmp_runs']} scratch {x['scratch_runs']} "
              f"TO {x['timeouts']} GTO {x['grader_timeouts']} first {x['first_req_median']} v {x['versions']}")
    print(S["wlt"])


if __name__ == "__main__":
    main()
