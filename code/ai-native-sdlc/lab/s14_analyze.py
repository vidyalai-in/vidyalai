"""Part 14 analysis: success, tokens, files touched, steps and seconds to the first correct file, by arm.

Usage: s14_analyze.py [disguised]   reads sdlc/s14/results.jsonl and the transcripts, writes sdlc/s14/summary.json
"""
import json
import math
import random
import re
import statistics as st
import sys
from datetime import datetime
from pathlib import Path

from s14_legacy import ARMS, NEUTRAL, OUT, RESULTS, TASKS, task

NOTES = {f.stem: f.read_text() for f in (OUT / "areas").glob("*.md")}
DIS = len(sys.argv) > 1 and sys.argv[1] == "disguised"      # the renamed-folder round has its own files and paths
TREE = OUT / "neutral_disguised" if DIS else NEUTRAL
KNOWN = {str(p.relative_to(TREE)) for p in (TREE / "sympy").rglob("*.py")}
if DIS:
    ARMS, RESULTS, NOTES = ["dis_none", "dis_map"], OUT / "results_disguised.jsonl", {}
PAIRS = [("dis_map", "dis_none")] if DIS else [("map", "none"), ("area", "none"), ("area", "map")]
PYTEST = re.compile(r"\bpytest\b|bin/test\b|runtests|\.test\(")
VIEW = re.compile(r"^(cat|nl|bat|batcat|head|tail|egrep|fgrep|grep|rg|sed -n ['\"]?\d+,\d+p['\"]?)\s+[^|;&<>\n]+$")


def ts(e):
    return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).timestamp() if e.get("timestamp") else None


def named_files(text, cwd):
    """Repo .py files named in a tool input: a path from the root, or a bare name after `cd` into its folder."""
    text = text.replace(cwd + "/", "")
    out, here = set(), [m.rstrip("/") for m in re.findall(r"\bcd\s+([\w./-]+)", text)]
    for tok in re.findall(r"[\w./-]+\.py\b", text):
        tok = tok.lstrip("./")
        if tok in KNOWN:
            out.add(tok)
        else:
            out |= {f"{h}/{tok}" for h in here if f"{h}/{tok}" in KNOWN}
    return out


def braces(s):
    m = re.search(r"([\w./-]*)\{([^{}\s]+)\}([\w./-]*)", s)
    return s if not m else braces(s[:m.start()] + " ".join(m[1] + x + m[3] for x in m[2].split(",")) + s[m.end():])


def read_run(r):
    t = json.loads((OUT / "disguised" / r["task"] / "task.json").read_text()) if r["arm"].startswith("dis_") else task(r["task"])
    gold = set(t["src_files"])
    ev = [json.loads(x) for x in Path(r["transcript"]).read_text().splitlines() if x.strip()]
    cwd = next(e["cwd"] for e in ev if e.get("subtype") == "init")
    t0 = datetime.fromisoformat(r["ts"]).astimezone().timestamp() - r["wall_s"]
    start, step, first, seen, tests, pend, pytime, notes_hit, usage = {}, 0, None, set(), 0, {}, 0.0, False, {}
    foreign, edit_at = [], None
    for e in ev:
        if e.get("type") == "assistant":
            m = e["message"]
            if m.get("usage"):
                usage[m["id"]] = m["usage"]
            for b in m["content"]:
                if b.get("type") != "tool_use":
                    continue
                step += 1
                inp = b["input"]
                s = braces(inp.get("file_path") or inp.get("command") or json.dumps(inp))
                if "/tmp/cc-lab-" in s:
                    foreign += [x for x in re.findall(r"/tmp/cc-lab-\d+/runs/[\w.-]+", s) if x != cwd]
                fs = named_files(s, cwd)
                if b["name"] == "Bash" and PYTEST.search(s):
                    tests += 1
                    pend[b["id"]] = ts(e)
                seen |= {f for f in fs if "/tests/" not in f}
                if first is None and fs & gold:
                    first = (step, ts(e) - t0)
                if b["name"] in ("Read", "Edit", "Write") and fs:
                    start.setdefault("loads", []).append(sorted(fs)[0])
                elif b["name"] == "Bash" and len(fs) == 1 and VIEW.match(s.strip()):
                    start.setdefault("loads", []).append(sorted(fs)[0])
                if b["name"] in ("Edit", "Write") and fs and edit_at is None:
                    edit_at = len(start.get("loads", [])) - 1
                if re.search(r"sympy/\w+/CLAUDE\.md", s):
                    notes_hit = True
        elif e.get("type") == "user" and isinstance(e["message"].get("content"), list):
            for b in e["message"]["content"]:
                if b.get("type") == "tool_result" and b.get("tool_use_id") in pend:
                    pytime += ts(e) - pend.pop(b["tool_use_id"])
    tok = lambda k: sum(u.get(k) or 0 for u in usage.values())
    inp, cr, cw, out = (tok(k) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens"))
    if r.get("output_tokens"):
        inp, cr, cw, out = r["input_tokens"], r["cache_read"], r["cache_write"], r["output_tokens"]
    loads = {f.split("/")[1] for f in start.get("loads", []) if f.count("/") >= 2}
    return dict(task=r["task"], arm=r["arm"], rep=r["rep"], resolved=r["grade"]["resolved"], steps=step,
                first_step=first[0] if first else None, first_s=round(first[1], 1) if first else None,
                files=len(seen), tests=tests, pytest_s=round(pytime), context_tokens=inp + cr + cw, output_tokens=out,
                requests=len(usage), cost=r.get("run_cost_usd"), wall=r["wall_s"], timed_out=r["timed_out"],
                subtype=r["subtype"], notes_rule=sorted(loads & set(NOTES)),
                notes_before_edit=bool({f.split("/")[1] for f in start.get("loads", [])[:edit_at] if f.count("/") >= 2} & set(NOTES)), notes_read=notes_hit,
                md_log=r.get("md_log"), foreign=foreign, diff_lines=sum(
                    x[:1] in "+-" and x[:3] not in ("+++", "---") for x in r["diff"].splitlines()),
                version=r["cc_version"])


def wilson(k, n, z=1.96):
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / 2 / n) / d, z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n) / d
    return [round(100 * (c - h), 1), round(100 * (c + h), 1)]


def boot(f, B=10000, seed=14):
    """Percentile interval over tasks (the unit), repeats kept together."""
    rng = random.Random(seed)
    xs = sorted(f([rng.choice(TASKS) for _ in TASKS]) for _ in range(B))
    return [xs[int(.025 * B)], xs[int(.975 * B)]]


if __name__ == "__main__":
    rows = [read_run(r) for r in map(json.loads, RESULTS.read_text().splitlines())]
    (OUT / ("runs_disguised.json" if DIS else "runs.json")).write_text(json.dumps(rows, indent=0))
    M = ["resolved", "first_step", "first_s", "files", "steps", "tests", "pytest_s", "context_tokens", "output_tokens", "cost", "wall", "diff_lines"]
    cell = {(a, t, m): [r[m] for r in rows if r["arm"] == a and r["task"] == t and r[m] is not None] for a in ARMS for t in TASKS for m in M}
    mean = lambda a, m, ts=TASKS: st.mean(st.mean(cell[a, t, m]) for t in ts if cell[a, t, m])
    out = {"n_runs": len(rows), "arms": {}, "vs_none": {}, "by_task": {}}
    for a in ARMS:
        rs = [r for r in rows if r["arm"] == a]
        k = sum(r["resolved"] for r in rs)
        out["arms"][a] = {"runs": len(rs), "resolved": k, "wilson": wilson(k, len(rs)),
                          "timeouts": sum(r["timed_out"] for r in rs), "no_cost": sum(not r["cost"] for r in rs),
                          **{m: dict(mean=round(mean(a, m), 4), ci=[round(x, 4) for x in boot(lambda ts: mean(a, m, ts))],
                                     median=st.median([r[m] for r in rs if r[m] is not None])) for m in M}}
    for a, b in PAIRS:
        out["vs_none"][f"{a}-{b}"] = {}
        for m in M:
            d = lambda ts: mean(a, m, ts) - mean(b, m, ts)
            q = lambda ts: 100 * (mean(a, m, ts) / mean(b, m, ts) - 1)
            out["vs_none"][f"{a}-{b}"][m] = dict(diff=round(d(TASKS), 4), ci=[round(x, 4) for x in boot(d)],
                                                  pct=round(q(TASKS), 1), pct_ci=[round(x, 1) for x in boot(q)])
    for t in TASKS:
        out["by_task"][t] = {a: {m: round(st.mean(cell[a, t, m]), 4) if cell[a, t, m] else None for m in M} for a in ARMS}
    ar = [r for r in rows if r["arm"] == "area"]
    out["area_notes"] = dict(before_first_edit=sum(r["notes_before_edit"] for r in ar), loaded_by_rule=sum(bool(r["notes_rule"]) for r in ar), opened_by_hand=sum(r["notes_read"] for r in ar), runs=len(ar))
    out["foreign"] = [(r["task"], r["arm"], r["rep"], r["foreign"]) for r in rows if r["foreign"]]
    (OUT / ("summary_disguised.json" if DIS else "summary.json")).write_text(json.dumps(out, indent=1))
    for a in ARMS:
        x = out["arms"][a]
        print(a, f"{x['resolved']}/{x['runs']}", x["wilson"], "timeouts", x["timeouts"], {m: (x[m]["mean"], x[m]["ci"]) for m in M})
    for k, v in out["vs_none"].items():
        print(k, {m: (v[m]["diff"], v[m]["ci"], v[m]["pct"], v[m]["pct_ci"]) for m in M})
    print(out["area_notes"], out["foreign"])
    for t in TASKS:
        print(t, {a: [sum(cell[a, t, "resolved"]), out["by_task"][t][a]["first_step"], out["by_task"][t][a]["files"], out["by_task"][t][a]["cost"]] for a in ARMS})
