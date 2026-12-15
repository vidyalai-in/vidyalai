"""Part 14 analysis: Java fixbot (c14/results.jsonl) vs Python fixbot (c13/results.jsonl, arm "fixbot").

Writes c14/summary.json. Wilson intervals for rates, bootstrap (10,000 resamples, seed 14) for means.
"""
import os
import json
import math
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(os.path.expanduser("~/.cache/vidyalai-scratch"))
C14, C13 = ROOT / "c14", ROOT / "c13"
HARD5 = {"sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc", "sqlglot-tsql-extract-dow-doy",
         "sqlglot-snowflake-show-semantic", "tomlkit-arrays-edit-composite"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def boot(xs, f=statistics.mean, n=10000, seed=14):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    rng = random.Random(seed)
    ms = sorted(f([rng.choice(xs) for _ in xs]) for _ in range(n))
    return dict(mean=f(xs), lo=ms[int(0.025 * n)], hi=ms[int(0.975 * n)], n=len(xs), median=statistics.median(xs),
                min=min(xs), max=max(xs))


def load(path, arm):
    rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    return [r for r in rows if r["arm"] == arm and not str(r.get("note", "")).startswith("pilot")
            and r.get("rep") in (0, 1)]


def stats(rows):
    n = len(rows)
    k = sum(1 for r in rows if r["resolved"])
    h = [r for r in rows if r["task"] in HARD5]
    o = [r for r in rows if r["task"] not in HARD5]
    kh, ko = sum(r["resolved"] for r in h), sum(r["resolved"] for r in o)
    so = [r.get("structured_output") or {} for r in rows]
    claimed_fixed = [r for r in rows if (r.get("structured_output") or {}).get("status") == "fixed"]
    tok = lambda key: boot([r.get(key) for r in rows])
    return dict(
        n=n, resolved=k, rate=round(100 * k / n, 1) if n else None, ci=wilson(k, n),
        hard5=dict(k=kh, n=len(h), ci=wilson(kh, len(h))), other7=dict(k=ko, n=len(o), ci=wilson(ko, len(o))),
        cost=boot([r.get("run_cost_usd") for r in rows]), cost_total=sum(r.get("run_cost_usd") or 0 for r in rows),
        turns=boot([r.get("num_turns") for r in rows]), wall=boot([r.get("wall_s") for r in rows]),
        sdk_wall=boot([r.get("sdk_wall_s") for r in rows]), t_init=boot([r.get("t_init_s") for r in rows]),
        t_first=boot([r.get("t_first_assistant_s") for r in rows]),
        t_connect=boot([r.get("t_connect_s") for r in rows]),
        input_tokens=tok("input_tokens"), output_tokens=tok("output_tokens"), cache_read=tok("cache_read"),
        cache_write=tok("cache_write"),
        structured_present=sum(1 for s in so if s), status_counts={s: sum(1 for x in so if x.get("status") == s)
                                                                   for s in ("fixed", "not_fixed", "gave_up")},
        claimed_fixed_unresolved=sum(1 for r in claimed_fixed if not r["resolved"]),
        runs_with_run_tests=sum(1 for r in rows if r.get("run_tests")), run_tests_calls=sum(r.get("run_tests") or 0 for r in rows),
        runs_with_bash_pytest=sum(1 for r in rows if r.get("bash_pytest")),
        bash_pytest_calls=sum(r.get("bash_pytest") or 0 for r in rows),
        hook_denials=sum(len(r.get("hook_denials") or []) for r in rows),
        hook_denial_cmds=[d for r in rows for d in (r.get("hook_denials") or [])],
        can_use_tool_calls=sum(len(r.get("can_use_tool") or []) for r in rows),
        can_use_tool_tools=sorted({t for r in rows for t in (r.get("can_use_tool") or [])}),
        audit_rows=boot([r.get("n_audit") for r in rows]),
        subtypes={s: sum(1 for r in rows if r.get("subtype") == s) for s in {r.get("subtype") for r in rows}},
        timeouts=sum(1 for r in rows if r.get("timed_out")), sdk_errors=[r.get("sdk_error") for r in rows if r.get("sdk_error")],
        api_key_source={r.get("api_key_source") for r in rows}.__repr__(),
        sandbox={r.get("sandbox_enabled") for r in rows}.__repr__(),
        cc_version={r.get("cc_version") for r in rows}.__repr__(),
    )


def per_task(java, py):
    out, w, l, t = {}, 0, 0, 0
    for task in sorted({r["task"] for r in java + py}):
        j = [r for r in java if r["task"] == task]
        p = [r for r in py if r["task"] == task]
        kj, kp = sum(r["resolved"] for r in j), sum(r["resolved"] for r in p)
        out[task] = dict(java=f"{kj}/{len(j)}", python=f"{kp}/{len(p)}", hard5=task in HARD5,
                         java_cost=round(statistics.mean([r.get("run_cost_usd") or 0 for r in j]), 4) if j else None,
                         python_cost=round(statistics.mean([r.get("run_cost_usd") or 0 for r in p]), 4) if p else None,
                         java_turns=statistics.mean([r.get("num_turns") or 0 for r in j]) if j else None,
                         python_turns=statistics.mean([r.get("num_turns") or 0 for r in p]) if p else None)
        if j and p:
            if kj / len(j) > kp / len(p):
                w += 1
            elif kj / len(j) < kp / len(p):
                l += 1
            else:
                t += 1
    return out, dict(java_better=w, python_better=l, tie=t)


def java_timing(java):
    """Where the Java process's wall time goes (epochs written by RunOne and the driver)."""
    rows = [r for r in java if r.get("main_epoch") and r.get("fix_end_epoch")]
    seg = lambda a, b: boot([r[b] - r[a] for r in rows if r.get(a) and r.get(b)], statistics.median)
    return dict(n=len(rows), popen_to_main=seg("popen_epoch", "main_epoch"), main_to_fix=seg("main_epoch", "fix_start_epoch"),
                fix=seg("fix_start_epoch", "fix_end_epoch"), fix_end_to_exit=seg("fix_end_epoch", "exit_epoch"),
                exit_to_proc_end=seg("exit_epoch", "proc_end_epoch"))


def startup():
    p = C14 / "startup.json"
    if not p.exists():
        return None
    rows = json.loads(p.read_text())
    out = {}
    for lang in ("java", "python"):
        rs = [r for r in rows if r["lang"] == lang and "connect_s" in r]
        out[lang] = {k: boot([r.get(k) for r in rs], statistics.median) for k in
                     ("process_wall_s", "connect_s", "close_s", "options_s", "import_s", "jvm_start_to_main_s")
                     if any(k in r for r in rs)}
        if lang == "java":
            out[lang]["connect_only_s"] = boot([r["connect_s"] - r["options_s"] for r in rs], statistics.median)
        out[lang]["n"] = len(rs)
    return out


if __name__ == "__main__":
    java = load(C14 / "results.jsonl", "fixbot-java")
    py = load(C13 / "results.jsonl", "fixbot") if (C13 / "results.jsonl").exists() else []
    pt, wlt = per_task(java, py)
    S = dict(java=stats(java), python=stats(py) if py else None, per_task=pt, win_loss_tie=wlt,
             java_timing=java_timing(java), startup=startup())
    both = java + py
    if py:
        S["pooled"] = dict(k=sum(r["resolved"] for r in both), n=len(both), ci=wilson(sum(r["resolved"] for r in both), len(both)))
    (C14 / "summary.json").write_text(json.dumps(S, indent=1, default=str))
    j, p = S["java"], S["python"]
    for name, s in (("java", j), ("python", p)):
        if not s:
            continue
        print(f"{name}: n={s['n']} resolved {s['resolved']} ({s['rate']}%, {s['ci']}); hard5 {s['hard5']}; other7 {s['other7']}")
        for k in ("cost", "turns", "wall", "sdk_wall", "t_connect", "t_init", "t_first", "input_tokens", "output_tokens",
                  "cache_read", "cache_write"):
            v = s[k]
            if v:
                print(f"   {k:14s} mean {v['mean']:.4g} [{v['lo']:.4g}, {v['hi']:.4g}] median {v['median']:.4g} min {v['min']:.4g} max {v['max']:.4g}")
        print("  ", {k: s[k] for k in ("structured_present", "status_counts", "claimed_fixed_unresolved", "runs_with_run_tests",
                                     "run_tests_calls", "runs_with_bash_pytest", "bash_pytest_calls", "hook_denials",
                                     "can_use_tool_calls", "can_use_tool_tools", "subtypes", "timeouts", "sdk_errors",
                                     "api_key_source", "sandbox", "cc_version", "cost_total")})
    print("per task:")
    for t, v in pt.items():
        print(f"   {t:38s} {v}")
    print("win/loss/tie:", wlt)
    print("java timing:", json.dumps(S["java_timing"], default=str)[:1500])
    print("startup:", json.dumps(S["startup"], default=str)[:2500])
