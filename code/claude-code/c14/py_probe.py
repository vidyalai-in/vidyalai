"""Start-up probe for the Python fixbot (no prompt, no model call): import, options, connect(), disconnect()."""
import os
import time
t_start = time.perf_counter()
import asyncio, json, sys
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/.cache/vidyalai-scratch/c13/agent"))
import fixbot  # noqa: E402
from claude_agent_sdk import ClaudeSDKClient  # noqa: E402
t_import = time.perf_counter() - t_start


async def main(wd, settings, cli):
    t0 = time.perf_counter()
    import os
    opts = fixbot.options(wd, dict(os.environ), wd.parent / "probe.audit.jsonl", [], settings=settings, cli_path=cli)
    t_opts = time.perf_counter() - t0
    client = ClaudeSDKClient(opts)
    await client.connect()
    t_conn = time.perf_counter() - t0
    await client.disconnect()
    t_close = time.perf_counter() - t0
    print(json.dumps(dict(import_s=round(t_import, 4), options_s=round(t_opts, 4), connect_s=round(t_conn, 4),
                          close_s=round(t_close, 4))))

asyncio.run(main(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), sys.argv[3]))
