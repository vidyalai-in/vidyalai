"""Extra numbers for the article: compaction truncation, notes-arm behaviour, paired rule-compliance differences."""
import os
import json, sys, random
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers/lab"))
import compact as C
from analyze import load, boot
rundir = Path("runs/main")
runs = load(rundir)
seeds = json.load(open("results/results.json"))["seeds"]
sess = {s: json.loads((rundir / f"session-s{s}.json").read_text()) for s in seeds}
out = {}
for a in ["summary", "brief", "brief8k", "notes"]:
    comp = [c for s in seeds for c in runs[(a, s)]["calls"] if c["note"].startswith("compact@")]
    tr = sum(c["stop"] == "max_tokens" for c in comp)
    outtok = [c["usage"]["output_tokens"] for c in comp]
    out[a] = dict(compaction_calls=len(comp), truncated=tr, mean_out=round(sum(outtok) / len(outtok)),
                  mean_chars=round(sum(len(x["summary"]) for s in seeds for x in runs[(a, s)]["comps"]) / len(comp)))
    other_tr = sum(c["stop"] == "max_tokens" for s in seeds for c in runs[(a, s)]["calls"] if not c["note"].startswith("compact@"))
    out[a]["other_truncated"] = other_tr
# notes arm per session
per = []
for s in seeds + [11, 12]:
    p = rundir / f"notes-s{s}.jsonl"
    L = [json.loads(l) for l in p.open()]
    U = [d for d in L if "usage" in d]
    saves = sum(len(d["tool_calls"]) for d in U)
    turns_with_saves = len({d["note"] for d in U if d["tool_calls"]})
    comps = [d for d in L if d.get("event") == "compaction"]
    peak = max((d["usage"]["input_tokens"] or 0) + (d["usage"]["cache_read_input_tokens"] or 0) + (d["usage"]["cache_creation_input_tokens"] or 0) for d in U)
    over100 = sum(((d["usage"]["input_tokens"] or 0) + (d["usage"]["cache_read_input_tokens"] or 0) + (d["usage"]["cache_creation_input_tokens"] or 0)) > 100000 for d in U)
    full_at = [c["turn"] for c in comps if len(c["notes"]) >= 30]
    deletes = sum(1 for d in U for t in d["tool_calls"] if not str(t.get("value", "")).strip())
    per.append(dict(seed=s, done=any(d.get("event") == "done" for d in L), calls=len(U), cost=round(sum(d["cost"] for d in U), 4),
                    saves=saves, deletes=deletes, turns_with_saves=turns_with_saves, peak=peak, calls_over_100k=over100,
                    first_full_compaction=full_at[0] if full_at else None))
out["notes_sessions"] = per
# what the notes held at the last compaction: are the planted items there?
held = {"planted": 0, "total": 0}
for s in seeds:
    comps = runs[("notes", s)]["comps"]
    notes = comps[-1]["notes"]
    blob = " ".join(notes.values()).lower()
    for it in sess[s]["items"]:
        held["total"] += 1
        v = str(it["value"]).lower()
        held["planted"] += (v in blob) or (v.replace("$", "") in blob)
out["notes_hold_planted_values"] = held
# paired rule compliance vs full
rng = random.Random(1)
for rule in ["sign", "date"]:
    res = {}
    for a in ["summary", "brief", "brief8k", "notes", "window"]:
        pairs = []
        for s in seeds:
            gf = C.grade_run(sess[s], dict(answers=runs[("full", s)]["done"]["answers"]))
            ga = C.grade_run(sess[s], dict(answers=runs[(a, s)]["done"]["answers"]))
            if rule == "sign":
                pairs.append((sum(x["sign"] == "current" for x in ga) - sum(x["sign"] == "current" for x in gf), len(ga)))
            else:
                fa = [x["date_ok"] for x in ga if x["is_date"] and x["date_ok"] is not None]
                ff = [x["date_ok"] for x in gf if x["is_date"] and x["date_ok"] is not None]
                pairs.append((sum(fa) / max(1, len(fa)) - sum(ff) / max(1, len(ff)), 1))
        d = sum(p[0] for p in pairs) / sum(p[1] for p in pairs)
        res[a] = dict(diff=round(d, 4), ci=boot(pairs, lambda ss: sum(x[0] for x in ss) / sum(x[1] for x in ss), rng))
    out["paired_" + rule] = res
# cost if nothing were cached: every input token at the base price, same outputs
for a in ["full", "window", "summary", "brief", "brief8k", "notes"]:
    tot = []
    for s in seeds:
        c = 0
        for d in runs[(a, s)]["calls"]:
            u = d["usage"]
            tin = (u["input_tokens"] or 0) + (u["cache_read_input_tokens"] or 0) + (u["cache_creation_input_tokens"] or 0)
            m = 5 if tin > 100000 else 1
            c += m * (tin * 0.10 + u["output_tokens"] * 0.50) / 1e6
        tot.append(c)
    out.setdefault("uncached_cost", {})[a] = round(sum(tot) / len(tot), 4)
json.dump(out, open("results/extra.json", "w"), indent=1)
print(json.dumps(out, indent=1))
