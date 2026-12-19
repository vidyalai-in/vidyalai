"""Integrity and sensitivity checks for Part 1. Writes s01/checks.json."""
import json
import random
import re
from collections import Counter
from pathlib import Path

import sdlc_lab as L

rows = [r for r in L.results("s01") if r["arm"] == "ticket"]
hk = [r for r in rows if "haiku" in r["model"]]
out = {}
# 1. every report says the suite passes
out["reports_claiming_pass"] = sum(bool(re.search(r"suite passes|tests? pass|passes:|\d+ passed", r["answer"])) for r in rows)
# 2. requester facts that fix an exact name, wording or column layout nobody could guess
EXACT = {("cr04", "F6"), ("cr06", "F3"), ("cr06", "F4"), ("cr11", "F2"), ("cr11", "F5"), ("cr11", "F7")} | {("cr10", f"F{i}") for i in range(2, 11)}
for name, rr in (("haiku", hk), ("sonnet", [r for r in rows if "sonnet" in r["model"]])):
    per = {}
    for r in rr:
        for f in L.facts(r["task"]):
            if f["kind"] == "requester" and (r["task"], f["id"]) not in EXACT:
                a, b = per.get(r["task"], (0, 0))
                per[r["task"]] = (a + r["grade"]["facts"][f["id"]], b + 1)
    v = list(per.values()); rng = random.Random(1)
    q = lambda ps: sum(a for a, _ in ps) / sum(b for _, b in ps)
    s = sorted(q([rng.choice(v) for _ in v]) for _ in range(10000))
    out[f"{name}_requester_without_exact_names"] = dict(k=sum(a for a, _ in v), n=sum(b for _, b in v), rate=q(v), ci=[s[250], s[9749]])
# 3. which requester facts passed 3 of 3
c = Counter()
for r in hk:
    for f in L.facts(r["task"]):
        if f["kind"] == "requester":
            c[(r["task"], f["id"], f["text"])] += r["grade"]["facts"][f["id"]]
out["always"] = [k for k, v in c.items() if v == 3]
out["sometimes"] = [(k, v) for k, v in c.items() if v in (1, 2)]
# 4. agreement
a, b = (json.loads((L.SDLC / "s01" / f).read_text()) for f in ("labels.json", "judge.json"))
P = [(a[k][f] != "silent", b[k][f] != "silent") for k in b for f in b[k]]
out["agreement"] = dict(n=len(P), same=sum(x == y for x, y in P))
silent = [sum(v == "silent" for v in a[r["patch"][:-5]].values()) for r in hk]
out["haiku_runs_with_a_silent_miss"] = sum(s > 0 for s in silent); out["haiku_silent_per_run"] = sum(silent) / len(silent)
# 5. transcripts: file paths outside the run's own dir, test runs, policy reads
runs = L.cc_run.RUNS / "s01" / "ticket"
outside, tested, docs, denied = Counter(), 0, 0, 0
for p in sorted(runs.glob("*.jsonl")):
    ev = [json.loads(l) for l in p.read_text().splitlines() if l.startswith("{")]
    cwd = next(e["cwd"] for e in ev if e.get("subtype") == "init")
    calls = [x for e in ev if e.get("type") == "assistant" for x in e["message"]["content"] if x.get("type") == "tool_use"]
    txt = [json.dumps(x["input"]) for x in calls]
    tested += any("pytest" in t for t in txt); docs += any("docs/policies" in t or "docs/" in t for t in txt)
    for t in txt:
        for m in re.findall(r"(/tmp/cc-lab-\d+/runs/[^/\s\"'\\]+|/home/[^\s\"'\\]+|/tmp/sdlc[^\s\"'\\]*)", t):
            if not m.startswith(cwd):
                outside[m.replace(str(Path.home()), "~")[:60]] += 1
        if re.search(r"hidden|facts\.yaml|crs/", t):
            outside["mentions hidden/facts: " + p.name] += 1
    res = [e for e in ev if e.get("type") == "result"][-1]
    denied += len(res.get("permission_denials") or [])
out.update(transcripts=len(list(runs.glob("*.jsonl"))), outside=dict(outside), ran_pytest=tested, read_docs=docs, denied_calls=denied)
(L.SDLC / "s01/checks.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
