"""Step table for one traced run (needs --include-partial-messages for per-request output tokens)."""
import json, sys
from pathlib import Path

# Haiku 5.5 list prices per million tokens are derived below from the CLI's own cost, not assumed.
def steps(path):
    reqs, cur = [], None
    tools = {}
    for line in Path(path).read_text().splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            continue
        t = e.get("type")
        if t == "stream_event" and not e.get("parent_tool_use_id"):
            ev = e["event"]
            if ev["type"] == "message_start":
                cur = dict(usage=dict(ev["message"]["usage"]), tools=[], text="")
                reqs.append(cur)
            elif ev["type"] == "message_delta":
                cur["usage"]["output_tokens"] = ev["usage"]["output_tokens"]
        elif t == "assistant" and not e.get("parent_tool_use_id"):
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    inp = b["input"]
                    reqs[-1]["tools"].append(dict(id=b["id"], name=b["name"],
                        arg=inp.get("command") or inp.get("file_path") or json.dumps(inp)[:100]))
                    tools[b["id"]] = reqs[-1]["tools"][-1]
                elif b.get("type") == "text":
                    reqs[-1]["text"] += b["text"]
        elif t == "user":
            for b in e["message"]["content"]:
                if isinstance(b, dict) and b.get("type") == "tool_result" and b["tool_use_id"] in tools:
                    c = b["content"] if isinstance(b["content"], str) else json.dumps(b["content"])
                    tools[b["tool_use_id"]].update(result_chars=len(c), error=bool(b.get("is_error")), result=c[:300])
        elif t == "result":
            res = e
    return reqs, res

if __name__ == "__main__":
    reqs, res = steps(sys.argv[1])
    for i, r in enumerate(reqs, 1):
        u = r["usage"]
        ctx = u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"]
        print(i, "in", u["input_tokens"], "read", u["cache_read_input_tokens"], "write", u["cache_creation_input_tokens"],
              "out", u["output_tokens"], "ctx", ctx)
        for tl in r["tools"]:
            print("    ", tl["name"], repr(tl["arg"][:160]), tl.get("result_chars"), tl.get("error"))
        if r["text"]: print("    TEXT:", r["text"][:200].replace("\n", " "))
    print({k: res["usage"][k] for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")},
          res["total_cost_usd"], res["num_turns"], res["duration_ms"])
    s = lambda k: sum(r["usage"][k] for r in reqs)
    print("sum over requests", s("input_tokens"), s("cache_read_input_tokens"), s("cache_creation_input_tokens"), s("output_tokens"))
