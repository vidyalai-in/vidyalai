#!/usr/bin/env python3
"""repo-hygiene MCP server: one tool, `unreleased_changes`, that lists the entries under
`## Unreleased` in the project's CHANGES.md. Standard library only; MCP over stdio is
newline-delimited JSON-RPC 2.0."""
import json, os, re, sys

TOOL = {"name": "unreleased_changes",
        "description": "List the changelog entries under '## Unreleased' in CHANGES.md, "
                       "i.e. what the next release will contain.",
        "inputSchema": {"type": "object", "properties": {}}}


def unreleased():
    path = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd(), "CHANGES.md")
    text = open(path).read() if os.path.exists(path) else ""
    m = re.search(r"^## Unreleased\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    items = re.findall(r"^\s*[-*] (.+)$", m.group(1), re.M) if m else []
    return "\n".join(items) or "No unreleased entries."


for line in sys.stdin:
    msg = json.loads(line)
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:                      # a notification, such as notifications/initialized
        continue
    if method == "initialize":
        result = {"protocolVersion": msg["params"]["protocolVersion"], "capabilities": {"tools": {}},
                  "serverInfo": {"name": "changelog", "version": "1.0.0"}}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call" and msg["params"]["name"] == TOOL["name"]:
        result = {"content": [{"type": "text", "text": unreleased()}]}
    else:
        result = {} if method == "ping" else None
    reply = {"jsonrpc": "2.0", "id": mid}
    reply.update({"result": result} if result is not None else
                 {"error": {"code": -32601, "message": f"unknown method {method}"}})
    print(json.dumps(reply), flush=True)
