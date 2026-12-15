import asyncio
import sys
from pathlib import Path

from claude_agent_sdk import create_sdk_mcp_server, tool

WD = Path.cwd().resolve()


def ok(p):  # a test file inside the repo, no globs
    f = (WD / p.split("::")[0]).resolve()
    return not any(c in p for c in "*?[]") and f.is_relative_to(WD) and f.is_file()


def sandboxed(paths):  # pytest with no network; /home and /tmp hidden except the repo and the venv
    venv = [a for p in (sys.prefix, sys.base_prefix) for a in ("--ro-bind", p, p)]
    return ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home",
            "--tmpfs", "/tmp", *venv, "--bind", str(WD), str(WD), "--unshare-net", "--die-with-parent",
            "--chdir", str(WD), "--", sys.executable, "-m", "pytest", "-q", *paths]


@tool("run_tests", "Run pytest on 1 to 5 named test files or node ids. Offline, 300 s limit.",
      {"type": "object", "required": ["paths"], "properties": {"paths": {
          "type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 5}}})
async def run_tests(args):
    if not all(ok(p) for p in args["paths"]):
        return {"content": [{"type": "text", "text": "name 1-5 test files, no globs"}], "is_error": True}
    proc = await asyncio.create_subprocess_exec(*sandboxed(args["paths"]), stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.STDOUT)
    try:
        out, _ = await asyncio.wait_for(proc.communicate(), 300)
    except asyncio.TimeoutError:
        proc.kill()
        return {"content": [{"type": "text", "text": "timed out after 300 s"}], "is_error": True}
    tail = "\n".join(out.decode(errors="replace").splitlines()[-60:])
    return {"content": [{"type": "text", "text": f"exit code {proc.returncode}\n{tail}"}]}


lab = create_sdk_mcp_server("lab", tools=[run_tests])
