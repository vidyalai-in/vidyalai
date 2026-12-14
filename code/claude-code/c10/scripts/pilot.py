import os
import json, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../lab'))
import c10_plugins as L
r = L.run("pilot", "What's waiting to be released? Use the changelog tool from the repo-hygiene plugin.", "p1",
          plugin_dirs=[L.PLUGIN], note="pilot")
L.save(r, "pilot.jsonl")
print(json.dumps({k: r[k] for k in ("sandbox_enabled","sandbox_warning","is_error","subtype","num_turns","wall_s","run_cost_usd","transcript","result_text")}, indent=1))
print(json.dumps(r.get("parse"), indent=1)[:3000]); print(r["hooks"])
