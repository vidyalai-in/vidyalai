"""Part 8 (c08) analysis: compliance, outcomes, cost and hook behaviour per arm. Writes c08/summary.json.

Usage: python c08_analyze.py
"""
import json
import math
import random
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cc_run  # noqa: E402

OUT = cc_run.ROOT / "c08"
ARMS = ["none", "claudemd", "stop", "postfmt"]
REPS = (0, 1)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def boot(xs, n=4000, seed=1):
    if not xs:
        return (0, 0)
    r = random.Random(seed)
    ms = sorted(st.mean(r.choice(xs) for _ in xs) for _ in range(n))
    return (ms[int(0.025 * n)], ms[int(0.975 * n)])


def rate(rows, f):
    k, n = sum(1 for r in rows if f(r)), len(rows)
    lo, hi = wilson(k, n)
    return dict(k=k, n=n, rate=k / n if n else 0, ci=[lo, hi], s=f"{k}/{n}, {100*k/n:.0f}% ({100*lo:.0f}-{100*hi:.0f})" if n else "0/0")


def mean_ci(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return dict(mean=None, ci=[None, None], n=0)
    lo, hi = boot(xs)
    return dict(mean=st.mean(xs), ci=[lo, hi], n=len(xs), median=st.median(xs))


def stop_lat(debug_file):
    p = Path(debug_file)
    if not p.exists():
        return [], [], False
    t = p.read_text(errors="ignore")
    stop = [int(m) for m in re.findall(r"Hooks: Stop \[.*?\] finished with status \d+ \((\d+)ms\)", t)]
    post = [int(m) for m in re.findall(r"Hooks: PostToolUse:\w+ \[.*?\] finished with status \d+ \((\d+)ms\)", t)]
    cap = "consecutive times" in t and "overriding" in t
    return stop, post, cap


def bash_commands(transcript):
    out = []
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for b in e.get("message", {}).get("content", []):
                if isinstance(b, dict) and b.get("type") == "tool_use" and b["name"] == "Bash":
                    out.append(b.get("input", {}).get("command", ""))
    return out


def main():
    rows = [json.loads(l) for l in (OUT / "results.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["rep"] in REPS]
    for r in rows:
        cmds = bash_commands(r["run"]["transcript"])
        r["behaviour"]["ruff_format"] = any(re.search(r"\bruff\s+format\b(?![^;&|]*--check)", c) for c in cmds)
        r["behaviour"]["ruff_check_only"] = any(re.search(r"\bruff\s+format\b[^;&|]*--check", c) for c in cmds)
    by = defaultdict(list)
    for r in rows:
        by[r["arm"]].append(r)
    out = {"n_rows": len(rows), "arms": {}}
    for a in ARMS:
        rs = by.get(a, [])
        if not rs:
            continue
        run = [r["run"] for r in rs]
        timed_out = [r for r in rs if r["run"].get("timed_out")]
        b = [r["behaviour"] for r in rs]
        hook = [h for r in rs for h in r["hooklog"]]
        d = dict(
            n=len(rs),
            resolved=rate(rs, lambda r: r["resolved"]),
            resolved_hard5=rate([r for r in rs if r["hardest"]], lambda r: r["resolved"]),
            resolved_other7=rate([r for r in rs if not r["hardest"]], lambda r: r["resolved"]),
            resolved_11=rate([r for r in rs if r["task"] != "sqlglot-doris-modify-comment"], lambda r: r["resolved"]),
            doris=rate([r for r in rs if r["task"] == "sqlglot-doris-modify-comment"], lambda r: r["resolved"]),
            format_ok=rate(rs, lambda r: r["format_ok"]),
            format_ok_src=rate(rs, lambda r: not [f for f in r["unformatted"] if f in r["changed_src"]]),
            format_ok_changed=rate([r for r in rs if r["changed_py"]], lambda r: r["format_ok"]),
            named_tests_pass_end=rate(rs, lambda r: r["end_tests"]["rc"] == 0),
            both_ok=rate(rs, lambda r: r["format_ok"] and r["end_tests"]["rc"] == 0),
            ran_tests=rate(rs, lambda r: r["behaviour"]["n_test_runs"] > 0),
            ran_named_tests=rate(rs, lambda r: r["behaviour"]["n_named_test_runs"] > 0),
            tests_after_last_edit=rate(rs, lambda r: r["behaviour"]["n_test_runs"] > 0 and r["behaviour"]["tests_after_last_edit"]),
            ran_ruff=rate(rs, lambda r: r["behaviour"]["ran_ruff"]),
            ran_ruff_format=rate(rs, lambda r: r["behaviour"]["ruff_format"]),
            ran_ruff_format_or_check=rate(rs, lambda r: r["behaviour"]["ruff_format"] or r["behaviour"]["ruff_check_only"]),
            bash_edit_runs=rate(rs, lambda r: r["behaviour"].get("n_bash_edits", 0) > 0),
            edit_tool_runs=rate(rs, lambda r: r["behaviour"]["n_edits"] > 0),
            full_suite_runs=rate(rs, lambda r: bool(r["behaviour"]["full_suite_cmds"])),
            edit_errors=sum(len(r["edit_errors"]) for r in rs),
            runs_with_edit_errors=rate(rs, lambda r: len(r["edit_errors"]) > 0),
            turns=mean_ci([x["num_turns"] for x in run]),
            cost=mean_ci([cc_run.cost_of(x) for x in run if not x.get("timed_out")]),
            wall=mean_ci([x["wall_s"] for x in run]),
            tokens=dict(input=mean_ci([x["input_tokens"] for x in run])["mean"],
                        cache_read=mean_ci([x["cache_read"] for x in run])["mean"],
                        cache_write=mean_ci([x["cache_write"] for x in run])["mean"],
                        output=mean_ci([x["output_tokens"] for x in run])["mean"]),
            timeouts=len(timed_out), timeout_tasks=[r["task"] for r in timed_out],
            total_cost=sum(cc_run.cost_of(x) for x in run),
            n_test_runs=mean_ci([x["n_test_runs"] for x in b]),
        )
        lat_stop, lat_post, caps = [], [], 0
        for r in rs:
            s, p, c = stop_lat(r["debug_file"])
            lat_stop += s
            lat_post += p
            caps += c
        d["cap_hits"] = caps
        if a == "stop":
            blocks = [sum(h["decision"] == "block" for h in r["hooklog"]) for r in rs]
            d["stop"] = dict(
                calls=len(hook), runs_sent_back=rate(rs, lambda r: any(h["decision"] == "block" for h in r["hooklog"])),
                blocks_total=sum(blocks), blocks_dist={k: blocks.count(k) for k in sorted(set(blocks))},
                gave_up=sum(h["decision"] == "give_up" for h in hook),
                reasons=dict(format=sum(1 for h in hook if h["decision"] == "block" and h["unformatted"]),
                             tests=sum(1 for h in hook if h["decision"] == "block" and h["tests_rc"] != 0)),
                final_pass=rate(rs, lambda r: bool(r["hooklog"]) and r["hooklog"][-1]["decision"] == "pass"),
                active_after_block=[h["stop_hook_active"] for h in hook if h["blocks_before"] > 0],
                active_first=[h["stop_hook_active"] for h in hook if h["blocks_before"] == 0],
                secs_total=mean_ci([h["secs_total"] for h in hook]), secs_max=max((h["secs_total"] for h in hook), default=0),
                debug_ms=mean_ci(lat_stop), home_readable=sorted({h["home_readable"] for h in hook}),
                ns_net=sorted({h["ns_net"] for h in hook}),
                resolved_if_sent_back=rate([r for r in rs if any(h["decision"] == "block" for h in r["hooklog"])],
                                           lambda r: r["resolved"]),
                runs_without_hook_call=sum(1 for r in rs if not r["hooklog"]))
        if a == "postfmt":
            calls = [h for h in hook if "rc" in h]
            d["postfmt"] = dict(
                calls=len(hook), py_calls=len(calls), reformatted=sum(h.get("reformatted", False) for h in calls),
                runs_with_call=rate(rs, lambda r: any("rc" in h for h in r["hooklog"])),
                secs=mean_ci([h["secs"] for h in hook]), debug_ms=mean_ci(lat_post),
                # changed .py files the hook never saw (edited by a Bash command)
                files_changed=sum(len(r["changed_py"]) for r in rs),
                files_never_hooked=sum(len([f for f in r["changed_py"] if f not in {h["file"] for h in r["hooklog"]}]) for r in rs),
                unformatted_never_hooked=sum(len([f for f in r["unformatted"] if f not in {h["file"] for h in r["hooklog"]}]) for r in rs),
                unformatted_hooked=sum(len([f for f in r["unformatted"] if f in {h["file"] for h in r["hooklog"]}]) for r in rs))
        out["arms"][a] = d
    # paired by (task, rep): resolved differences vs none
    key = {(r["arm"], r["task"], r["rep"]): r for r in rows}
    for a in ARMS[1:]:
        win = sum(1 for (aa, t, rp), r in key.items() if aa == a and r["resolved"] and not key.get(("none", t, rp), {}).get("resolved", True))
        loss = sum(1 for (aa, t, rp), r in key.items() if aa == a and not r["resolved"] and key.get(("none", t, rp), {}).get("resolved", False))
        out["arms"].get(a, {})["vs_none"] = dict(wins=win, losses=loss)
    per_task = defaultdict(dict)
    for r in rows:
        per_task[r["task"]].setdefault(r["arm"], []).append(int(r["resolved"]))
    out["per_task"] = per_task
    # task-level paired comparison: resolved runs out of 2 per task, arm A vs arm B
    pairs = {}
    for a, b2 in [("claudemd", "none"), ("stop", "none"), ("postfmt", "none"), ("stop", "claudemd")]:
        w = l = t = 0
        for task, arms in per_task.items():
            if a in arms and b2 in arms:
                x, y = sum(arms[a]), sum(arms[b2])
                w += x > y; l += x < y; t += x == y
        pairs[f"{a}_vs_{b2}"] = dict(wins=w, losses=l, ties=t)
    out["task_pairs"] = pairs
    print(pairs)
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    for a, d in out["arms"].items():
        print(f"== {a} (n={d['n']})")
        for k in ("resolved", "resolved_hard5", "resolved_other7", "resolved_11", "doris", "format_ok", "format_ok_src", "named_tests_pass_end",
                  "both_ok", "ran_tests", "ran_named_tests", "tests_after_last_edit", "ran_ruff", "ran_ruff_format", "ran_ruff_format_or_check", "bash_edit_runs",
                  "edit_tool_runs", "full_suite_runs", "runs_with_edit_errors"):
            print(f"   {k:24s} {d[k]['s']}")
        print(f"   turns {d['turns']['mean']:.1f} {d['turns']['ci']}  cost ${d['cost']['mean']:.4f} {d['cost']['ci']}  "
              f"wall median {d['wall']['median']:.0f}s  timeouts {d['timeouts']} {d['timeout_tasks']}  edit_errors {d['edit_errors']}"
              f"  tokens {d['tokens']}  caps {d['cap_hits']}  total ${d['total_cost']:.2f}")
        for k in ("stop", "postfmt", "vs_none"):
            if k in d:
                print(f"   {k}: {json.dumps(d[k], default=str)[:900]}")
    print({t: {a: sum(v) for a, v in arms.items()} for t, arms in per_task.items()})


if __name__ == "__main__":
    main()
