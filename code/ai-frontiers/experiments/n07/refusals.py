import os
import sys, json
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/agents/lab"))
import ledger
cl = ledger.client()
bid = open(sys.argv[1]).read().strip()
for item in cl.messages.batches.results(bid):
    m = item.result.message if item.result.type == "succeeded" else None
    if m is None or m.stop_reason == "refusal":
        sd = getattr(m, "stop_details", None) if m else None
        print(item.custom_id, item.result.type, sd.model_dump() if sd else None, m.usage.output_tokens if m else None)
