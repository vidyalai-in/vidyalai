"""Part 12 (c12): summarize results.jsonl (pilot reps >= 100 excluded) into summary.json.

Per set and arm: repeats, end-to-end wall time (mean, 95% t interval), list-price estimate and tokens per
4-task batch (all sessions of the arm, merge-resolution sessions included), turns, tasks resolved after
merge (Wilson 95%), per-task counts, merge conflicts and how they were resolved, harness commits,
bwrap command failures. Written for this article by the AI writing agent.
"""

import os
import json
import math
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

OUT = Path(os.path.expanduser("~/.cache/vidyalai-scratch/c12"))
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262}


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def mci(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    m = st.mean(xs)
    if len(xs) < 2:
        return dict(mean=m, lo=None, hi=None, n=1, sd=None)
    sd = st.stdev(xs)
    h = T95.get(len(xs) - 1, 2.0) * sd / math.sqrt(len(xs))
    return dict(mean=m, lo=m - h, hi=m + h, n=len(xs), sd=sd, min=min(xs), max=max(xs))


def rows(include_pilots=False, model=None):
    out = []
    for l in (OUT / "results.jsonl").read_text().splitlines():
        r = json.loads(l)
        if (r["rep"] >= 100) and not include_pilots:
            continue
        if model and r["model"] != model:
            continue
        out.append(r)
    return out


def batch_stats(r):
    sess = r["sessions"] + r.get("resolutions", [])
    tok = defaultdict(int)
    for s in sess:
        for k, v in s["tokens"].items():
            tok[k] += v
    return dict(cost=sum(s["cost"] for s in sess), turns=sum(s["num_turns"] or 0 for s in sess),
                tokens=dict(tok), tokens_total=sum(tok.values()),
                tokens_nocache=tok["input"] + tok["output"] + tok["cache_write"],
                bwrap=sum((s.get("tools") or {}).get("bwrap_fail", 0) for s in sess),
                tests=sum((s.get("tools") or {}).get("tests", 0) for s in sess),
                timeouts=sum(bool(s.get("timed_out")) for s in sess),
                sessions=len(sess),
                session_wall=[s["wall_s"] for s in r["sessions"]],
                n_result_events=[s.get("n_result_events") for s in sess])


def summarize(model="claude-haiku-5-5"):
    R = rows(model=model)
    by = defaultdict(list)
    for r in R:
        by[(r["set"], r["arm"])].append(r)
    out = {}
    for (s, a), rs in sorted(by.items()):
        bs = [batch_stats(r) for r in rs]
        res = [sum(v["resolved"] for v in r["grades"].values()) for r in rs]
        n_tasks = sum(len(r["grades"]) for r in rs)
        per_task = defaultdict(lambda: [0, 0])
        for r in rs:
            for k, v in r["grades"].items():
                per_task[k][0] += v["resolved"]
                per_task[k][1] += 1
        d = dict(reps=len(rs), wall_s=mci([r["wall_e2e"] for r in rs]),
                 cost=mci([b["cost"] for b in bs]), turns=mci([b["turns"] for b in bs]),
                 tokens_total=mci([b["tokens_total"] for b in bs]),
                 cache_read=mci([b["tokens"]["cache_read"] for b in bs]),
                 tokens_nocache=mci([b["tokens_nocache"] for b in bs]),
                 output=mci([b["tokens"]["output"] for b in bs]),
                 resolved=dict(k=sum(res), n=n_tasks, pct=round(100 * sum(res) / n_tasks, 1),
                               ci95=wilson(sum(res), n_tasks)),
                 resolved_per_batch=res,
                 per_task={k: f"{v[0]}/{v[1]}" for k, v in per_task.items()},
                 harness_commits=sum(len(r["harness_commits"]) for r in rs),
                 bwrap_failures=sum(b["bwrap"] for b in bs), sessions=sum(b["sessions"] for b in bs),
                 timeouts=sum(b["timeouts"] for b in bs),
                 n_result_events=[b["n_result_events"] for b in bs])
        if a == "seq":
            d["sum_session_wall"] = mci([sum(b["session_wall"]) for b in bs])
        if a == "par":
            d["wall_sessions_only"] = mci([r["wall_sessions"] for r in rs])
            d["slowest_session"] = mci([max(b["session_wall"]) for b in bs])
            pre = sum(bool(v and v["resolved"]) for r in rs for v in r["pre_merge"].values())
            lost = sum(bool(r["pre_merge"].get(k) and r["pre_merge"][k]["resolved"] and not r["grades"][k]["resolved"])
                       for r in rs for k in r["grades"])
            gained = sum(bool(not (r["pre_merge"].get(k) or {}).get("resolved") and r["grades"][k]["resolved"])
                         for r in rs for k in r["grades"])
            conf = [m for r in rs for m in r["merges"] if m["status"] == "conflict"]
            d["pre_merge_resolved"] = dict(k=pre, n=n_tasks, ci95=wilson(pre, n_tasks))
            d["lost_in_merge"], d["gained_in_merge"] = lost, gained
            d["merges"] = dict(total=sum(len(r["merges"]) for r in rs), conflicts=len(conf),
                               batches_with_conflict=sum(any(m["status"] == "conflict" for m in r["merges"]) for r in rs),
                               conflict_files=[m["files"] for m in conf],
                               claude_finished=sum(m.get("claude_finished_merge", False) for m in conf),
                               markers_left=sum(bool(m.get("markers_left")) for m in conf))
            d["resolution_sessions"] = sum(len(r.get("resolutions", [])) for r in rs)
            d["files_per_branch"] = [{k: v.get("files") for k, v in r["branches"].items()} for r in rs]
        if a == "sub":
            d["agent_calls"] = [r["sessions"][0]["tools"]["agent_calls"] for r in rs]
            d["agent_isolated"] = [r["sessions"][0]["tools"]["agent_isolated"] for r in rs]
            d["left_mid_merge"] = sum(r.get("left_mid_merge", False) for r in rs)
            d["branches"] = [r.get("branches") for r in rs]
        out[f"{s}/{a}"] = d
    return out


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "claude-haiku-5-5"
    S = summarize(model)
    name = "summary.json" if model == "claude-haiku-5-5" else f"summary-{model}.json"
    (OUT / name).write_text(json.dumps(S, indent=1, default=float))
    for k, d in S.items():
        w, c = d["wall_s"], d["cost"]
        print(f"{k:12s} reps={d['reps']} wall={w['mean']:.0f}s [{(w['lo'] or 0):.0f},{(w['hi'] or 0):.0f}] "
              f"cost=${c['mean']:.3f} turns={d['turns']['mean']:.0f} tok={d['tokens_total']['mean']/1e6:.2f}M "
              f"resolved={d['resolved']['k']}/{d['resolved']['n']} {d['resolved']['ci95']} "
              f"harness={d['harness_commits']} bwrap={d['bwrap_failures']}"
              + (f" conflicts={d['merges']['conflicts']} lost={d['lost_in_merge']}" if 'merges' in d else ""))


# ---------------------------------------------------------------- extras for the article

import random


def boot_ratio(a, b, n=10000, seed=1):
    """Ratio of means mean(a)/mean(b), with a 95% percentile bootstrap (unpaired resampling)."""
    rnd = random.Random(seed)
    rs = []
    for _ in range(n):
        x = [rnd.choice(a) for _ in a]
        y = [rnd.choice(b) for _ in b]
        rs.append(st.mean(x) / st.mean(y))
    rs.sort()
    return dict(ratio=st.mean(a) / st.mean(b), lo=rs[int(0.025 * n)], hi=rs[int(0.975 * n)])


def req_sizes(transcript):
    seen, out = set(), []
    for line in Path(transcript).read_text().splitlines():
        e = json.loads(line)
        if e.get("type") == "assistant" and e.get("parent_tool_use_id") is None:
            m = e["message"]
            if m.get("model") == "<synthetic>" or m.get("id") in seen:
                continue
            seen.add(m.get("id"))
            u = m.get("usage", {})
            out.append(u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0))
    return out


def extras(model="claude-haiku-5-5"):
    R = rows(model=model)
    by = defaultdict(list)
    for r in R:
        by[(r["set"], r["arm"])].append(r)
    X = {}
    for s in ("long", "short"):
        w = {a: [r["wall_e2e"] for r in by[(s, a)]] for a in ("seq", "par", "one", "sub", "goal") if by[(s, a)]}
        c = {a: [batch_stats(r)["cost"] for r in by[(s, a)]] for a in w}
        t = {a: [batch_stats(r)["tokens_total"] for r in by[(s, a)]] for a in w}
        X[s] = dict(
            wall_ratio={f"{a}/seq": boot_ratio(w[a], w["seq"]) for a in w if a != "seq"},
            cost_ratio={f"{a}/seq": boot_ratio(c[a], c["seq"]) for a in c if a != "seq"},
            token_ratio={f"{a}/seq": boot_ratio(t[a], t["seq"]) for a in t if a != "seq"})
        # per-task win/loss/tie of each arm against seq (resolved share per task)
        wlt = {}
        for a in w:
            if a == "seq":
                continue
            res = [0, 0, 0]
            for task in by[(s, "seq")][0]["grades"]:
                pa = st.mean(r["grades"][task]["resolved"] for r in by[(s, a)])
                ps = st.mean(r["grades"][task]["resolved"] for r in by[(s, "seq")])
                res[0 if pa > ps else (1 if pa < ps else 2)] += 1
            wlt[f"{a}_vs_seq"] = dict(win=res[0], loss=res[1], tie=res[2])
        X[s]["per_task_wlt"] = wlt
        # main-conversation request sizes
        rq = {}
        for a in w:
            sizes = [[x for sess in r["sessions"] for x in req_sizes(sess["transcript"])] for r in by[(s, a)]]
            flat = [x for z in sizes for x in z]
            rq[a] = dict(max=max(flat), share_over_100k=round(sum(x > 100000 for x in flat) / len(flat), 3),
                         per_run_share=[round(sum(x > 100000 for x in z) / len(z), 2) for z in sizes])
        X[s]["request_sizes"] = rq
        # per-task cost and tokens
        X[s]["cost_per_task"] = {a: st.mean(c[a]) / 4 for a in c}
        # bwrap failures per session
        for a in w:
            n_sess = sum(len(r["sessions"]) for r in by[(s, a)])
            nb = sum(batch_stats(r)["bwrap"] for r in by[(s, a)])
            X[s].setdefault("bwrap", {})[a] = f"{nb} in {n_sess} sessions"
        if by[(s, "par")]:
            X[s]["par_session_wall_vs_seq_session_wall"] = dict(
                par=st.mean(x["wall_s"] for r in by[(s, "par")] for x in r["sessions"]),
                seq=st.mean(x["wall_s"] for r in by[(s, "seq")] for x in r["sessions"]))
            X[s]["par_merge_overhead_s"] = st.mean(r["wall_e2e"] - r["wall_sessions"] for r in by[(s, "par")])
    return X


if __name__ == "__main__" and (len(sys.argv) < 2 or sys.argv[1] == "claude-haiku-5-5"):
    E = extras()
    (OUT / "extras.json").write_text(json.dumps(E, indent=1, default=float))
    print(json.dumps(E, indent=1, default=float)[:6000])
