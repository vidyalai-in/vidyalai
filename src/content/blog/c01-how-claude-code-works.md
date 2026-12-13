---
title: "How Claude Code Works: The Agent Loop in Your Terminal"
description: "What Claude Code is, where it runs, its tools and startup context, and a measured baseline: one bug traced step by step, then 28 real bugs, 112 runs."
slug: "how-claude-code-works"
category: "coding-agents"
tags: ["claude-code", "agents", "tool-use", "caching", "cost", "evals"]
series: "claude-code"
seriesOrder: 1
pubDate: 2026-12-01
updatedDate: 2026-12-13
---

## TL;DR

Claude Code is an agent harness: the program around a Claude model that gives it tools, runs them on your machine, checks permissions and manages what the model sees. This part covers where it runs, how you sign in, its tools and what it sends the model before reading your code, then measures it on the 28 small Python bugs from [Agentic AI Part 8](/blog/coding-agents/). Claude Code 2.1.346 with Claude Haiku 5.5 resolved 84 of 84 runs, against 83 of 84 for that part's 150-line harness; these bugs are small and both sit at the ceiling, so the demo shows cost more than capability. Every run starts with about 23,000 tokens of instructions and tool definitions, so a run cost $0.0061 against $0.0018 (list-price estimates; the runs used a subscription), and Claude Sonnet 5.5 resolved 27 of 28 at $0.10 a run.

## Why it matters

Before Claude Code reads a single line of your repository, it has already sent the model about 23,000 tokens: its instructions, the definitions of 24 tools, a list of skills and a note about your machine. On 28 small Python bugs, that made each Claude Haiku 5.5 run cost 3.4 times as much, at list price, as a 150-line agent that fixed the same bugs just as often. Prompt caching keeps it affordable: 91% of the input tokens in those runs were read from the cache at a tenth of the input price, and without the cache the same runs would have cost about 3.1 times as much again.

Whether the machinery makes developers faster is a harder question. In METR's randomized trial of early-2025 tools, experienced open-source developers expected AI to cut their task time by 24% and believed afterwards that it had cut it by 20%. Measured, it made them 19% slower. A February 2026 follow-up saw signs of a speedup but called its own data "an unreliable signal" ([details below](#in-the-real-world)).

So this series measures. It is 16 parts on driving and configuring a real coding agent: [Agentic AI](/blog/what-is-an-ai-agent/) built agents from scratch, and this series takes the one Anthropic ships, one area per part, each with a demo of its own.

## The intuition

[Agentic AI Part 8](/blog/coding-agents/) pictured a coding agent as a contractor hired to fix one bug, carrying six hand tools for searching, reading, editing and running tests.

Claude Code is the same contractor arriving in a full van. A rulebook sits on the dashboard (the system prompt), power tools fill the shelves, a binder holds procedures to pull out when needed (skills), and a site supervisor checks each risky action against your house rules (permissions and the sandbox). The contractor also reads the note you left on the fridge (CLAUDE.md) before starting.

The analogy breaks in two places. A contractor reads the rulebook once; the model re-reads all of it, plus everything said so far, on every step, so the van costs money even while it is parked. And a contractor remembers your house tomorrow, while each Claude Code session starts empty unless you give it memory files (Part 3).

## What Claude Code is, and how you sign in

### A harness around the model

The docs page [How Claude Code works](https://code.claude.com/docs/en/how-claude-code-works) describes the agentic loop in three phases that "blend together": "gather context, take action, and verify results". It also defines the term this series leans on: "Claude Code is the layer around the model that provides the tools and manages the context the model sees. This surrounding layer is what the term agentic harness refers to."

[Agentic AI Part 1](/blog/what-is-an-ai-agent/) built the same loop in 160 lines of Python. Claude Code adds a large tool set, a permission system that decides which actions need your approval, an operating-system sandbox for shell commands, resumable sessions, automatic compaction when the context window fills, and extension points (skills, hooks, MCP servers, subagents) that later parts cover.

![Flowchart of the Claude Code loop. The startup context (system prompt, tool definitions, skills list, CLAUDE.md and environment) comes first, then your prompt, then a model request that reuses the cached prefix. If the model asks for a tool, the request goes through the permission rules and the sandbox. If allowed, the tool runs (Bash, Read, Edit, Write); if denied, a denial message is produced. Either way the result is appended to the conversation and the model is called again. When the model asks for no more tools, it gives the final answer.](/diagrams/c01-claude-code-loop.svg "The Claude Code loop. Every tool request passes the permission check first, and a denial goes back to the model as an error it can work around.")

A denied action doesn't end the run: the model reads the denial like any other tool result and tries something else. The baseline below shows how often that happens.

### Install and sign in

The [quickstart](https://code.claude.com/docs/en/quickstart) installs the native build with one command on macOS, Linux and WSL. Homebrew (`brew install --cask claude-code`) and WinGet (`winget install Anthropic.ClaudeCode`) also work but don't auto-update.

```bash
curl -fsSL https://claude.ai/install.sh | bash
claude --version     # 2.1.346 (Claude Code) on the machine used here
claude               # first launch opens a browser to sign in
```

Per [Authentication](https://code.claude.com/docs/en/authentication), as of version 2.1.346 you can sign in with:

| Account | How it bills | Notes |
|---|---|---|
| Claude Pro, Max or Ultra subscription | Included in the plan, within usage limits | The free claude.ai plan doesn't include Claude Code ([Setup](https://code.claude.com/docs/en/setup)) |
| Claude for Teams or Enterprise | The organization's plan | The account your admin invited |
| Claude Console | Per token, through an API key or keyless Console sign-in | For developers and automation |
| Amazon Bedrock, Google Cloud's Agent Platform, Microsoft Foundry | Your cloud account | Set environment variables before running `claude` |

An environment variable beats your login. `ANTHROPIC_API_KEY` ranks above the subscription, and "In non-interactive mode (`-p`), the key is always used when present", so a key forgotten in your shell profile turns a subscription run into a billed one, with no warning. `/status` shows which credential is active.

If you build a product on top, the [Legal and compliance](https://code.claude.com/docs/en/legal-and-compliance) page says developers, "including those using the Agent SDK, should use API key authentication through Claude Console or a supported cloud provider", and may not "route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users." Part 13 covers the Agent SDK.

## Where it runs and what it can do

### Surfaces

The same engine runs in several places, which the docs call surfaces. Per [Platforms and integrations](https://code.claude.com/docs/en/platforms) and the [overview](https://code.claude.com/docs/en/overview):

| Surface | Where the code runs | Best for |
|---|---|---|
| Terminal CLI (`claude`) | Your machine | Full feature set; scripting with `claude -p` and the Agent SDK are CLI-only |
| Desktop app | Your machine | Visual diff review, parallel sessions, app preview |
| VS Code and JetBrains extensions | Your machine | Working inside the editor, with inline diffs |
| Web at claude.ai/code | Anthropic-managed cloud VMs by default | Long tasks that should keep running when you disconnect |
| Mobile app | Cloud sessions, or your machine through Remote Control | Starting and checking tasks away from the desk |
| Remote Control | Your machine, driven from a browser or phone | Steering a local session from another device |
| Claude Tag in Slack | The organization's setup | Mentioning `@Claude` with a bug report and getting a pull request, on Team and Enterprise plans |
| GitHub Actions and GitLab CI/CD | Your CI runners | Automated reviews, triage, scheduled jobs (Part 11) |

CLAUDE.md files, settings and MCP servers carry across the local surfaces. This series uses the CLI, the surface you can script and measure.

### The built-in tools

The [tools reference](https://code.claude.com/docs/en/tools-reference) lists 54 tools, many tied to specific features. The init event at the start of a headless run lists the tools the model got: in this series' lab (Claude Code 2.1.346, Haiku 5.5 on Linux, web tools denied), 24 tools.

| Job | Tools in the session | What they do |
|---|---|---|
| Read and search | `Read`, `Bash` | `Read` returns numbered lines, up to 25,000 tokens per call. Search goes through `Bash` (`grep`, `find`) |
| Edit | `Edit`, `Write`, `NotebookEdit` | `Edit` is exact string replacement; `old_string` must appear exactly once |
| Run | `Bash`, `Monitor` | Shell commands, each in its own process; `Monitor` streams a background command's output |
| Delegate | `Task` (the `Agent` tool), `SendMessage`, `ListAgents`, `Workflow`, `Skill` | Subagents with their own context window, skills, multi-agent scripts |
| Schedule and organize | `CronCreate`, `ScheduleWakeup`, `EnterWorktree`, `ToolSearch` and others | Scheduling, worktrees, loading deferred tools |
| Web | `WebFetch`, `WebSearch` | Present by default; removed here because the lab denies them |

There is no dedicated search tool. On macOS, Linux and WSL, "Claude Code leaves Glob and Grep out of the default tool set, and Claude searches with `find` and `grep` through the Bash tool instead", backed by embedded `bfs` and `ugrep`. The to-do tools (`TaskCreate`, `TodoWrite`) are on by default only for older models, because "On newer models, Claude keeps track of multi-step work without a written checklist." (The init event names the subagent tool `Task`; the docs call it `Agent`.)

## What the model sees: one run, traced

### The startup context

Every request to the model starts with the same layers. [How Claude Code uses prompt caching](https://code.claude.com/docs/en/prompt-caching) orders them so the stable parts come first:

| Layer | Content | Changes when |
|---|---|---|
| System prompt | Core instructions, tool definitions | The set of loaded tool definitions changes |
| Project context | CLAUDE.md, auto memory, unscoped rules | Session start, `/clear` or `/compact` |
| Conversation | Your messages, Claude's replies, tool results | Every turn |

`/context` shows what the fixed part holds. It also works headless (`claude -p "/context"`), answering without a model call, for $0. In a fresh lab session it printed:

| Category | Tokens |
|---|---|
| System prompt | 2.5k |
| System tools (loaded tool definitions) | 8.8k |
| System tools, deferred | 15.2k, not sent until needed |
| Skills (names and descriptions) | 2.6k |
| Messages | 10 |
| Autocompact buffer | 33k reserved |
| Total in use | 13.9k of 1M |

Deferred definitions stay out of the request until the model loads one with `ToolSearch`, which happened once in 84 runs. There is no row for memory files because the lab loads none. The docs' [context window](https://code.claude.com/docs/en/context-window) page shows an illustrative session with a 4,200-token system prompt and no row for tool definitions, which are the biggest fixed item here.

The cache matches exact prefixes: a request reuses everything up to the first byte that differs. On a Claude subscription, Claude Code asks for a one-hour cache lifetime (time to live, TTL) for the main conversation; with an API key or a cloud provider the default is five minutes. Every cache write in these runs was reported as `ephemeral_1h_input_tokens`, as documented. For Haiku 5.5 the [pricing page](https://platform.claude.com/docs/en/about-claude/pricing) lists $0.10 per million input tokens, $0.20 for a one-hour cache write, $0.01 for a cache read and $0.50 for output.

### Seven requests to fix one bug

Here is one run, traced: Haiku 5.5 on the tomlkit bug where appending to a comma-first array produces invalid TOML, run with `--include-partial-messages` so the stream reports each request's output tokens.

| Step | What the model did | Cache read | Cache write | Output |
|---|---|---|---|---|
| 1 | `git status`, `ls` and a `grep` for comma handling in `tomlkit/items.py`, in one Bash call | 14,043 | 9,091 | 190 |
| 2 | Read `tomlkit/items.py` (a 15,000-character result) | 23,134 | 2,124 | 150 |
| 3 | Ran a Python snippet to inspect how the array stores its commas | 25,258 | 5,493 | 520 |
| 4 | Edited `Array.insert` (thinking hard first) | 30,751 | 1,096 | 6,619 |
| 5 | Ran the issue's cases against the fix | 31,847 | 6,716 | 358 |
| 6 | Ran the test suite, skipping a file whose git submodule was missing | 38,563 | 769 | 323 |
| 7 | Wrote the summary | 39,332 | 481 | 289 |
| Total | 7 requests, 44 s, resolved by the hidden tests | 202,928 | 25,770 | 8,449 |

Each request also sent 2 uncached input tokens. The CLI's `total_cost_usd` for the run was $0.0114, a list-price estimate, not a charge, since this machine runs on a subscription; the token counts times the list prices above give exactly that figure. Of the 8,449 output tokens, 6,123 were thinking, mostly before the edit.

![Stacked bar chart of the input tokens sent with each of the 7 model requests in the traced run. Step 1 sent 23.1k tokens, 14.0k read from the cache and 9.1k written. The totals then grow to 25.3k, 30.8k, 31.8k, 38.6k, 39.3k and 39.8k, and from step 2 on almost all of each request is read from the cache; the new part is mostly the previous tool's result.](/diagrams/c01-trace-context.svg "Input tokens per model request in one traced run (Haiku 5.5, Claude Code 2.1.346). Blue is read from the prompt cache, orange is new.")

The first request carried 23,136 tokens before the model had read any code. Of those, 14,043 were already cached from earlier runs: the 13.9k that `/context` reports, which is the same for every session on the same account and model. The other 9,091 were written fresh: the prompt (a few hundred tokens) and per-session context that `/context` doesn't itemize, starting with the working directory. The docs' section on cache scope explains that sessions in different directories therefore "build different prefixes and miss each other's cache". After that, the new tokens at each step are mostly the previous tool's output; the file read at step 2 appears as the 5,493 tokens written at step 3.

## The series and its lab

### Sixteen parts

| Part | Topic |
|---|---|
| 1 | How Claude Code works: the loop, surfaces, tools, a traced run and a baseline (this part) |
| 2 | The workflow that works: explore, plan, code, verify |
| 3 | CLAUDE.md and memory |
| 4 | Managing the context window |
| 5 | Permissions, modes and sandboxing |
| 6 | Skills and slash commands |
| 7 | Subagents and custom agents |
| 8 | Hooks: rules that always run |
| 9 | MCP in Claude Code |
| 10 | Plugins, marketplaces and customization |
| 11 | Headless Claude Code, CI and code review |
| 12 | Working in parallel |
| 13 | Build your own agent with the Claude Agent SDK |
| 14 | The Agent SDK in Java |
| 15 | OpenCode: an open-source coding agent |
| 16 | A coding-agent playbook |

### How the series measures

Every demo runs the installed, unmodified `claude` binary headless (`claude -p --output-format stream-json --verbose`) through one small Python runner, part of the lab code for this series at [github.com/vidyalai-in/vidyalai](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code). The runner:

- uses the machine owner's subscription login and removes `ANTHROPIC_API_KEY`, so a run can't fall back to a key; every init event must report `apiKeySource: "none"`;
- isolates runs from the owner's own setup with a clean configuration directory, `--setting-sources project`, `--strict-mcp-config`, auto memory off, and work directories outside the home folder (Claude Code reads `.claude/CLAUDE.md` from every ancestor directory, so a work directory under `/home/<user>` would load the user's own CLAUDE.md);
- turns on Claude Code's sandbox (bubblewrap on Linux) with no network and no reads of the home folder, plus deny rules for `WebFetch`, `WebSearch` and `Read` under the home folder, since the sandbox covers only shell commands; every run must report `sandbox_enabled: true`;
- logs tokens, turns, wall time and the CLI's `total_cost_usd`, which on a subscription is a client-side list-price estimate, not a charge;
- caps volume at about 150 Haiku-scale and 30 Sonnet runs per part.

The isolation check for this part: every run's init event listed no MCP servers and only Claude Code's five built-in plugins, `/context` listed no memory files, and a probe run asked to quote any CLAUDE.md or memory instructions replied `NONE`. To reproduce a demo, sign in with your own account (`claude`, then `/login`) or your own API key, which is billed.

## Try it

### The setup

The tasks are the 28 bugs from [Agentic AI Part 8](/blog/coding-agents/): real fixes of 1 to 16 lines from 9 small Python libraries, undone in current code so the bug returns. Each run gets a fresh git copy without the fix's tests; afterwards a grader restores the hidden tests and runs them offline, and a run is resolved only if every fail-to-pass test passes and no pass-to-pass test breaks.

The prompt is Part 8's instructions (find the cause, make the smallest fix, don't ask questions, summarize) plus the issue and "The existing tests live under tests/; pytest is installed." The rest is default:

- Claude Code 2.1.346, `claude -p` with `--permission-mode acceptEdits`, default effort (`medium` for both models, per [Model configuration](https://code.claude.com/docs/en/model-config)), no CLAUDE.md, no extra tools.
- The sandbox on with auto-allow, no network, no reads of the home folder; web tools denied.
- A Python environment like a developer's activated virtualenv: pytest and test plugins installed, `PYTHONPATH` pointing at the package (without it, pilot runs spent turns discovering the package wasn't importable).
- `claude-haiku-5-5`: all 28 tasks, 3 repeats, 84 runs. `claude-sonnet-5-5`: 28 tasks, 1 repeat.

Part 8's harness ran the same tasks and grader at the same effort level, through the API with its own 6 tools. Its rows below come from that article and were not rerun.

### The results

| Setup | Resolved (95% CI) | Model requests per run | Tokens per run | List-price estimate per run | Wall time per run |
|---|---|---|---|---|---|
| Part 8 harness, Haiku 5.5 | 83/84, 98.8% (93.6-99.8) | 6.8 | 31,505 | $0.00177 | 24 s |
| Claude Code, Haiku 5.5 | 84/84, 100% (95.6-100) | 6.4 | 177,116 | $0.0061 ($0.0052-0.0070) | 25 s (18-33) |
| Part 8 harness, Sonnet 5.5 | 81/84, 96.4% (90.0-98.8) | 4.6 | 14,218 | $0.0152 | not reported |
| Claude Code, Sonnet 5.5 | 27/28, 96.4% (82.3-99.4) | 6.0 | 170,238 | $0.1006 ($0.089-0.114) | 21 s (17-25) |

Resolved rates have 95% Wilson intervals; cost and time have bootstrap intervals that resample tasks. Tokens count everything sent and received, cached or not. Dollar figures are the CLI's `total_cost_usd` list-price estimates, not charges.

One run separates 84 from 83, well inside both intervals; on bugs this small both harnesses sit at the ceiling, so the demo can't say which fixes more. (The run Part 8 lost changed `initial == no_default` to `is`, breaking a hidden test; all three Claude Code runs kept the `==`.) Sonnet's one miss was a partial fix: on the marshmallow URL bug it handled the absolute URL but not the relative `#frag` case the issue also names.

Claude Code made about as many model requests as the small harness (6.4 against 6.8 for Haiku), but every request carried the startup context. A Haiku run moved 5.6 times as many tokens and cost 3.4 times as much; a Sonnet run moved 12 times as many and cost 6.6 times as much, 16.6 times a Claude Code Haiku run. Wall time was close to Part 8's 24 seconds (Haiku median 18.6 seconds, on a machine shared with other experiments).

![Horizontal bar chart of the list-price estimate per run on the 28 tasks. Part 8's harness with Haiku: $0.0018, 83 of 84 resolved. Claude Code with Haiku: $0.0061, 84 of 84. Part 8's harness with Sonnet: $0.0152, 81 of 84. Claude Code with Sonnet: $0.1006, 27 of 28.](/diagrams/c01-harness-cost.svg "List-price estimate per run on the 28 bugs, by harness and model. Error bars are 95% bootstrap intervals over tasks; Part 8 published no interval.")

### Where the tokens go

A Haiku run averaged 158,839 tokens read from the cache, 15,499 written to it, 13 uncached input tokens and 2,765 output tokens (868 of them thinking). At list prices, cache writes were 51% of the cost, reads 26% and output 23%. About 9,100 of the written tokens are the per-session part of the startup context: $0.0018 before the model does anything, as much as a whole Part 8 run. With no cache, the same input at the full price would have made a run cost about $0.019, 3.1 times as much.

Sonnet 5.5 lists one-hour cache writes at $4 per million tokens, 20 times Haiku's rate. Writes were 67% of a Sonnet run's cost, and the startup write alone, about $0.037, is more than twice a whole Sonnet run in Part 8's harness. Without the cache a Sonnet run would have cost about $0.35.

### What the model did, and what the harness stopped

Haiku worked mostly through the shell: 424 of its 555 tool calls were Bash, against 97 Edit, 27 Read, 6 Write and one ToolSearch, with no subagents. It ran the test suite in 83 of 84 runs (82 of 84 in Part 8's harness) and tried the issue's examples with `python -c` in 82. Sonnet ran the tests in all 28 runs, against 39 of 84 in Part 8's harness.

Denials were common. At least one command was denied in 22 of 84 Haiku runs (58 denials) and 16 of 28 Sonnet runs (23 denials), each with the checker's reason:

| Reason the command was denied | Haiku (58) | Sonnet (23) |
|---|---|---|
| Sets a variable first, almost always `PYTHONPATH=src python ...` | 43 | 16 |
| "A variable in this command can't be checked before it runs", such as `$TMPDIR` | 6 | 2 |
| A write or `cd` outside the work directory | 5 | 1 |
| `sed -i` editing a file inside a compound command | 1 | 4 |
| Parser and expansion checks | 3 | 0 |

The [sandbox reference](https://code.claude.com/docs/en/sandbox-reference) lists the first case: auto-allow can still ask about "Commands that set a variable first, such as `FOO=bar npm test`", and in a headless run a question becomes a denial. `PYTHONPATH` was already set; the models added it out of habit. The model got each denial as an error and rephrased, usually dropping the prefix or adding `sys.path.insert(0, "src")` to its snippet. No run failed because of a denial, though runs with one averaged 9.8 model requests against 5.2 (harder tasks also prompt more experiments).

The sandbox never had to block anything: no command reached for the network, a package installer or the hidden tests, and none failed with a sandbox write or network error. It did fail to start 37 times in 30 Haiku runs and 10 times in 5 Sonnet runs, with bubblewrap errors such as `Can't find source path` for paths it masks (settings files, `.mcp.json`, `.claude` folders in parent directories), apparently because sessions in neighboring folders created and deleted them at that moment. The model retried each time; expect the occasional spurious failure if you run sandboxed sessions side by side.

### Reading a run yourself

Every number above comes from the stream-json transcripts. This script prints the per-request table for a run saved with `--output-format stream-json --verbose`:

```python
import json
import sys

events = [json.loads(line) for line in open(sys.argv[1])]
init = next(e for e in events if e.get("subtype") == "init")
result = next(e for e in events if e["type"] == "result")
print("auth:", init["apiKeySource"], "| sandbox:", init["sandbox_enabled"])
print(len(init["tools"]), "tools:", ", ".join(init["tools"]))

steps = {}  # one entry per model request; a request's content blocks arrive as separate events
for e in events:
    if e["type"] == "assistant" and not e.get("parent_tool_use_id"):
        s = steps.setdefault(e["message"]["id"], {"usage": e["message"]["usage"], "tools": []})
        s["tools"] += [b["name"] for b in e["message"]["content"] if b["type"] == "tool_use"]

for i, s in enumerate(steps.values(), 1):
    u = s["usage"]
    print(f'{i:2d}  cache read {u["cache_read_input_tokens"]:6,}  '
          f'cache write {u["cache_creation_input_tokens"]:5,}  {s["tools"]}')
print("turns:", result["num_turns"], "| output tokens:", result["usage"]["output_tokens"],
      "| list-price estimate: $%.4f" % result["total_cost_usd"])
```

### What this does and doesn't show

The demo shows what Claude Code's default setup costs and how it behaves on 28 small, well-described Python bugs. It can't rank it against a minimal harness on success: both sit at the ceiling, and Part 8's rows come from its own article, run months earlier through the API. It says nothing about large repositories, vague issues or long sessions, where the extra machinery is meant to pay off; later parts test those. Sonnet had one repeat per task. Runs were graded by the hidden tests, and the transcripts were checked by the AI writing agent that ran the demo, with no human review.

## When to use it and when not

- Use the full harness for interactive work in a real repository. The fixed context pays for permissions, a sandbox, resumable sessions, checkpoints and the extensions of Parts 3 to 10, and in a long session the startup is written once and then read from the cache.
- Use `claude -p` for scripted one-shot jobs, and pre-approve what the job needs. Headless runs deny every command that would ask: 22 of 84 Haiku runs hit at least one denial, mostly commands like `PYTHONPATH=src pytest`. None failed, but each detour cost a turn.
- Use a minimal harness, or the Agent SDK with a trimmed tool set (Part 13), for thousands of small identical tasks where the bill matters more than the features. On these bugs the 150-line harness resolved as many runs for about a third of the list price.
- Start with Haiku 5.5 on small, well-described bugs. Sonnet 5.5 resolved 27 of 28 here at 16.6 times Haiku's list price; Part 16 looks at harder tasks where a stronger model pays for itself.
- Turn the sandbox on when Claude runs commands you won't watch, and know its limits: the docs say it "isn't a security boundary", and Read, Edit and Write run outside it, so protect secrets with `Read` deny rules too. Part 5 tests both.

## Setup checklist

Checked against the docs and `claude --help` for version 2.1.346.

1. Install, check the version, and run the read-only diagnostics:

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   claude --version
   claude doctor
   ```

2. Sign in with your own account: run `claude` and follow the browser prompt, or `claude auth login` first. If you mean to use your subscription, make sure no key is set (`unset ANTHROPIC_API_KEY`), then check `/status` inside a session.

3. Activate your project's virtual environment (and export variables such as `PYTHONPATH`) before you start `claude`, as the docs recommend. The model then needs fewer commands like `PYTHONPATH=src pytest`, which auto-allow won't approve.

4. Turn on the sandbox with auto-allow, and pre-approve your test command, in `.claude/settings.json`:

   ```json
   {
     "sandbox": {
       "enabled": true,
       "autoAllowBashIfSandboxed": true
     },
     "permissions": {
       "allow": ["Bash(python -m pytest *)", "Bash(pytest *)"],
       "deny": ["Read(./.env)", "Read(./secrets/**)"]
     }
   }
   ```

   On Linux and WSL2 the sandbox needs `bubblewrap` and `socat` (`sudo apt-get install bubblewrap socat` on Debian or Ubuntu).

5. Tell Claude how to run the tests, in a line or two of `CLAUDE.md` at the repository root (Part 3 covers this file):

   ```markdown
   - Run the tests with `python -m pytest -q`. The virtualenv is already active; don't prefix commands with variables.
   ```

6. Run one task headless and keep the transcript:

   ```bash
   claude -p "Fix the bug described in ISSUE.md, then run the tests." \
     --model claude-haiku-5-5 --permission-mode acceptEdits \
     --output-format stream-json --verbose > run.jsonl
   python3 steps.py run.jsonl
   ```

   In `-p` mode anything that would prompt is denied and listed in the result's `permission_denials` ([headless docs](https://code.claude.com/docs/en/headless)).

## In the real world

- METR's randomized controlled trial ([Becker et al., arXiv 2507.09089](https://arxiv.org/abs/2507.09089), July 2025) was not a study of Claude Code. Sixteen experienced open-source developers did 246 tasks in mature projects they had worked on for 5 years on average, each task randomly allowed or barred from AI; with AI they mostly used Cursor Pro with Claude 3.5 and 3.7 Sonnet. They forecast a 24% time saving and estimated afterwards that they had saved 20%. Measured, "allowing AI actually increases completion time by 19%". Experts had predicted savings of 38% to 39%.
- METR's [February 24, 2026 update](https://metr.org/blog/2026-02-24-uplift-update/) reran the design from August 2025 with 57 developers, 143 repositories and more than 800 tasks, as "agentic tools among open-source developers, such as Claude Code and Codex" spread. The ten returning developers showed an 18% speedup (confidence interval from 38% faster to 9% slower), the 47 new ones 4% (15% faster to 9% slower). METR calls the data "an unreliable signal": more developers refused to work without AI, and 30% to 50% held back tasks they didn't want to do without it. It thinks developers are likely "more sped up from AI tools now" than in early 2025 and that its estimate is probably a lower bound.
- [SWE-Bench Pro](https://labs.scale.com/leaderboard/swe_bench_pro_public) ([Deng et al., arXiv 2509.16941](https://arxiv.org/abs/2509.16941)) is the SWE-bench successor in current model cards: 1,865 tasks from 41 repositories, with a 731-task public set drawn from copyleft (GPL) projects to discourage training on them. Scale's leaderboard runs models in a fixed scaffold (mini-swe-agent for the top entries) with a 250-turn limit; its top entry on December 13, 2026 was 61.50 ± 3.10. Anthropic's [Claude Haiku 5.5 system card](https://www.anthropic.com/claude-haiku-5-5-system-card) reports 64.8% for Haiku 5.5 and 81.3% for Sonnet 5.5 (five trials, max effort, Anthropic's own setup), which can't be placed on Scale's board.
- Terminal-Bench ([Merrill et al., arXiv 2601.11868](https://arxiv.org/abs/2601.11868)) grades agents on whole terminal tasks, each with "a unique environment, human-written solution, and comprehensive tests". Version 2.0 had 89 tasks; [tbench.ai](https://www.tbench.ai/benchmarks) lists 3.0 (July 2026), 4.0 (August 2026) and 4.1 (November 2026). Anthropic's system card runs Terminal-Bench 4.0 (66 tasks) with "Claude Code in --bare mode at max thinking effort" and no internet: Haiku 5.5 scored 39.2% and Sonnet 5.5 70.6%.
- A leaderboard rank compares a model, a harness and a budget together. [Huang (arXiv 2609.07785)](https://arxiv.org/abs/2609.07785), September 2026, re-analyzed public logs from SWE-bench and other agent leaderboards and found that "close rank differences are often unresolved". In the baseline above, one model in two harnesses resolved the same share of bugs at different prices.

## Common misconceptions

- **"Claude Code is Claude in a terminal."** It is a harness around Claude that shapes the bill and can shape the result. Haiku 5.5 resolved 84 of 84 runs inside Claude Code and 83 of 84 inside a 150-line loop, at 3.4 times the list price.
- **"The startup context is free because it's cached."** Cache reads cost a tenth of the input price, but each new session writes the part that differs, about 9,100 tokens here. For Haiku that write alone, $0.0018 at list price, equals a whole Part 8 run.
- **"Headless mode does whatever it needs."** In `-p` mode every action that would prompt is denied; 22 of 84 runs had to work around one.
- **"The sandbox makes any command safe."** It limits what shell commands can write and reach, and the docs say it "isn't a security boundary". The file tools run outside it, which is why the lab also denies `Read` under the home folder.
- **"A high benchmark score means you'll be faster."** Benchmarks grade a model and a harness on fixed tasks. The one randomized trial of developers measured a 19% slowdown where they felt a 20% speedup.

## Key takeaways

- Claude Code is the agentic loop inside a harness that supplies tools, permissions, a sandbox, sessions and context management. The model decides what to do; Claude Code runs it and keeps the record.
- Before reading your code it sends about 23,000 tokens: the system prompt, 24 tool definitions, a skills list and the environment. In the baseline, 91% of all input came from the cache.
- On 28 small bugs, Claude Code with Haiku 5.5 resolved 84 of 84 runs at $0.0061 each, against 83 of 84 at $0.0018 for a minimal harness. Bugs this small show what the harness costs more than what it buys.
- Headless runs deny anything that needs approval, so pre-approve your test commands and start Claude Code inside your activated environment.
- METR measured a slowdown in 2025, and its 2026 follow-up calls its own newer data an unreliable signal. Measure on your own work.

## What's next

Part 2 is about driving Claude Code well: the workflow the docs recommend (explore, plan, code, verify), plan mode, specific prompts, and giving Claude a way to check its work. On the same 28 bugs it measures a vague prompt against a specific one, with and without tests, and with plan mode.

## Further reading

- [How Claude Code works (Claude Code docs)](https://code.claude.com/docs/en/how-claude-code-works): the agentic loop, tools, sessions, checkpoints and permission modes in one page.
- [Tools reference (Claude Code docs)](https://code.claude.com/docs/en/tools-reference): every built-in tool, which ones prompt, and per-tool behavior such as Edit's uniqueness rule.
- [How Claude Code uses prompt caching (Claude Code docs)](https://code.claude.com/docs/en/prompt-caching): the request layers, what invalidates the cache, and the one-hour versus five-minute TTL.
- [Explore the context window (Claude Code docs)](https://code.claude.com/docs/en/context-window): what loads before you type and what survives compaction.
- [Authentication](https://code.claude.com/docs/en/authentication) and [Legal and compliance (Claude Code docs)](https://code.claude.com/docs/en/legal-and-compliance): sign-in options, credential precedence, and the rules for subscriptions and API keys.
- [Run Claude Code programmatically (Claude Code docs)](https://code.claude.com/docs/en/headless): `claude -p`, output formats, and how denials are reported.
- [Claude Code 101 (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-101) and [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): Anthropic's free courses; the first matches this part.
- [Claude Haiku 5.5 system card (Anthropic, October 2026)](https://www.anthropic.com/claude-haiku-5-5-system-card): SWE-Bench Pro and Terminal-Bench 4.0 results, the latter run in Claude Code.
- [Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity (Becker et al., METR, 2025)](https://arxiv.org/abs/2507.09089) and [METR's February 2026 update](https://metr.org/blog/2026-02-24-uplift-update/): the randomized trial and why its follow-up is hard to read.
- [Terminal-Bench (Merrill et al., 2026)](https://arxiv.org/abs/2601.11868): how a terminal-task benchmark is built and verified.

