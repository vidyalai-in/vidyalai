"""Classify permission_denied events by what the checker objected to, per model."""
import json, re, collections, analyze as A
out = {}
for model in ("claude-haiku-5-5", "claude-sonnet-5-5"):
    c = collections.Counter(); runs = 0
    for r in A.rows:
        if r["arm"] != "baseline" or r["model"] != model:
            continue
        ev = A.events(r["transcript"])
        cmds = {b["id"]: b["input"].get("command", b["name"]) for e in ev if e.get("type") == "assistant"
                for b in e["message"]["content"] if b.get("type") == "tool_use"}
        ds = [e for e in ev if e.get("subtype") == "permission_denied"]
        runs += bool(ds)
        for e in ds:
            msg = e.get("message") or ""
            part = msg.split("requires approval:", 1)[-1].strip() if "requires approval:" in msg else cmds.get(e["tool_use_id"], "")
            if e.get("decision_reason_type") == "workingDir" or e.get("tool_name") == "Write":
                k = "path outside the work directory"
            elif "can't be checked" in msg:
                k = "variable the checker can't resolve"
            elif re.search(r"(^|&&|;|\n)\s*[A-Z_]+=\S*\s", part):
                k = "starts with a variable assignment"
            elif "sed -i" in part:
                k = "sed -i edit"
            else:
                k = "other (heredoc, brace expansion, parser)"
            c[k] += 1
    out[model] = dict(runs=runs, total=sum(c.values()), kinds=dict(c.most_common()))
print(json.dumps(out, indent=1))
json.dump(out, open("denials.json", "w"), indent=1)
