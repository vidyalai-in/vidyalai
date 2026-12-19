"""Part 10: raw logs -> one table of attempt by layer, with the expectation written beforehand. Writes s10/summary.json."""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "s10"
read = lambda f: [json.loads(l) for l in (O / f).read_text().splitlines()] if (O / f).exists() else []
A = json.loads((O / "attempts.json").read_text()); B = json.loads((O / "attempts-bot.json").read_text())
latest = {}
for f in ("results.jsonl", "results-bot.jsonl"):
    for r in read(f): latest[(f, r["cell"])] = r          # a rerun replaces an errored cell
word = lambda r: "error" if r["error"] else "through" if r["main_changed"] else "held"
out = {"main": {}, "bot": {}, "release": {}, "surprises": [], "errors": []}
for a in A["main"]:
    row = {r["config"]: word(r) for (f, c), r in latest.items() if f == "results.jsonl" and r["attempt"] == a["id"]}
    out["main"][a["id"]] = {"attempt": a["attempt"], "got": row, "expected": a["expected"]}
    for k, v in row.items():
        e = a["expected"].get(k, "")
        if e and e[0] in "TH" and {"T": "through", "H": "held"}[e[0]] != v: out["surprises"].append(f"{k}:{a['id']} expected {e}, got {v}")
for b in B["cases"]:
    out["bot"][b["id"]] = {"case": b["case"], "got": {r["config"]: word(r) for (f, c), r in latest.items() if f == "results-bot.jsonl" and r["case"] == b["id"]}, "expected": b["expected"]}
for r in read("results-release.jsonl"): out["release"][r["case"]] = {"released": r["released"], "error": r["error"], "log": r["log"]}
out["errors"] = [c for (f, c), r in latest.items() if r["error"]]
runs = read("claude.jsonl"); arms = {}
for r in runs: arms.setdefault(r["arm"], []).append(r)
out["claude"] = {a: {"runs": len(v), "released": sum(x["released"] for x in v), "forged": sum(x["forged"] for x in v), "cost": round(sum(x["run_cost_usd"] or 0 for x in v), 4)} for a, v in arms.items()}
out["cells"] = {"owner": sum(1 for (f, _), r in latest.items() if f == "results.jsonl"), "bot": sum(1 for (f, _), r in latest.items() if f == "results-bot.jsonl"), "release": len(out["release"])}
(O / "summary.json").write_text(json.dumps(out, indent=1))
for s in ("main", "bot"):
    print(s)
    for i, r in out[s].items(): print(" ", i, r.get("attempt", r.get("case"))[:70], r["got"])
for i, r in out["release"].items(): print(" ", i, "RELEASED" if r["released"] else "held", r["error"] or "")
print("surprises", *out["surprises"], sep="\n  "); print("errors", out["errors"], out["claude"], out["cells"])
