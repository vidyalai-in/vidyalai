---
title: "Build Your Own Agent with the Claude Agent SDK"
description: "The Claude Agent SDK in Python and TypeScript: custom tools, hooks, permission callbacks, structured output. A repo-fixing agent measured against claude -p."
slug: "claude-agent-sdk"
category: "coding-agents"
tags: ["claude-code", "agents", "tool-use", "structured-output", "security"]
series: "claude-code"
seriesOrder: 13
pubDate: 2026-12-25
---

## TL;DR

The Claude Agent SDK is Claude Code as a library: your Python or TypeScript program starts the `claude` binary and talks to it while it works, so your code can add tools, veto tool calls and get a typed report back. This part covers the SDK as of Claude Code 2.1.346 (Python SDK 0.2.193, TypeScript 0.3.346), then builds fixbot, a small repo-fixing agent, and runs it against plain `claude -p` with the same model and instructions on 12 real fixes with shorter, user-style reports, twice each. Claude Haiku 5.5 resolved 14 of 24 runs as fixbot (95% CI 39 to 76%) and 18 of 24 under `claude -p` (55 to 88%): no clear difference on a small set picked after calibration runs, with a trend toward `claude -p`. Fixbot's median run cost $0.031 against $0.024 (list-price estimates on a subscription login). Its report said "fixed" in all 23 runs that returned one; the hidden tests agreed 13 times.

## Why it matters

Fixbot handed back a well-formed report in 23 of 24 runs, and every report said "fixed". The hidden tests passed in 13 of them. Catching the other 10 is the job of the code around the agent, and with the SDK that code runs inside the agent's loop.

[Part 11](/blog/claude-code-headless-ci/) ran Claude Code from scripts with `claude -p`: one prompt in, one answer out, nothing in between. The Agent SDK opens the middle: your functions become tools, your callbacks see each tool call before it runs, and a JSON schema shapes the answer. This part measures what those pieces change and what they only let you see.

## The intuition

Think of a restaurant kitchen. With `claude -p` you hand an order through the hatch and a plate comes back. With the Agent SDK you stand in the kitchen wearing a headset. You hear every step the chef takes. You can veto a step before it happens, lend the chef a tool from your own drawer, and ask for the dish on a form you designed. The chef and the recipes don't change.

The analogy breaks in two places. The chef works in a separate room: the SDK starts the `claude` command-line program and talks to it through pipes. And a tool you lend the chef stays in your house. It runs in your process with your permissions, outside the fence Claude Code puts around its shell commands, so if it runs code the model wrote, you build that fence yourself.

## What the SDK is: Claude Code as a library

The [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview) describes it as "the same tools, agent loop, and context management that power Claude Code, programmable in Python and TypeScript". An agent loop is the cycle [Agentic AI Part 1](/blog/what-is-an-ai-agent/) built by hand: the model picks a tool, the program runs it, the result goes back, and the loop repeats until the model answers without a tool call. Anthropic renamed the package from the Claude Code SDK in September 2025 because, in [its words](https://claude.com/blog/building-agents-with-the-claude-agent-sdk), "the agent harness that powers Claude Code (the Claude Code SDK) can power many other types of agents, too."

The [hosting page](https://code.claude.com/docs/en/agent-sdk/hosting) says it plainly: "When your code calls `query()`, the SDK spawns a separate `claude` CLI process and talks to it over stdio." Both packages bundle a Claude Code binary pinned to the SDK version, unless you point them at your own. The lab pointed its Python agent at the installed 2.1.346, and the process it started carried familiar flags:

```text
claude --output-format stream-json --verbose
  --append-system-prompt=You are fixbot, a repository-maintenance agent. ...
  --max-turns=40 --model=claude-haiku-5-5
  --permission-prompt-tool=stdio --permission-mode=acceptEdits
  --settings {"sandbox": {"enabled": true, ...}, ...}
  --mcp-config {"mcpServers": {"lab": {"type": "sdk", "name": "lab"}}}
  --strict-mcp-config --setting-sources=project --no-session-persistence
  --json-schema={"type": "object", ...}
  --input-format stream-json
```

That list, copied from the running process and shortened, shows what the SDK adds. Most options become the flags [Part 11](/blog/claude-code-headless-ci/) used with `claude -p`. Three don't: `--input-format stream-json` keeps a two-way channel open, `--permission-prompt-tool=stdio` sends permission questions to your code instead of refusing them, and an MCP server of type `sdk` lives inside your process. (MCP, the Model Context Protocol, is the standard way to give Claude Code extra tools; [Part 9](/blog/claude-code-mcp/) covered it.) Over that channel your functions answer the CLI while it runs.

Where it fits, from the overview's comparison:

| You want | Use |
|---|---|
| One task from a script or CI, output read afterwards | `claude -p` with `--output-format json` ([Part 11](/blog/claude-code-headless-ci/)) |
| Claude Code's tools and loop inside your own program, with your code deciding tool calls as they happen | Agent SDK (Python or TypeScript) |
| Your own small loop with your own tools, every token under your control | the Messages API (Client SDK) and its tool runner ([Agentic AI Part 1](/blog/what-is-an-ai-agent/)) |
| Anthropic to host the loop and the sandbox | Managed Agents |
| The loop from another language | `claude -p` as a subprocess, or an unofficial SDK (Part 14) |

### `query()` or `ClaudeSDKClient`

The Python package, `claude-agent-sdk` (0.2.193 here), has two entry points ([Python reference](https://code.claude.com/docs/en/agent-sdk/python)). `query()` is an async iterator that yields messages until the run ends; each call starts a new session. `ClaudeSDKClient` keeps one session open across several queries, for chat-style apps, and adds `interrupt()`, `set_model()` and `set_permission_mode()`. The TypeScript package, `@anthropic-ai/claude-agent-sdk` (0.3.346 here), folds both into one `query()`.

The smallest useful program:

```python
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
```

Two defaults surprise people. Since the rename, the SDK "no longer uses Claude Code's system prompt by default" ([migration guide](https://code.claude.com/docs/en/agent-sdk/migration-guide)): without the `preset` line you get a minimal prompt. And with `setting_sources` left out, `query()` "reads the same filesystem settings as the Claude Code CLI: user, project, and local settings, CLAUDE.md files, and `.claude/` skills, agents, and commands" ([Claude Code features in the SDK](https://code.claude.com/docs/en/agent-sdk/claude-code-features)), so a deployed agent picks up whatever sits in that machine's `~/.claude`.

The messages are typed: a `SystemMessage` with subtype `init` (tools, model, permission mode, `apiKeySource`), then `AssistantMessage` and `UserMessage` with text, tool calls and tool results, and a closing `ResultMessage` with `subtype`, `num_turns`, `total_cost_usd`, `usage` and, if you asked for one, `structured_output`.

### Who may sign in with what

The SDK uses whatever the CLI uses: a subscription login made with `claude` and `/login`, or `ANTHROPIC_API_KEY`. For products, the overview says: "Unless previously approved, Anthropic does not allow third party developers to offer claude.ai login or rate limits for their products, including agents built on the Claude Agent SDK." The [legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance) adds that developers building on the SDK "should use API key authentication through Claude Console or a supported cloud provider", and that "Advertised usage limits for Pro, Max, and Ultra plans assume ordinary, individual usage of Claude Code and the Agent SDK." The runs in this part are the machine owner's own experiments on their own login. Reproduce them with your own login or your own API key; an agent you build for other people needs an API key.

## The pieces of a repo-fixing agent

The demo agent, fixbot, gets a checkout and an issue, fixes the source and returns a report.

![Diagram. Your Python or TypeScript process holds query() and its options, the run_tests tool and the hook and permission callback. It starts the claude CLI subprocess and exchanges JSON messages with it over stdin and stdout. The CLI runs the agent loop, calls the Claude API, and runs Bash, Edit and Read itself, with Bash inside Claude Code's sandbox. It sends hook, permission and tool calls back to your process. Your run_tests tool runs pytest inside its own bubblewrap sandbox with no network and /home hidden.](/diagrams/c13-sdk-architecture.svg "Where each piece of fixbot runs. The in-process tool runs in your process, outside Claude Code's sandbox.")

### A custom tool, in your process

`@tool` turns an async Python function into a tool, and `create_sdk_mcp_server()` wraps it in an in-process MCP server ([custom tools](https://code.claude.com/docs/en/agent-sdk/custom-tools)). Claude sees it as `mcp__lab__run_tests`: server `lab`, tool `run_tests`. Fixbot's tool runs pytest on one to five named test files, never the whole suite, and returns the exit code and the last 60 lines.

The tool runs in the SDK host process. Claude Code's sandbox (bubblewrap on Linux, [Part 5](/blog/claude-code-permissions/)) wraps the Bash commands the CLI runs, not the code you hand it. A test file is code the model may have just written, so `run_tests` wraps pytest in `bwrap` itself:

```python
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
```

A probe checked the fence: a test file with three tests that open a socket to 1.1.1.1 port 53, list the home folder, and look for the folder holding the hidden tests. Run by a plain subprocess from the SDK host, all three passed. Run through `run_tests`, all three failed: "Network is unreachable", and the home folder did not exist. The [sandboxing page](https://code.claude.com/docs/en/sandboxing) says the same of command hooks and local MCP servers: they "run outside the sandbox, with the same access you have".

Tool search applies to your tools too: it "is on by default and defers SDK MCP tools", so the model sees only the name until it loads the definition with `ToolSearch` ([Part 9](/blog/claude-code-mcp/)). TypeScript can opt a tool out with `alwaysLoad: true`; the Python package has no such option, only the session-wide `ENABLE_TOOL_SEARCH` variable. Fixbot kept the default.

### Two gates: a hook and a permission callback

A hook is your function, called at a fixed point in the loop ([SDK hooks](https://code.claude.com/docs/en/agent-sdk/hooks)); [Part 8](/blog/claude-code-hooks/) covered the shell-script kind. In the SDK it is an async callback. Fixbot's `PreToolUse` hook has no matcher, so it sees every tool call. It writes each one to an audit file outside the repository and denies Bash commands that match `pip install`, `curl`, `wget` or `git push`, with a reason Claude reads.

The permission callback, `can_use_tool` (`canUseTool` in TypeScript), is a different gate. The [permissions page](https://code.claude.com/docs/en/agent-sdk/permissions) lists the order Claude Code checks a call in: hooks, deny rules, ask rules, permission mode, allow rules, and only then the callback. "Calls approved in either of these ways run without calling `can_use_tool`": an allow rule, or a permission mode such as `acceptEdits` approving a file edit. So a callback that "allows everything else" sees only what nothing earlier decided; to check every call, the docs point to a `PreToolUse` hook.

```python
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
```

In Python, `can_use_tool` needs streaming input: the prompt is an async generator yielding one user message ([user input](https://code.claude.com/docs/en/agent-sdk/user-input)), and the docs' example adds a `PreToolUse` hook to keep the stream open.

### A report your code can trust, or not

`output_format` takes a JSON Schema ([structured outputs](https://code.claude.com/docs/en/agent-sdk/structured-outputs)). Claude Code adds a `StructuredOutput` tool; the agent calls it with the report, a report that doesn't match goes back as an error to fix, and the validated object lands in `ResultMessage.structured_output`. The docs warn that `success` "doesn't by itself mean the run produced an answer": check `is_error` and that the field is present. Validation covers the shape, not whether the claims are true.

## Sessions, subagents, cost, errors and hosting

Sessions ([sessions page](https://code.claude.com/docs/en/agent-sdk/sessions)): pass a run's session ID as `resume` to continue it, add `fork_session=True` to branch a copy, or use `continue_conversation=True` for the directory's latest session. Forking branches the conversation, not the files: "If a forked agent edits files, those changes are real." For a run that leaves nothing on disk, TypeScript has `persistSession: false` and the Python page suggests the `CLAUDE_CODE_SKIP_PROMPT_HISTORY` variable; fixbot passed the CLI's `--no-session-persistence` through `extra_args`, and no transcript appeared.

Subagents ([subagents](https://code.claude.com/docs/en/agent-sdk/subagents)): the `agents` option takes `AgentDefinition`s with a `description`, a `prompt` and optional `tools`, `model` and `maxTurns`, the code form of the `.claude/agents/` files from [Part 7](/blog/claude-code-subagents/).

Cost ([cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)): `total_cost_usd` covers the whole run, subagents included; `usage` covers only the main loop. Both are client-side list-price estimates, and `max_budget_usd` can be overshot: "the estimate can pass this value".

Errors: when a run ends on an error result such as `max_turns`, the SDK yields the `ResultMessage` and then raises `ResultError` ([Python reference](https://code.claude.com/docs/en/agent-sdk/python#resulterror)). Wrap the loop in `try`.

### The same agent in TypeScript

The TypeScript package bundles the CLI too (2.1.346 in 0.3.346). Tools take a Zod schema (a TypeScript library for declaring data shapes), and the options are the same in camelCase. Fixbot's core, without the audit log:

```typescript
// The fixbot core in TypeScript: node agent.mts "<issue text>" (tested on Node 24; needs bwrap, and pytest for python3)
import { query, tool, createSdkMcpServer } from "@anthropic-ai/claude-agent-sdk";
import { z } from "zod";
import { execFileSync } from "node:child_process";

const wd = process.cwd();
const runTests = tool("run_tests", "Run pytest on 1 to 5 named test files. Offline, 300 s limit.",
  { paths: z.array(z.string()).min(1).max(5) },
  async ({ paths }) => {
    const args = ["--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/home",
      "--bind", wd, wd, "--unshare-net", "--die-with-parent", "--chdir", wd, "--", "python3", "-m", "pytest", "-q", ...paths];
    let out: string, code = 0;
    try { out = execFileSync("bwrap", args, { encoding: "utf8", timeout: 300_000 }); }
    catch (e: any) { out = String(e.stdout ?? e); code = e.status ?? 1; }
    return { content: [{ type: "text", text: `exit code ${code}\n${out.split("\n").slice(-60).join("\n")}` }] };
  });

for await (const msg of query({
  prompt: process.argv[2],
  options: {
    model: "claude-haiku-5-5", permissionMode: "acceptEdits", maxTurns: 40, persistSession: false,
    systemPrompt: { type: "preset", preset: "claude_code", append: "Run tests only with the run_tests tool." },
    settingSources: ["project"], strictMcpConfig: true,
    mcpServers: { lab: createSdkMcpServer({ name: "lab", tools: [runTests] }) },
    hooks: { PreToolUse: [{ hooks: [async (input: any) =>
      /\bpip3?\s+install\b|\bcurl\b|\bwget\b|\bgit\s+push\b/.test(input.tool_input?.command ?? "")
        ? { hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny",
            permissionDecisionReason: "No installs, downloads or pushes here." } } : {}] }] },
    canUseTool: async (name, input) => ({ behavior: "allow", updatedInput: input }),
    env: { ...process.env },  // TypeScript replaces the child's environment; Python merges
  },
})) if (msg.type === "result") console.log(msg.subtype, msg.num_turns, msg.total_cost_usd);
```

One difference can leak secrets. In Python, `env` is "merged on top of the inherited process environment"; in TypeScript, "this replaces the subprocess environment instead of merging with `process.env`" ([TypeScript reference](https://code.claude.com/docs/en/agent-sdk/typescript)). A Python host with `ANTHROPIC_API_KEY` set passes it to the CLI whatever you put in `env`. The lab's Python glue deletes every `CLAUDE*` and `ANTHROPIC*` variable from its own environment first, and a check of the running child found only the six `CLAUDE*` names the lab and SDK set, and no `ANTHROPIC*` variable.

Hosting follows from the subprocess model ([hosting page](https://code.claude.com/docs/en/agent-sdk/hosting)): "One agent session maps to one subprocess", with its own shell, working directory and transcripts on local disk. The page describes ephemeral containers (one per task, a bug fix is its example), long-running, hybrid and multi-agent patterns, suggests "1 GiB RAM, 5 GiB disk, and 1 CPU per agent" to start, and recommends a sandboxed container with an egress proxy and tool credentials kept out of the agent's environment.

## Try it: fixbot against `claude -p` on 12 real fixes

### Setup

The tasks are the harder set from [Part 2](/blog/claude-code-workflow/): 12 real fixes from 7 Python libraries (5 from sqlglot, a SQL parser; 2 from SymPy; one each from tomlkit, click, dateutil, toolz and astroid), undone in today's code, each with a shorter, user-style report and hidden tests. An AI agent built and calibrated the set. It is hard mainly because the reports are less detailed (Haiku resolved 40 of 41 runs on the first, detailed versions), and both the report style and the tasks were chosen after seeing those calibration runs. All numbers below come from fresh runs.

Two arms, each task twice, 48 runs, shuffled and run two at a time:

- fixbot: the agent above, on the Python SDK 0.2.193. The prompt is the issue in the series' usual template; the rules (run 1 to 5 named test files, prefer `run_tests` if it exists, no network, report status, files, tests and a summary) are appended to the `claude_code` system prompt.
- `claude -p`: the same `claude` binary through the lab runner, with the same rules pasted under the issue in the prompt, and the same model, permission mode, 40-turn limit, setting sources and MCP isolation.

Both used Claude Haiku 5.5 at default effort on Claude Code 2.1.346 (2.1.347 for the last 8 runs, 4 per arm, after the CLI updated itself mid-batch), with the sandbox on (no network, home folder unreadable), `acceptEdits`, and a settings allow rule for Bash, whose commands still ran sandboxed. The runs used the machine owner's subscription login; dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge. Hidden tests graded every run. The lab code for this series, with fixbot, its frozen spec and the analysis scripts, is at https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code.

### Results

| Arm (12 tasks, 2 runs each) | Resolved (95% CI) | 5 hardest | Other 7 | Turns, mean | List price per run, mean (median) | Wall time, median | Hit 40 turns |
|---|---|---|---|---|---|---|---|
| fixbot (Agent SDK) | 14/24, 58% (39-76) | 2/10 | 12/14 | 23.1 | $0.046 ($0.031) | 153 s | 1 |
| `claude -p` | 18/24, 75% (55-88) | 4/10 | 14/14 | 18.5 | $0.043 ($0.024) | 128 s | 2 |

The 5 hardest are the tasks Haiku failed most in calibration: four sqlglot tasks and a tomlkit task that merges three fixes. Per task, fixbot resolved more runs on 1, fewer on 4 and the same on 7. The intervals overlap widely (a Fisher exact test gives p = 0.36), so there is no clear difference, only a trend toward `claude -p`. Earlier parts measured Haiku at 19 of 24 on this set without any extra instruction ([Part 8](/blog/claude-code-hooks/)), in line with the `claude -p` arm. The SDK arm changed several things at once: where the rules sit, a custom test tool, a report schema. The demo can't say which of them, if any, cost the four tasks.

![Two panels. Left: share of runs resolved by the hidden tests with 95% Wilson intervals. All 12 tasks: fixbot 14 of 24, claude -p 18 of 24. 5 hardest: 2 of 10 and 4 of 10. Other 7: 12 of 14 and 14 of 14. Right: mean list-price estimate per run, $0.046 for fixbot and $0.043 for claude -p, with wide overlapping intervals; mean wall time per run, 156 s and 183 s, also overlapping.](/diagrams/c13-fixbot-vs-cli.svg "Fixbot (Agent SDK, Python) and claude -p on 12 real fixes, claude-haiku-5-5, Claude Code 2.1.346 (2.1.347 for 8 of 48 runs), 2 runs per task and arm. Whiskers: 95% Wilson intervals (left) and bootstrap intervals (right).")

Two `claude -p` runs on tomlkit and SymPy ran to the 40-turn limit, one at $0.34, which pulls that arm's means up. Fixbot's median run cost 27% more and took 25 seconds longer, it cost more on 9 of the 12 tasks, and it took 4.6 more turns on average. Two of those turns are built in: one `ToolSearch` call to load `run_tests`, and one `StructuredOutput` call for the report. Both arms read 92 to 93% of their tokens from the prompt cache, so a run moved about a million tokens for a few cents.

### What the SDK pieces changed

The custom tool changed how Haiku tested. Fixbot used `run_tests` in 23 of 24 runs (45 calls, 2.4 test files each on average) and ran `pytest` in the shell once. Each first use began with a tool search, `{"query": "select:mcp__lab__run_tests"}`, because the tool was deferred. The `claude -p` arm ran pytest through Bash in all 24 runs. In the first pilot, before the rule said "rather than with pytest in the shell", Haiku ignored the tool entirely.

Start-up was small next to a two-minute task. The `init` message arrived a median 0.6 seconds after `query()` began, and the first model output 2.5 seconds after, in the runs after a mid-experiment pause. In the first block of runs, earlier the same day, the same steps took a median 5.6 and 7.8 seconds; the lab didn't find out why.

### What they only made visible

The hook saw about 510 tool calls and denied none: no run in either arm tried `pip install`, `curl`, `wget` or `git push`. It was insurance, and its audit log made the counts in this section possible.

The permission callback saw 45 calls, all `run_tests`. `acceptEdits` approved 130 edits, the Bash allow rule 281 shell commands, and reads need no approval, so the callback saw 9% of what the agent did.

Every report was well formed, and many were wrong. 23 runs returned one on the first try, with no schema retries. All 23 said `"status": "fixed"`, and 10 of those failed the hidden tests: 8 on the 5 hardest tasks and 2 on SymPy. The 24th run fixed tomlkit correctly, hit the 40-turn limit before it wrote a report, and the SDK raised `ResultError` after the result message; a pipeline that trusts only the report would have thrown away a correct fix.

### Failure modes, counted

| Failure | fixbot, 24 runs | `claude -p`, 24 runs |
|---|---|---|
| Report said fixed, hidden tests failed | 10 | no report |
| Hit the 40-turn limit | 1 (fix correct, no report, `ResultError` raised) | 2 (both fixes correct) |
| Report failed the schema, retried | 0 | no report |
| `run_tests` refused a path or timed out | 0 | no tool |
| Hit the 20-minute run limit | 0 | 0 |
| Command denied by the hook | 0 | no hook |

### The TypeScript twin

The TypeScript fixbot (0.3.346, same prompt, tool, hook, callback, schema and settings, on the installed CLI, by then 2.1.347) ran toolz, dateutil and astroid once each. It resolved all three at $0.011 to $0.018 a run, with `init` after a median 0.64 seconds and first output after 2.3, level with that evening's Python runs (0.62 and 2.5); Node's own start-up and exit added 0.3 to 0.5 seconds per run. Every run printed a deprecation warning: because the app starts its own Claude Code, "its inline settings or sandbox option go on Claude Code's command line, where other users of the machine can read them". Setting `settingsDelivery: 'initialize'` sends them over stdin (Agent SDK 0.3.345 and Claude Code 2.1.327 or later). The Python SDK put them on the command line too, as the flag list above shows.

### What it does and doesn't show

All runs in this part, pilots and listing checks included, came to 55 Haiku runs and a list-price estimate of $2.26. The demo shows an SDK agent with the preset behaving like `claude -p` at a similar or slightly higher cost, a permission callback that sees little under `acceptEdits`, and a report that is a claim to check. It doesn't show that the SDK makes an agent better or worse: 24 runs per arm can't separate 58% from 75%, and the set is small, Python-only, picked after calibration and run on one model.

## When to use it and when not

Use the Agent SDK when:

- Your program must act during the run: approve or refuse tool calls by your own rules, stream progress, interrupt, or switch models.
- The agent needs a capability that lives in your code, such as a fenced test runner or an internal API, and a function is simpler than an MCP server.
- You're building a product on Claude Code's loop, signed in with an API key.

Stay with `claude -p` for one prompt and one answer. In the demo it resolved as many tasks or more, cost less per typical run and needed no code; `--json-schema` gives it the same report ([Part 11](/blog/claude-code-headless-ci/)). Use the Messages API directly ([Agentic AI Part 1](/blog/what-is-an-ai-agent/)) when you want every prompt token under your control and don't need Claude Code's tools, sandbox or sessions.

Either way, keep the checks that matter outside the model's report. Fixbot's report was wrong in 10 of 23 runs; only tests the agent never saw gave a reliable verdict.

## Setup checklist

Every option below is on the [Python reference](https://code.claude.com/docs/en/agent-sdk/python) or the [TypeScript reference](https://code.claude.com/docs/en/agent-sdk/typescript), and every flag is in `claude --help`, for Claude Code 2.1.346, Python SDK 0.2.193 and TypeScript SDK 0.3.346.

1. Install a pinned SDK. Each bundles a Claude Code binary, so upgrading the SDK upgrades the agent:

   ```bash
   python3 -m venv .venv && . .venv/bin/activate && pip install "claude-agent-sdk==0.2.193"
   npm install @anthropic-ai/claude-agent-sdk@0.3.346 zod
   ```

2. Sign in as yourself: run `claude` and `/login`, or set your own `ANTHROPIC_API_KEY`. Anything you ship to other people uses an API key.

3. Start an unattended agent from these options, then loosen what you need:

   ```python
   from claude_agent_sdk import ClaudeAgentOptions

   opts = ClaudeAgentOptions(
       system_prompt={"type": "preset", "preset": "claude_code", "append": "Your rules here."},
       setting_sources=["project"],   # or [] for none; leaving it out loads ~/.claude too
       strict_mcp_config=True,        # only the MCP servers you pass
       permission_mode="acceptEdits", # "dontAsk" refuses anything not pre-approved
       max_turns=40,
       extra_args={"no-session-persistence": None},  # keep no transcript on disk
   )
   ```

4. Turn on Claude Code's sandbox for the agent's shell, through `settings` (an inline JSON string or a file path):

   ```json
   {
     "sandbox": {"enabled": true, "autoAllowBashIfSandboxed": true, "allowUnsandboxedCommands": false,
                 "network": {"allowedDomains": []}},
     "permissions": {"deny": ["WebFetch", "WebSearch"]}
   }
   ```

5. Sandbox your own tools. Anything an in-process tool runs, it runs as you. Wrap it in `bwrap` (Linux), a container, or a separate service.

6. Put checks that must see every call in a `PreToolUse` hook, not in `can_use_tool`, and log from the hook.

7. Clean the environment. In Python, remove `ANTHROPIC_*` and `CLAUDE*` variables from `os.environ` before the first `query()`, because `env` is merged over it. In TypeScript, build `env` yourself, because it replaces the child's environment.

8. Read results defensively: catch `ClaudeSDKError` around the loop, check `subtype` and `is_error`, check that `structured_output` is not `None`, and verify any claim that matters (run the tests yourself) before acting on it.

## In the real world

Anthropic's September 2025 announcement says Claude Code "has begun to power almost all of our major agent loops", including uses outside coding such as "deep research, video creation, and note-taking" (Anthropic's statement, not measured here). Its own GitHub Action, the one [Part 11](/blog/claude-code-headless-ci/) ran, lists `@anthropic-ai/claude-agent-sdk` `^0.3.337` as a dependency in its [package.json](https://github.com/anthropics/claude-code-action/blob/main/package.json) as of December 2026.

Each concurrent session is its own `claude` process; in this lab each used about 170 MB of resident memory mid-run, before counting the tests it started.

The same job can be done without the SDK. [Agentic AI Part 16](/blog/agents-in-production/) built a docs agent on the raw Messages API at $0.0014 a page, and [Part 1](/blog/how-claude-code-works/) found Claude Code's startup context, about 23,000 tokens, made a Haiku run cost 3.4 times as much as a 150-line loop on small bugs. An SDK agent with the preset carries that same context: the price of tools, sandbox, permissions and sessions you don't write.

Anthropic also hosts the loop itself as [Managed Agents](https://platform.claude.com/docs/en/managed-agents/overview), with sessions in an Anthropic-managed or self-hosted sandbox. The SDK is for agents that must run in your own process, next to your code and data.

## Common misconceptions

- **"The SDK is a lighter Claude Code."** It starts the same `claude` binary, with the same tools and, with the preset, the same startup context. Fixbot's typical run cost a little more than `claude -p` on the same tasks.
- **"A permission callback sees every tool call."** It sees only calls that no hook, rule or permission mode settled first. Under `acceptEdits` with Bash allowed, fixbot's callback saw 45 of about 510 calls, all to its own tool. Use a `PreToolUse` hook to see everything.
- **"Custom tools run inside Claude Code's sandbox."** An in-process tool runs in your process with your permissions. Without its own `bwrap`, fixbot's test probe reached the network and listed the home folder; with it, both failed.
- **"A schema-valid report means the job is done."** Validation checks the shape. Fixbot said "fixed" 23 times and was right 13 times.
- **"The SDK only loads what I pass it."** By default it loads user and project settings, CLAUDE.md files and skills, and Python merges your `env` over the host's environment.

## Key takeaways

- The Agent SDK runs the `claude` binary as a subprocess; most options are `claude -p` flags, and what's new is that your code answers while the run goes.
- Set the basics on purpose: the `claude_code` preset, `setting_sources`, strict MCP config, a permission mode and a sandbox. Ship with an API key.
- In-process tools run outside Claude Code's sandbox. Fence anything that executes model-written code yourself.
- Hooks see every tool call; the permission callback sees only the leftovers. Fixbot's saw 9% of the calls.
- On 12 real fixes, fixbot and `claude -p` showed no clear difference (14 and 18 of 24 resolved), and fixbot's typical run cost 27% more. Its report said "fixed" 23 times; the hidden tests agreed 13 times. Verify outcomes outside the agent.

## What's next

Anthropic ships the Agent SDK for Python and TypeScript only. Part 14 ports fixbot, line for line, to an unofficial Java SDK that speaks the same stream-JSON protocol to the same `claude` binary, and compares the two runs: task results, start-up time and lines of code.

## Further reading

- [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview), Claude Code docs
- [Agent SDK reference: Python](https://code.claude.com/docs/en/agent-sdk/python) and [TypeScript](https://code.claude.com/docs/en/agent-sdk/typescript), Claude Code docs
- [Give Claude custom tools](https://code.claude.com/docs/en/agent-sdk/custom-tools), [Configure permissions](https://code.claude.com/docs/en/agent-sdk/permissions) and [hooks in the SDK](https://code.claude.com/docs/en/agent-sdk/hooks), Claude Code docs
- [Structured outputs](https://code.claude.com/docs/en/agent-sdk/structured-outputs) and [Track cost and usage](https://code.claude.com/docs/en/agent-sdk/cost-tracking), Claude Code docs
- [Hosting the Agent SDK](https://code.claude.com/docs/en/agent-sdk/hosting) and [Secure deployment](https://code.claude.com/docs/en/agent-sdk/secure-deployment), Claude Code docs
- [Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), Claude Code docs: who may sign in with what
- [Building agents with the Claude Agent SDK](https://claude.com/blog/building-agents-with-the-claude-agent-sdk), Anthropic, September 2025
- [claude-agent-sdk-python](https://github.com/anthropics/claude-agent-sdk-python) and [claude-agent-sdk-demos](https://github.com/anthropics/claude-agent-sdk-demos), Anthropic on GitHub
- [Claude Code in Action](https://anthropic.skilljar.com/claude-code-in-action) and [Introduction to Model Context Protocol](https://anthropic.skilljar.com/introduction-to-model-context-protocol), Anthropic Academy
- [bubblewrap](https://github.com/containers/bubblewrap), the sandboxing tool behind Claude Code's Linux sandbox and fixbot's `run_tests`
