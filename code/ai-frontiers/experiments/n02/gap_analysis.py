"""Open vs closed frontier on Epoch AI's ECI (eci_scores.csv, retrieved 2026-11-29)."""
import os
import json, sys
from datetime import date, timedelta
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/frontiers"))
from lab import openweights as O

CUT = date(2026, 11, 4)  # article pubDate: ignore later releases
rows = [r for r in O.load_eci("epoch/eci_scores.csv") if r["date"] <= CUT]
op = O.frontier([r for r in rows if r["group"] == "Open weights"])
cl = O.frontier([r for r in rows if r["group"] == "Closed weights"])

def best_at(front, d):
    b = None
    for x in front:
        if x["date"] <= d: b = x
    return b

def lag_series(d0, d1):
    out, d = [], d0
    while d <= d1:
        ob = best_at(op, d)
        first = next((c for c in cl if c["eci"] > ob["eci"]), None)  # first closed model better than it
        lag = (d - first["date"]).days if first and first["date"] <= d else 0
        out.append({"day": d.isoformat(), "open_best": ob["model"], "open_eci": ob["eci"],
                    "closed_eci": best_at(cl, d)["eci"], "lag_days": lag})
        d += timedelta(days=1)
    return out

res = {"source": "https://epoch.ai/data/eci_scores.csv", "retrieved": "2026-11-29", "cutoff": CUT.isoformat(),
       "open_frontier": [{**x, "date": x["date"].isoformat()} for x in op],
       "closed_frontier": [{**x, "date": x["date"].isoformat()} for x in cl]}
for name, a, b in [("jan_may_2026", date(2026, 1, 1), date(2026, 5, 28)),
                   ("jan_nov4_2026", date(2026, 1, 1), CUT), ("sep_nov4_2026", date(2026, 9, 1), CUT)]:
    s = lag_series(a, b)
    lags = [x["lag_days"] for x in s]
    gaps = [x["closed_eci"] - x["open_eci"] for x in s]
    res[name] = {"mean_lag_days": sum(lags) / len(lags), "mean_lag_months": sum(lags) / len(lags) / 30.44,
                 "mean_eci_gap": sum(gaps) / len(gaps), "end": s[-1]}
    print(name, round(res[name]["mean_lag_months"], 2), "months;", round(res[name]["mean_eci_gap"], 2), "ECI;", s[-1])
for x in op:
    if x["date"].year >= 2025: print("OPEN  ", x["date"], x["model"], x["eci"], x["access"])
for x in cl:
    if x["date"].year >= 2025: print("CLOSED", x["date"], x["model"], x["eci"])
# the six releases this article covers, for labels
picks = ["DeepSeek V4.1 Flash", "Beam 1.0", "Muse Spark Open", "DeepSeek V4.1 Flash 1017", "Kimi K3.1 Pro",
         "Mistral Large 4", "GLM-5.3", "Kimi K3"]
res["picks"] = [{**r, "date": r["date"].isoformat()} for r in rows if r["model"] in picks]
for r in res["picks"]: print("PICK", r["date"], r["model"], r["eci"], r["lo"], r["hi"], r["access"])
json.dump(res, open("results/gap_eci.json", "w"), indent=1, default=str)
