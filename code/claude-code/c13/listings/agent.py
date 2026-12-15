import asyncio
import re
import sys

from claude_agent_sdk import ClaudeAgentOptions, HookMatcher, PermissionResultAllow, ResultMessage, query
from tools import lab

DENY = re.compile(r"\bpip3?\s+install\b|\bcurl\b|\bwget\b|\bgit\s+push\b")
REPORT = {"type": "object", "required": ["status", "files_changed", "tests_run", "summary"], "properties": {
    "status": {"enum": ["fixed", "not_fixed", "gave_up"]}, "summary": {"type": "string"},
    "files_changed": {"type": "array", "items": {"type": "string"}},
    "tests_run": {"type": "array", "items": {"type": "string"}}}}


async def guard(inp, tool_use_id, ctx):  # PreToolUse hook: runs for every tool call
    cmd = inp["tool_input"].get("command", "") if inp["tool_name"] == "Bash" else ""
    print("hook:", inp["tool_name"], cmd[:60])
    if DENY.search(cmd):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": "No installs, downloads or pushes here."}}
    return {}


async def approve(name, args, ctx):  # runs only for calls that nothing else approved
    print("callback:", name)
    return PermissionResultAllow(updated_input=args)


async def one_message():  # streaming input, which can_use_tool needs in Python
    yield {"type": "user", "message": {"role": "user", "content": sys.argv[1]}}


async def main():
    opts = ClaudeAgentOptions(
        model="claude-haiku-5-5", permission_mode="acceptEdits", max_turns=40,
        system_prompt={"type": "preset", "preset": "claude_code",
                       "append": "Run tests only with the run_tests tool. There is no network."},
        setting_sources=["project"], strict_mcp_config=True, mcp_servers={"lab": lab},
        hooks={"PreToolUse": [HookMatcher(hooks=[guard])]}, can_use_tool=approve,
        output_format={"type": "json_schema", "schema": REPORT})
    async for msg in query(prompt=one_message(), options=opts):
        if isinstance(msg, ResultMessage):
            print(msg.subtype, msg.num_turns, msg.total_cost_usd, msg.structured_output)


asyncio.run(main())
