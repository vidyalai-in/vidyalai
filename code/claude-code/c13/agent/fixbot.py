"""fixbot: a small repository-maintenance agent on the Claude Agent SDK (Python).

Given a work dir (a git checkout) and an issue text, fixbot fixes the issue in the source and returns a
structured report. Pieces (the shared spec in SPEC.md):
  * Claude Code's own system prompt (preset "claude_code") plus append_prompt.md;
  * one in-process MCP tool, `run_tests` (server "lab"), which runs pytest on 1-5 named test files under
    bubblewrap with no network and /home hidden. An in-process tool runs in THIS process, outside Claude
    Code's sandbox, so it must sandbox the model-written code it executes itself;
  * a PreToolUse hook that denies `pip install`, `curl`, `wget` and `git push` in Bash and logs every
    tool call to an audit JSONL file;
  * a permission callback (can_use_tool) that allows the calls that reach it and records them;
  * structured output (schema.json): status, files_changed, tests_run, summary.

Authentication: the SDK runs the Claude Code CLI, which uses whatever login the CLI has (`claude` then
/login) or ANTHROPIC_API_KEY. Products you build for other people must use API keys (see the Agent SDK
overview and the legal-and-compliance page).
"""

import asyncio
import dataclasses
import json
import os
import re
import shutil
import time
from pathlib import Path

from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ClaudeSDKError, HookMatcher,
                              PermissionResultAllow, ResultMessage, SystemMessage, create_sdk_mcp_server, query,
                              tool)

HERE = Path(__file__).resolve().parent
APPEND = (HERE / "append_prompt.md").read_text()
SCHEMA = json.loads((HERE / "schema.json").read_text())
DENY = re.compile(r"\bpip3?\s+install\b|\bcurl\b|\bwget\b|\bgit\s+push\b")
DENY_REASON = ("fixbot policy: no package installs, downloads or pushes (there is no network). "
               "Work with what is installed.")
RUN_TESTS_DESC = ("Run pytest on 1 to 5 named test files or pytest node ids, given relative to the repository "
                  "root (for example tests/test_x.py or tests/test_x.py::TestY::test_z). No globs and no "
                  "directories. Runs offline with a 300-second limit; returns the exit code and the last "
                  "60 lines of output.")
RUN_TESTS_SCHEMA = {"type": "object", "required": ["paths"],
                    "properties": {"paths": {"type": "array", "items": {"type": "string"},
                                             "minItems": 1, "maxItems": 5}}}


def check_paths(wd: Path, paths) -> str | None:
    """Return an error message, or None if every path is a test file (or node id) inside wd."""
    if not isinstance(paths, list) or not 1 <= len(paths) <= 5:
        return "paths must be a list of 1 to 5 test files or node ids"
    for p in paths:
        if not isinstance(p, str) or not p or any(c in p for c in "*?[]"):
            return f"not allowed (no globs): {p!r}"
        f = (wd / p.split("::")[0]).resolve()
        if not f.is_relative_to(wd.resolve()) or not f.is_file():
            return f"not a test file inside the repository: {p!r}"
    return None


def bwrap_cmd(wd: Path, env: dict, paths) -> list[str]:
    """pytest inside bubblewrap: no network, /home and /tmp hidden, only the work dir writable."""
    venv = env["VIRTUAL_ENV"]
    cmd = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
           "--tmpfs", "/home", "--tmpfs", "/tmp", "--ro-bind", venv, venv, "--bind", str(wd), str(wd),
           "--unshare-net", "--unshare-pid", "--die-with-parent", "--new-session", "--clearenv",
           "--chdir", str(wd)]
    for k in ("PATH", "VIRTUAL_ENV", "PYTHONPATH"):
        cmd += ["--setenv", k, env[k]]
    cmd += ["--setenv", "HOME", str(wd), "--setenv", "LANG", "C.UTF-8"]
    return cmd + ["--", f"{venv}/bin/python", "-m", "pytest", "-q", "-p", "no:cacheprovider", *paths]


def make_run_tests(wd: Path, env: dict, calls: list):
    @tool("run_tests", RUN_TESTS_DESC, RUN_TESTS_SCHEMA)
    async def run_tests(args):
        paths = args.get("paths")
        err = check_paths(wd, paths)
        if err:
            calls.append({"paths": paths, "error": err})
            return {"content": [{"type": "text", "text": err}], "is_error": True}
        proc = await asyncio.create_subprocess_exec(*bwrap_cmd(wd, env, paths), stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.STDOUT)
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=300)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            calls.append({"paths": paths, "exit": "timeout"})
            return {"content": [{"type": "text", "text": "timed out after 300 s"}], "is_error": True}
        tail = "\n".join(out.decode(errors="replace").splitlines()[-60:])
        calls.append({"paths": paths, "exit": proc.returncode})
        return {"content": [{"type": "text", "text": f"exit code {proc.returncode}\n{tail}"}]}
    return run_tests


def make_audit(audit_path: Path):
    def log(**rec):
        with open(audit_path, "a") as f:
            f.write(json.dumps({"ts": round(time.time(), 3), **rec}, default=str) + "\n")

    async def pre_tool_use(inp, tool_use_id, context):
        name, args = inp["tool_name"], inp.get("tool_input") or {}
        if name == "Bash" and DENY.search(args.get("command", "")):
            log(event="PreToolUse", tool=name, input=args, decision="deny")
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                           "permissionDecisionReason": DENY_REASON}}
        log(event="PreToolUse", tool=name, input=args, decision="pass")
        return {}

    async def can_use_tool(name, args, context):
        log(event="can_use_tool", tool=name, input=args, decision="allow")
        return PermissionResultAllow(updated_input=args)

    return log, pre_tool_use, can_use_tool


def options(wd: Path, env: dict, audit_path: Path, test_calls: list, *, model="claude-haiku-5-5",
            settings: dict | None = None, cli_path: str | None = None, stderr=None) -> ClaudeAgentOptions:
    _, pre_tool_use, can_use_tool = make_audit(audit_path)
    lab = create_sdk_mcp_server("lab", tools=[make_run_tests(wd, env, test_calls)])
    return ClaudeAgentOptions(
        model=model, permission_mode="acceptEdits", max_turns=40, cwd=str(wd),
        system_prompt={"type": "preset", "preset": "claude_code", "append": APPEND},
        setting_sources=["project"], strict_mcp_config=True, mcp_servers={"lab": lab},
        hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[pre_tool_use])]},
        can_use_tool=can_use_tool, output_format={"type": "json_schema", "schema": SCHEMA},
        settings=json.dumps(settings) if settings else None, env=env,
        cli_path=cli_path or shutil.which("claude"), extra_args={"no-session-persistence": None},
        stderr=stderr)


def to_jsonable(msg):
    d = dataclasses.asdict(msg) if dataclasses.is_dataclass(msg) else {"value": msg}
    return {"_type": type(msg).__name__, **d}


async def fix(wd: Path, prompt: str, env: dict, audit_path: Path, **kw) -> dict:
    """Run fixbot once. Returns the result fields, timings and the raw message stream."""
    test_calls, stream, err_lines = [], [], []
    opts = options(wd, env, audit_path, test_calls, stderr=err_lines.append, **kw)

    async def prompt_stream():  # streaming input: required for can_use_tool in Python
        yield {"type": "user", "message": {"role": "user", "content": prompt}}

    t0 = time.monotonic()
    t_init = t_first = None
    init, result, error = {}, None, None
    try:
        async for msg in query(prompt=prompt_stream(), options=opts):
            stream.append(to_jsonable(msg))
            if isinstance(msg, SystemMessage) and msg.subtype == "init" and t_init is None:
                t_init, init = time.monotonic() - t0, msg.data
            elif isinstance(msg, AssistantMessage) and t_first is None:
                t_first = time.monotonic() - t0
            elif isinstance(msg, ResultMessage):
                result = msg  # keep the last one
    except ClaudeSDKError as e:  # e.g. ResultError after an error_max_turns result
        error = f"{type(e).__name__}: {str(e)[:500]}"
    return dict(result=result, init=init, stream=stream, test_calls=test_calls, stderr=err_lines, error=error,
                t_init_s=t_init, t_first_assistant_s=t_first, wall_s=time.monotonic() - t0)


if __name__ == "__main__":
    import sys
    wd, issue = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).read_text()
    venv = os.environ.get("VIRTUAL_ENV", "")
    env = {"PATH": os.environ["PATH"], "VIRTUAL_ENV": venv, "PYTHONPATH": str(wd)}
    out = asyncio.run(fix(wd, issue, env, wd.parent / f"{wd.name}.audit.jsonl"))
    r = out["result"]
    print(json.dumps(r.structured_output, indent=1), r.num_turns, r.total_cost_usd)
