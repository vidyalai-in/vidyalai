"""Added after the main analysis was planned: how often did a person ask for changes, by rule tier? Uses Part 2's random samples with review data.
Writes s09/caught.json (aggregates only)."""
import json, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[1]; S = R / "s09"; sys.path.insert(0, str(R / "lab")); from s02_stages import load, T
from s09_analyze_util import wilson
pop, rules = json.loads((S / "pop.json").read_text()), json.loads((S / "rules.json").read_text()); out = {}; tot = {}
for r in ("core", "pandas", "sqlglot", "uv"):
    P, E, H, M = load(r); by = {p["number"]: p for p in P["prs"]}; c = {t: [0, 0, 0] for t in ("low", "medium", "high")}
    for e in E["prs"]:
        k = f"{r}/{e['number']}"; p = by[e["number"]]
        if k not in rules or p["author_kind"] != "human": continue
        hum = [s for t, s, w, kind in e["reviews"] if t and kind == "human" and w != p["author"] and T(t) <= T(p["mergedAt"])]
        t = c[rules[k][0]]; t[0] += 1; t[1] += bool(hum); t[2] += "CHANGES_REQUESTED" in hum
    out[r] = {t: dict(n=v[0], reviewed=wilson(v[1], v[0]), changes=wilson(v[2], v[0])) for t, v in c.items()}
(S / "caught.json").write_text(json.dumps(out, indent=1))
for r, v in out.items():
    for t, x in v.items(): print(r, t, "n", x["n"], "reviewed by a person", x["reviewed"]["share"], "changes requested", x["changes"])
