"""Part 13 analysis: fixbot (Agent SDK) vs claude -p on the 12 hard tasks; TS twin; failure modes.

Reads c13/results.jsonl (main runs: arms fixbot and cli, reps 0-1, no pilot rows) and writes summary.json.
"""
import json
import math
import random
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
HARD5 = {"sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc", "sqlglot-tsql-extract-dow-doy",
         "sqlglot-snowflake-show-semantic", "tomlkit-arrays-edit-composite"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(100 * (c - h), 1), round(100 * (c + h), 1))


def boot(xs, f=st.mean, b=4000, seed=1):
    if not xs:
        return None
    r = random.Random(seed)
    vals = sorted(f([r.choice(xs) for _ in xs]) for _ in range(b))
    return (vals[int(0.025 * b)], vals[int(0.975 * b)])


def load():
    rows = [json.loads(l) for l in (OUT / "results.jsonl").read_text().splitlines()]
    main = [r for r in rows if r["arm"] in ("fixbot", "cli") and r["rep"] in (0, 1)
            and not (r.get("note") or "").startswith("pilot")]
    ts = [r for r in rows if r["arm"] == "fixbot_ts"]
    pilots = [r for r in rows if r not in main and r not in ts]
    return main, ts, pilots


def tokens(r):
    return sum((r.get(k) or 0) for k in ("input_tokens", "cache_read", "cache_write", "output_tokens"))


def arm_stats(rs):
    n = len(rs)
    k = sum(r["resolved"] for r in rs)
    h = [r for r in rs if r["task"] in HARD5]
    o = [r for r in rs if r["task"] not in HARD5]
    costs = [r["run_cost_usd"] for r in rs if r.get("run_cost_usd") is not None]
    turns = [r["num_turns"] for r in rs if r.get("num_turns") is not None]
    walls = [r["wall_s"] for r in rs]
    s = dict(n=n, resolved=k, pct=round(100 * k / n, 1) if n else None, ci=wilson(k, n),
             hard5=f"{sum(r['resolved'] for r in h)}/{len(h)}", hard5_ci=wilson(sum(r['resolved'] for r in h), len(h)),
             other7=f"{sum(r['resolved'] for r in o)}/{len(o)}", other7_ci=wilson(sum(r['resolved'] for r in o), len(o)),
             cost_mean=round(st.mean(costs), 4) if costs else None,
             cost_ci=[round(x, 4) for x in boot(costs)] if costs else None, cost_total=round(sum(costs), 3),
             n_cost=len(costs), turns_mean=round(st.mean(turns), 1) if turns else None,
             turns_ci=[round(x, 1) for x in boot(turns)] if turns else None,
             wall_median=round(st.median(walls), 1), wall_mean=round(st.mean(walls), 1),
             wall_ci=[round(x, 1) for x in boot(walls)],
             tokens_mean=round(st.mean([tokens(r) for r in rs])),
             input_mean=round(st.mean([r.get("input_tokens") or 0 for r in rs])),
             cache_read_mean=round(st.mean([r.get("cache_read") or 0 for r in rs])),
             cache_write_mean=round(st.mean([r.get("cache_write") or 0 for r in rs])),
             output_mean=round(st.mean([r.get("output_tokens") or 0 for r in rs])),
             timeouts=sum(1 for r in rs if r.get("timed_out")),
             subtypes=dict(Counter(r.get("subtype") for r in rs)),
             runs_with_run_tests=sum(1 for r in rs if r.get("run_tests")),
             run_tests_calls=sum(r.get("run_tests") or 0 for r in rs),
             runs_with_bash_pytest=sum(1 for r in rs if r.get("bash_pytest")),
             bash_pytest_calls=sum(r.get("bash_pytest") or 0 for r in rs),
             runs_tested_at_all=sum(1 for r in rs if (r.get("run_tests") or 0) + (r.get("bash_pytest") or 0) > 0),
             hook_denials=sum(len(r.get("hook_denials") or []) for r in rs),
             hook_denied_cmds=[c[:160] for r in rs for c in (r.get("hook_denials") or [])],
             tool_mix=dict(Counter(t for r in rs for t in (r.get("tool_calls") or [])).most_common(12)))
    return s


def per_task(main):
    by = defaultdict(lambda: defaultdict(list))
    for r in main:
        by[r["task"]][r["arm"]].append(r["resolved"])
    rows, wlt = {}, Counter()
    for t in sorted(by):
        a, b = sum(by[t]["fixbot"]), sum(by[t]["cli"])
        rows[t] = dict(fixbot=f"{a}/{len(by[t]['fixbot'])}", cli=f"{b}/{len(by[t]['cli'])}", hard5=t in HARD5)
        wlt["win" if a > b else "loss" if a < b else "tie"] += 1
    return rows, dict(wlt)


def sdk_only(rs):
    so = [r for r in rs if r.get("structured_output")]
    status = Counter((r["structured_output"] or {}).get("status") for r in so)
    claimed_fixed_unresolved = [r["task"] for r in so if r["structured_output"].get("status") == "fixed" and not r["resolved"]]
    said_not_fixed_but_resolved = [r["task"] for r in so if r["structured_output"].get("status") != "fixed" and r["resolved"]]
    cut = [r.get("can_use_tool") or [] for r in rs]
    tinit = [r["t_init_s"] for r in rs if r.get("t_init_s") is not None]
    tfirst = [r["t_first_assistant_s"] for r in rs if r.get("t_first_assistant_s") is not None]
    tail = [r["wall_s"] - r["sdk_wall_s"] for r in rs if r.get("sdk_wall_s")]
    test_errors = [c for r in rs for c in (r.get("test_calls") or []) if "error" in c or c.get("exit") == "timeout"]
    exit_codes = Counter(str(c.get("exit")) for r in rs for c in (r.get("test_calls") or []) if "exit" in c)
    return dict(n_structured=len(so), missing_structured=len(rs) - len(so), status=dict(status),
                claimed_fixed_but_unresolved=len(claimed_fixed_unresolved),
                claimed_fixed_but_unresolved_tasks=claimed_fixed_unresolved,
                not_fixed_but_resolved=said_not_fixed_but_resolved,
                structured_retries=sum(max(0, (r.get("structured_calls") or 0) - 1) for r in rs),
                runs_with_structured_retry=sum(1 for r in rs if (r.get("structured_calls") or 0) > 1),
                can_use_tool_calls=sum(len(c) for c in cut), can_use_tool_tools=dict(Counter(t for c in cut for t in c)),
                audit_events_mean=round(st.mean([r.get("n_audit") or 0 for r in rs]), 1),
                t_init_median=round(st.median(tinit), 2) if tinit else None,
                t_init_first=[round(r["t_init_s"], 2) for r in rs[:3] if r.get("t_init_s")],
                t_first_assistant_median=round(st.median(tfirst), 2) if tfirst else None,
                teardown_median=round(st.median(tail), 2) if tail else None,
                run_tests_errors=test_errors, run_tests_exit_codes=dict(exit_codes),
                sdk_errors=[(r["task"], r.get("sdk_error")) for r in rs if r.get("sdk_error")],
                terminal_reasons=dict(Counter(r.get("terminal_reason") for r in rs)))


def main():
    main_rows, ts, pilots = load()
    arms = {a: [r for r in main_rows if r["arm"] == a] for a in ("fixbot", "cli")}
    out = dict(n_rows=len(main_rows), arms={a: arm_stats(rs) for a, rs in arms.items()})
    out["per_task"], out["win_loss_tie_fixbot_vs_cli"] = per_task(main_rows)
    out["fixbot_sdk"] = sdk_only(arms["fixbot"])
    if ts:
        out["ts"] = dict(arm_stats(ts), **{k: v for k, v in sdk_only(ts).items()},
                         runs=[{k: r.get(k) for k in ("task", "resolved", "num_turns", "run_cost_usd", "wall_s",
                                                     "t_init_s", "t_first_assistant_s", "sdk_wall_s", "run_tests",
                                                     "bash_pytest", "can_use_tool", "subtype")} for r in ts])
        same = [r for r in arms["fixbot"] if r["task"] in {t["task"] for t in ts}]
        out["py_same_tasks"] = dict(t_init_median=st.median([r["t_init_s"] for r in same if r.get("t_init_s")]),
                                    t_first_median=st.median([r["t_first_assistant_s"] for r in same if r.get("t_first_assistant_s")]))
    out["pilots"] = [{k: r.get(k) for k in ("task", "arm", "rep", "resolved", "num_turns", "run_cost_usd", "wall_s", "note")} for r in pilots]
    (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)[:9000])


if __name__ == "__main__":
    main()
