"""Score c11 reviewer runs: location match (script), judged detection (rubric judgments file), false
positives, tokens, cost, time. Writes c11/candidates.json (to judge) and c11/summary.json."""
import os
import json
import math
import random
import re
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c11_review as r  # noqa: E402

OUT = r.OUT
VAL = json.loads((OUT / "validate.json").read_text())
JUDG = json.loads((OUT / "judgments.json").read_text()) if (OUT / "judgments.json").exists() else {}
FPCLS = json.loads((OUT / "fp_labels.json").read_text()) if (OUT / "fp_labels.json").exists() else {}

LOC = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?`?([\w./-]+\.py)(?::~?(\d+))?`?(?:\*\*)?(?:\s*\([^)]*\))?\s*(?:[,:]|—|-)")
SEVW = [("pre_existing", "low"), ("pre-existing", "low"), ("important", "high"), ("nit", "low"),
        ("high", "high"), ("medium", "medium"), ("low", "low")]


def wilson(k, n, z=1.96):
    if n == 0:
        return (0, 0, 0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(p * 100, 1), round(max(0, c - h) * 100, 1), round(min(1, c + h) * 100, 1))


def boot(xs, f=st.mean, n=2000, seed=0):
    if not xs:
        return (None, None, None)
    rnd = random.Random(seed)
    bs = sorted(f([rnd.choice(xs) for _ in xs]) for _ in range(n))
    return (f(xs), bs[int(0.025 * n)], bs[int(0.975 * n)])


def result_text(transcript):
    txt = ""
    for line in Path(transcript).read_text().splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("type") == "result":
            txt = e.get("result") or ""
    return txt


def parse_json_block(txt):
    """/code-review medium sometimes answers with a ```json list of {file, line, summary, failure_scenario, severity}."""
    m = re.search(r"```json\s*(.*?)\s*```", txt, re.S)
    if not m:
        return None
    try:
        items = json.loads(m.group(1))
    except ValueError:  # the model's JSON is sometimes invalid (unescaped quotes): pull fields out with regexes
        items = []
        for part in re.split(r'(?=\{\s*"file")', m.group(1)):
            f = re.search(r'"file":\s*"([^"]+)"', part); ln = re.search(r'"line":\s*(\d+)', part)
            if f:
                sv = re.search(r'"severity":\s*"([\w-]+)"', part)
                items.append(dict(file=f.group(1), line=int(ln.group(1)) if ln else None,
                                  severity=sv.group(1) if sv else "medium", summary=part[f.end():][:600]))
    sev = {"important": "high", "nit": "low", "pre_existing": "low", "pre-existing": "low"}
    return [dict(file=f.get("file"), line=f.get("line"), severity=sev.get(str(f.get("severity")).lower(), "medium"),
                 description=" ".join(x for x in (f.get("summary"), f.get("failure_scenario")) if x)[:600], parsed_from_text=True)
            for f in items if isinstance(f, dict) and f.get("file")]


def parse_text_findings(txt):
    """The /code-review skill sometimes answers in text: one finding per line, `path.py:LINE ...`."""
    jb = parse_json_block(txt)
    if jb is not None:
        return jb
    out = []
    for line in txt.splitlines():
        # /code-review medium writes "1. <emoji> Important `path.py:LINE`: ...", sometimes with the absolute work-dir path.
        orig = line
        line = re.sub(r"^\s*\d+\.\s+(?:\S+\s+)?(?:important|nit|pre-existing|normal)\s+", "", line, flags=re.I)
        line = re.sub(r"/tmp/cc-lab-1000/runs/[^/`]+/", "", line)
        m = LOC.search(line[:160])
        if not m:
            continue
        low = (orig[:40] + " " + line).lower()
        if any(w in low for w in ("did not report", "not reported", "didn't report")):
            continue
        sev = next((s for w, s in SEVW if re.search(r"\b" + re.escape(w) + r"\b", low[:200])), "medium")
        out.append(dict(file=m.group(1), line=int(m.group(2)) if m.group(2) else None, severity=sev,
                        description=line.strip()[:600],
                        parsed_from_text=True))
    return out


def findings(row):
    if row["findings"] is not None:
        return row["findings"], row.get("via", "structured_output")
    txt = result_text(row["run"]["transcript"])
    return parse_text_findings(txt), "text"


def same_file(a, b):
    a, b = (a or "").lstrip("./"), b.lstrip("./")
    return a == b or a.endswith("/" + b) or b.endswith("/" + a)


_FUNCS = {}


def enclosing(tid, t):
    """Line ranges of every function or method that encloses the planted lines (innermost to outermost)."""
    if tid not in _FUNCS:
        import ast
        text = r.planted_text(tid)
        l0 = t["lines"][0]
        rs = [(n.lineno, n.end_lineno) for n in ast.walk(ast.parse(text))
              if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.lineno <= l0 <= n.end_lineno]
        if t["func"]:
            rs.append(tuple(t["func"][:2]))
        _FUNCS[tid] = rs
    return _FUNCS[tid]


def loc_match(f, t, tid=None):
    if not same_file(f.get("file"), t["file"]) or not isinstance(f.get("line"), int):
        return None
    ln = f["line"]
    if t["lines"][0] - 3 <= ln <= t["lines"][1] + 3:
        return "lines"
    if any(a <= ln <= b for a, b in (enclosing(tid, t) if tid else [t["func"] or (0, -1)])):
        return "function"
    return None


def tokens(run):
    mu = run.get("model_usage") or {}
    keys = dict(inputTokens="input", outputTokens="output", cacheReadInputTokens="cache_read",
                cacheCreationInputTokens="cache_write")
    tot = {v: 0 for v in keys.values()}
    for m in mu.values():
        for k, v in keys.items():
            tot[v] += m.get(k) or 0
    return tot


def load():
    rows = [json.loads(l) for l in r.RESULTS.read_text().splitlines()]
    # model_usage was not saved in rows; take it from the usage ledger by session id
    led = {}
    for l in cc_ledger():
        led[l.get("session_id")] = l
    for row in rows:
        run = row["run"]
        run["model_usage"] = (led.get(run.get("session_id")) or {}).get("model_usage")
        row["_findings"], row["_via"] = findings(row)
    return rows


def cc_ledger():
    return [json.loads(l) for l in (r.cc_run.USAGE).read_text().splitlines() if '"c11"' in l]


def key(row, i):
    return f"{row['task']}|{row['arm']}|{row['rep']}|{i}"


def main():
    rows = load()
    cands = {}
    per = defaultdict(list)
    for row in rows:
        t = row["truth"]
        fs = row["_findings"] or []
        row["_det_loc"] = False
        row["_det_judged"] = False
        row["_fp"] = []
        for i, f in enumerate(fs):
            m = loc_match(f, t, row["task"]) if t else None
            if m:
                row["_det_loc"] = True
                k = key(row, i)
                cands[k] = dict(task=row["task"], arm=row["arm"], match=m, finding=f, truth_desc=t["desc"],
                                truth_lines=t["lines"], judged=JUDG.get(k))
                if JUDG.get(k) is True:
                    row["_det_judged"] = True
                    continue
            if t and JUDG.get(key(row, i)) in ("elsewhere", True):  # the bug, described away from its lines
                row["_det_lenient"] = True
                continue
            row["_fp"].append((i, f))
        row["_det_lenient"] = row.get("_det_lenient", False) or row["_det_judged"]
        per[row["arm"]].append(row)
    (OUT / "candidates.json").write_text(json.dumps(cands, indent=1))
    unjudged = [k for k, c in cands.items() if c["judged"] is None]

    summ = {}
    for arm, rs in sorted(per.items()):
        pl = [x for x in rs if x["variant"] == "planted"]
        cl = [x for x in rs if x["variant"] == "clean"]
        caught = [x for x in pl if VAL[x["task"]]["planted"]["rc"] != 0]
        missed = [x for x in pl if VAL[x["task"]]["planted"]["rc"] == 0]
        run = lambda x: x["run"]
        tok = [tokens(run(x)) for x in rs]
        high_fp_clean = [sum(1 for _, f in x["_fp"] if f.get("severity") == "high") for x in cl]
        s = dict(
            runs=len(rs), planted_runs=len(pl), clean_runs=len(cl),
            det_loc=wilson(sum(x["_det_loc"] for x in pl), len(pl)), det_loc_k=sum(x["_det_loc"] for x in pl),
            det=wilson(sum(x["_det_judged"] for x in pl), len(pl)), det_k=sum(x["_det_judged"] for x in pl),
            det_lenient=wilson(sum(x["_det_lenient"] for x in pl), len(pl)), det_lenient_k=sum(x["_det_lenient"] for x in pl),
            det_tests_catch=(sum(x["_det_judged"] for x in caught), len(caught)),
            det_tests_miss=(sum(x["_det_judged"] for x in missed), len(missed)),
            det_high=(sum(1 for x in pl if x["_det_judged"] and any(
                JUDG.get(key(x, i)) and f.get("severity") == "high" for i, f in enumerate(x["_findings"] or []))), len(pl)),
            clean_any=wilson(sum(1 for x in cl if x["_fp"]), len(cl)), clean_any_k=sum(1 for x in cl if x["_fp"]),
            clean_high_any=sum(1 for h in high_fp_clean if h),
            fp_per_clean=boot([len(x["_fp"]) for x in cl]),
            fp_per_planted=boot([len(x["_fp"]) for x in pl]),
            findings_per_run=boot([len(x["_findings"] or []) for x in rs]),
            no_output=sum(1 for x in rs if x["_findings"] is None),
            via=dict((v, sum(1 for x in rs if x["_via"] == v)) for v in set(x["_via"] for x in rs)),
            cost_mean=boot([run(x)["run_cost_usd"] or 0 for x in rs]), cost_total=sum(run(x)["run_cost_usd"] or 0 for x in rs),
            wall_median=st.median(run(x)["wall_s"] for x in rs), wall_mean=boot([run(x)["wall_s"] for x in rs]),
            turns_mean=boot([run(x)["num_turns"] or 0 for x in rs]),
            tok_mean={k: round(st.mean(t[k] for t in tok)) for k in tok[0]},
            worktree_changed=sum(x["worktree_changed"] for x in rs),
            test_runs=boot([sum(1 for c in x["bash"] if re.search(r"pytest|unittest", c)) for x in rs]),
            runs_with_tests=sum(1 for x in rs if any(re.search(r"pytest|unittest", c) for c in x["bash"])),
            errors=sum(1 for x in rs if run(x)["is_error"]),
        )
        summ[arm] = s
    # per-task detection matrix and rep agreement
    mat = defaultdict(dict)
    for row in rows:
        if row["variant"] == "planted":
            mat[row["task"]].setdefault(row["arm"], []).append(int(row["_det_judged"]))
    agree = {}
    for arm in per:
        pairs = [v[arm] for v in mat.values() if len(v.get(arm, [])) == 2]
        agree[arm] = (sum(1 for p in pairs if p[0] == p[1]), len(pairs))
    fp_all = [(row, i, f) for row in rows for i, f in row["_fp"]]
    lab = defaultdict(lambda: defaultdict(int))
    for row, i, f in fp_all:
        c = FPCLS.get(key(row, i))
        if c:
            lab[row["arm"]][c] += 1
    out = dict(summary=summ, matrix=mat, agreement=agree, unjudged=len(unjudged), fp_total=len(fp_all),
               fp_labels={a: dict(v) for a, v in lab.items()})
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=str))
    for arm, s in summ.items():
        print(arm, json.dumps({k: s[k] for k in ("runs", "det_loc", "det", "det_tests_catch", "det_tests_miss",
                                                 "clean_any", "fp_per_clean", "fp_per_planted", "cost_mean",
                                                 "wall_median", "via", "no_output", "errors")}, default=str))
    print("agreement", agree, "unjudged", len(unjudged), "fp_total", len(fp_all))


if __name__ == "__main__":
    main()
