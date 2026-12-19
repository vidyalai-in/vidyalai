"""Extra numbers for the article: more rates, and pilot_size.py against the simulation."""
import json, subprocess, sys, numpy as np
from s15_pilot import R, SEVEN, table, rate_needed, SPEED_DAYS
d = json.load(open(R / "s15/pilot.json")); out = {"0.02->0.1 long": rate_needed(.02, .10, 3), "0.007->0.014 long": rate_needed(.007, .014, 3)}
for r in SEVEN:
    t = table(r); h = t["ttm"][t["human"] & (t["ttm"] <= SPEED_DAYS * 24)]; f = R / "s15" / "hours.tmp"; f.write_text("\n".join(f"{x:.4f}" for x in h))
    o = subprocess.run([sys.executable, str(R / "lab/pilot_size.py"), "0.02", "157", str(f)], capture_output=True, text=True, check=True).stdout; f.unlink()
    out[r] = [l for l in o.splitlines() if "median" in l] + [f"simulated {d['speed'][r]['long_25']} and {d['speed'][r]['long_50']}"]
    if r == "core": print(o)
(R / "s15/check.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
