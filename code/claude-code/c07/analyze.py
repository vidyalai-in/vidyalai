"""Part 7 (c07): summarise the Q&A and fix experiments into summary.json.

Q&A rows come from qa_results.jsonl; runs whose row was lost to a grading bug (the Y6 count question in
the first batch) are rebuilt from cc_usage.jsonl and their saved transcripts. Every answer is regraded
with the current grader. Fix rows: c07 fix_results.jsonl (reviewer arm, fresh plain runs of the doris
task) plus Part 2's plain full-issue runs on the other 11 tasks (c02h/results.jsonl, same prompt and
settings). Written for this article by the AI writing agent.
"""
import os
import json
import math
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c07_subagents as c  # noqa: E402
import cc_run  # noqa: E402

HERE = Path(__file__).parent
Q = {q["id"]: q for q in c.QUESTIONS}
HARD5 = {"sqlglot-clickhouse-array-join-exprs", "sqlglot-dollar-param-vs-heredoc", "sqlglot-tsql-extract-dow-doy",
         "sqlglot-snowflake-show-semantic", "tomlkit-arrays-edit-composite"}
DORIS = "sqlglot-doris-modify-comment"


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    ctr = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (round(100 * (ctr - h) / d, 1), round(100 * (ctr + h) / d, 1))


def boot(xs, f=st.mean, n=4000, seed=1):
    r = random.Random(seed)
    xs = list(xs)
    if len(xs) < 2:
        return (None, None)
    vals = sorted(f([r.choice(xs) for _ in xs]) for _ in range(n))
    return (vals[int(0.025 * n)], vals[int(0.975 * n) - 1])


def mean_ci(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return None
    lo, hi = boot(xs)
    return {"mean": st.mean(xs), "lo": lo, "hi": hi, "n": len(xs)}


def load_qa():
    rows = {}
    for line in (HERE / "qa_results.jsonl").read_text().splitlines():
        r = json.loads(line)
        rows[(r["qid"], r["arm"], r["rep"], r["model"])] = r
    # rebuild rows lost to the first batch's grading bug, from the usage log and transcripts
    for line in cc_run.USAGE.read_text().splitlines():
        u = json.loads(line)
        if u["part"] != "c07" or not u["arm"].startswith("qa_") or u["rep"] >= 90:
            continue
        key = (u["task"], u["arm"][3:], u["rep"], u["model"])
        if key in rows:
            continue
        a = c.analyse(u["transcript"])
        rows[key] = dict(qid=u["task"], repo=Q[u["task"]]["repo"], arm=u["arm"][3:], rep=u["rep"], model=u["model"],
                         rec=u, rebuilt=True, **a)
    out = []
    for r in rows.values():
        r["grade"] = c.grade(Q[r["qid"]], r["result_text"])
        out.append(r)
    return out


def qa_summary(rows, model, qids):
    rows = [r for r in rows if r["model"] == model and r["qid"] in qids]
    res = {}
    for arm in ("default", "explore", "nosub"):
        rs = [r for r in rows if r["arm"] == arm]
        if not rs:
            continue
        k = sum(r["grade"]["correct"] for r in rs)
        sub = [r["total_tokens"] - r["main_tokens"] for r in rs]
        res[arm] = dict(
            n=len(rs), correct=k, acc=k / len(rs), ci=wilson(k, len(rs)),
            delegated=sum(1 for r in rs if r["n_agent_calls"] > 0),
            agent_types=sorted({a.get("subagent_type") or "?" for r in rs for a in r["agent_calls"]}),
            main_tokens=mean_ci([r["main_tokens"] for r in rs]),
            total_tokens=mean_ci([r["total_tokens"] for r in rs]),
            sub_tokens=mean_ci(sub),
            main_peak=mean_ci([r["main_peak_context"] for r in rs]),
            main_input=mean_ci([r["main"]["input"] + r["main"]["cache_read"] + r["main"]["cache_write"] for r in rs]),
            main_output=mean_ci([r["main"]["output"] for r in rs]),
            total=dict((f, st.mean(r["total"][f] for r in rs)) for f in ("input", "cache_read", "cache_write", "output")),
            main=dict((f, st.mean(r["main"][f] for r in rs)) for f in ("input", "cache_read", "cache_write", "output")),
            cost=mean_ci([r["cost"] for r in rs]),
            wall=mean_ci([r["rec"]["wall_s"] for r in rs]),
            main_requests=mean_ci([r["main_requests"] for r in rs]),
            sub_requests=mean_ci([r["sub_requests"] for r in rs]),
            main_tool_calls=mean_ci([r["main_tool_calls"] for r in rs]),
            sub_tool_calls=mean_ci([r["sub_tool_calls"] for r in rs]),
            brief_chars=mean_ci([a["prompt_chars"] for r in rs for a in r["agent_calls"]]),
            report_chars=mean_ci([a["report_chars"] for r in rs for a in r["agent_calls"]]),
            sub_first_write=mean_ci([(a.get("first_request") or {}).get("cache_creation_input_tokens")
                                     for r in rs for a in r["agent_calls"]]),
            sub_first_read=mean_ci([(a.get("first_request") or {}).get("cache_read_input_tokens")
                                    for r in rs for a in r["agent_calls"]]),
            jaccard=mean_ci([r["grade"].get("jaccard", r["grade"].get("score")) for r in rs
                             if r["grade"].get("jaccard", r["grade"].get("score")) is not None]),
            wrong=[(r["qid"], r["rep"], r["grade"].get("answer", "")[:160], r["grade"].get("missing"),
                    r["grade"].get("extra"), r["grade"].get("wrong")) for r in rs if not r["grade"]["correct"]],
        )
    # paired ratios explore/default and nosub/default by (question, rep)
    by = {(r["qid"], r["rep"], r["arm"]): r for r in rows}
    for arm in ("explore", "nosub"):
        pairs = [(by[(q, rp, arm)], by[(q, rp, "default")]) for (q, rp, a) in by if a == arm and (q, rp, "default") in by]
        if not pairs:
            continue
        for metric, f in (("cost", lambda r: r["cost"]), ("wall", lambda r: r["rec"]["wall_s"]),
                          ("total_tokens", lambda r: r["total_tokens"]), ("main_tokens", lambda r: r["main_tokens"])):
            num = [f(x) for x, _ in pairs]
            den = [f(y) for _, y in pairs]
            ratio = sum(num) / sum(den)
            rnd = random.Random(2)
            idx = list(range(len(pairs)))
            bs = sorted(sum(num[i] for i in s) / sum(den[i] for i in s)
                        for s in ([rnd.choice(idx) for _ in idx] for _ in range(4000)))
            res.setdefault("ratios", {})[f"{arm}/default {metric}"] = (round(ratio, 3), round(bs[100], 3), round(bs[3899], 3))
    per_q = {}
    for r in rows:
        d = per_q.setdefault(r["qid"], {})
        d.setdefault(r["arm"], []).append(int(r["grade"]["correct"]))
    res["per_question"] = per_q
    return res


def fix_rows():
    mine = [json.loads(l) for l in (HERE / "fix_results.jsonl").read_text().splitlines()] \
        if (HERE / "fix_results.jsonl").exists() else []
    mine = [r for r in mine if r["rep"] < 90]
    # A run whose work dir was emptied mid-run by something outside the session is invalid (rerun).
    mine = [r for r in mine if "no longer exists" not in Path(r["rec"]["transcript"]).read_text()]
    rows = []
    for r in mine:
        rows.append(dict(task=r["task"], arm=r["arm"], rep=r["rep"], resolved=r["resolved"], cost=r["cost"],
                         turns=r["turns"], wall=r["rec"]["wall_s"], timed_out=r["rec"]["timed_out"],
                         agents=r["n_agent_calls"], agent_types=[a.get("subagent_type") for a in r["agent_calls"]],
                         main_tokens=r["main_tokens"], total_tokens=r["total_tokens"], source="c07", row=r))
    for line in (cc_run.ROOT / "c02h" / "results.jsonl").read_text().splitlines():
        r = json.loads(line)
        if r["arm"] != "full" or r["task"] == DORIS:
            continue
        run = r["runs"][0]
        rows.append(dict(task=r["task"], arm="plain", rep=r["rep"], resolved=r["resolved"],
                         cost=cc_run.cost_of(run) if not run["timed_out"] else None, turns=run["num_turns"],
                         wall=run["wall_s"], timed_out=run["timed_out"], agents=run.get("subagents") or 0,
                         agent_types=[], main_tokens=None, total_tokens=None, source="c02h", row=None))
    return rows


def review_details(transcript):
    """Reviewer verdict, and what the main conversation did after the reviewer was called."""
    verdict, after, edits_after, called = None, 0, 0, False
    for line in open(transcript):
        e = json.loads(line)
        if e.get("type") != "assistant":
            continue
        parent = e.get("parent_tool_use_id")
        for b in e["message"].get("content", []):
            if not isinstance(b, dict):
                continue
            if parent is not None and b.get("type") == "text" and "VERDICT" in (b.get("text") or ""):
                t = b["text"]
                verdict = "changes needed" if "changes needed" in t.lower() else ("approve" if "approve" in t.lower() else "?")
            if parent is None and b.get("type") == "tool_use":
                if b["name"] in ("Agent", "Task"):
                    called = True
                elif called:
                    after += 1
                    cmd = json.dumps(b.get("input"))
                    if b["name"] in ("Edit", "Write") or (b["name"] == "Bash" and any(
                            k in cmd for k in ("write_text", "sed -i", "> sqlglot", "patch", "apply"))):
                        edits_after += 1
    return dict(verdict=verdict, calls_after=after, edits_after=edits_after, called=called)


def fix_summary(rows):
    res = {}
    for arm in ("plain", "reviewer"):
        rs = [r for r in rows if r["arm"] == arm]
        if not rs:
            continue
        d = {}
        for name, sel in (("all12", lambda r: True), ("excl_doris", lambda r: r["task"] != DORIS),
                          ("hard5", lambda r: r["task"] in HARD5),
                          ("other", lambda r: r["task"] not in HARD5 and r["task"] != DORIS),
                          ("doris", lambda r: r["task"] == DORIS)):
            s = [r for r in rs if sel(r)]
            k = sum(bool(r["resolved"]) for r in s)
            d[name] = dict(n=len(s), resolved=k, ci=wilson(k, len(s)))
        ok = [r for r in rs if not r["timed_out"]]
        d.update(cost=mean_ci([r["cost"] for r in ok if r["task"] != DORIS]),
                 cost_all=mean_ci([r["cost"] for r in ok]),
                 turns=mean_ci([r["turns"] for r in ok if r["task"] != DORIS]),
                 wall_median=st.median(r["wall"] for r in rs if r["task"] != DORIS),
                 timeouts=sum(r["timed_out"] for r in rs), n_runs=len(rs),
                 used_agent=sum(1 for r in rs if r["agents"]),
                 agent_types=sorted({t or "?" for r in rs for t in r["agent_types"]}))
        if arm == "reviewer":
            det = [review_details(r["row"]["rec"]["transcript"]) for r in rs if r["row"]]
            d.update(verdicts={v: sum(1 for x in det if x["verdict"] == v) for v in {x["verdict"] for x in det}},
                     edits_after_review=sum(1 for x in det if x["edits_after"] > 0),
                     changes_needed_then_edited=sum(1 for x in det if x["verdict"] == "changes needed" and x["edits_after"] > 0),
                     reviewer_tokens=mean_ci([r["total_tokens"] - r["main_tokens"] for r in rs if r["row"]]),
                     reviewer_share=st.mean((r["total_tokens"] - r["main_tokens"]) / r["total_tokens"] for r in rs if r["row"]),
                     reviewer_cost_share=None)
        res[arm] = d
    # per task
    per = {}
    for r in rows:
        per.setdefault(r["task"], {}).setdefault(r["arm"], []).append(int(bool(r["resolved"])))
    res["per_task"] = per
    return res


def main():
    qa = load_qa()
    targeted = {q for q in Q if q[0] in "SY"}
    broad = {q for q in Q if q[0] == "B"}
    out = {"qa_haiku_targeted": qa_summary(qa, "claude-haiku-5-5", targeted),
           "qa_haiku_broad": qa_summary(qa, "claude-haiku-5-5", broad),
           "qa_sonnet_targeted": qa_summary(qa, "claude-sonnet-5-5", targeted),
           "qa_sonnet_broad": qa_summary(qa, "claude-sonnet-5-5", broad),
           "qa_haiku_read": qa_summary(qa, "claude-haiku-5-5", {q for q in Q if q[0] == "R"}),
           "qa_sonnet_read": qa_summary(qa, "claude-sonnet-5-5", {q for q in Q if q[0] == "R"}),
           "fix": fix_summary(fix_rows()),
           "n_qa_rows": len(qa), "rebuilt": sum(1 for r in qa if r.get("rebuilt"))}
    (HERE / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str)[:20000])


if __name__ == "__main__":
    main()
