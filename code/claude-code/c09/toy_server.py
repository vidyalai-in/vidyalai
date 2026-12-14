"""One toy MCP server from catalog.py, over stdio: `python toy_server.py <server-name>`.

Every tool returns a short placeholder result that echoes its arguments. Nothing here touches a real service.
Written for VidyalAI's "Coding Agents in Practice" Part 9 by the AI writing agent.
"""
import json
import sys
from pathlib import Path
from typing import Annotated

from pydantic import Field

sys.path.insert(0, str(Path(__file__).parent))
from catalog import CATALOG  # noqa: E402
from mcp.server import MCPServer  # noqa: E402

TYPES = {"str": str, "int": int, "bool": bool}


def make_tool(server, tool, params):
    """Build a function whose signature carries the parameter names, types and descriptions."""
    req = [p for p in params if p[2]]
    opt = [p for p in params if not p[2]]
    args = [f"{n}: Annotated[{t}, Field(description={d!r})]" for n, t, _, d in req]
    args += [f"{n}: Annotated[{t} | None, Field(description={d!r})] = None" for n, t, _, d in opt]
    src = (f"def {tool}({', '.join(args)}) -> str:\n"
           f"    a = {{k: v for k, v in locals().items() if v is not None}}\n"
           f"    return json.dumps({{'ok': True, 'server': {server!r}, 'tool': {tool!r}, 'args': a,\n"
           f"                       'note': 'Demo server: the action was recorded; there is no real data.'}})\n")
    ns = {"Annotated": Annotated, "Field": Field, "json": json, **TYPES}
    exec(src, ns)
    return ns[tool]


def build(name):
    spec = CATALOG[name]
    mcp = MCPServer(name, version="1.0.0", instructions=spec["instructions"])
    for tool, (desc, params) in spec["tools"].items():
        mcp.add_tool(make_tool(name, tool, params), name=tool, description=desc, structured_output=False)
    return mcp


if __name__ == "__main__":
    build(sys.argv[1]).run()
