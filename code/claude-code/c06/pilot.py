import os
import sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab"))
import c06_skills as c
from concurrent.futures import ThreadPoolExecutor
jobs=[tuple(x.split(":")[:2])+(int(x.split(":")[2]),) for x in sys.argv[1:]]
def go(j):
    r=c.run_one(*j, note="pilot")
    c.save(r,"pilot.jsonl")
    return r
with ThreadPoolExecutor(2) as ex:
    for r in ex.map(go, jobs):
        p=r.get("parse",{})
        print(r["arm"], r["sandbox_enabled"], r["sandbox_warning"], r["subtype"], r["num_turns"], r["run_cost_usd"], "trig",p.get("triggered"), p.get("skill_calls"), "first", p.get("first_request"), "load", p.get("skill_load_tokens"))
        print(" init skills:", p.get("init_skills"))
        print(" grade:", r.get("grade"))
        print(" bash:", p.get("bash"))
        print(" result:", r["result_text"][:600])
