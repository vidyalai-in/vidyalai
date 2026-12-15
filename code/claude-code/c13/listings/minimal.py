import asyncio
from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query


async def main():
    opts = ClaudeAgentOptions(
        model="claude-haiku-5-5",
        system_prompt={"type": "preset", "preset": "claude_code"},  # the default is a minimal prompt
        permission_mode="acceptEdits",   # edit files without asking; other calls still need approval
        setting_sources=["project"],     # skip ~/.claude settings of whoever runs this
        max_turns=20,
    )
    async for msg in query(prompt="Fix the failing test in tests/test_dicttoolz.py", options=opts):
        if isinstance(msg, ResultMessage):
            print(msg.subtype, msg.num_turns, msg.total_cost_usd)


asyncio.run(main())
