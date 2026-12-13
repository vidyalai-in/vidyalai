import json
import sys

events = [json.loads(line) for line in open(sys.argv[1])]
init = next(e for e in events if e.get("subtype") == "init")
result = next(e for e in events if e["type"] == "result")
print("auth:", init["apiKeySource"], "| sandbox:", init["sandbox_enabled"])
print(len(init["tools"]), "tools:", ", ".join(init["tools"]))

steps = {}  # one entry per model request; a request's content blocks arrive as separate events
for e in events:
    if e["type"] == "assistant" and not e.get("parent_tool_use_id"):
        s = steps.setdefault(e["message"]["id"], {"usage": e["message"]["usage"], "tools": []})
        s["tools"] += [b["name"] for b in e["message"]["content"] if b["type"] == "tool_use"]

for i, s in enumerate(steps.values(), 1):
    u = s["usage"]
    print(f'{i:2d}  cache read {u["cache_read_input_tokens"]:6,}  '
          f'cache write {u["cache_creation_input_tokens"]:5,}  {s["tools"]}')
print("turns:", result["num_turns"], "| output tokens:", result["usage"]["output_tokens"],
      "| list-price estimate: $%.4f" % result["total_cost_usd"])
