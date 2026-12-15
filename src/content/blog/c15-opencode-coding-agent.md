---
title: "OpenCode: An Open-Source Coding Agent, Next to Claude Code"
description: "How OpenCode works, how it maps to Claude Code, the 2026 rules on Claude subscriptions, and both harnesses on a free 9B model on a laptop GPU."
slug: "opencode-coding-agent"
category: "coding-agents"
tags: ["claude-code", "agents", "tool-use", "security", "cost"]
series: "claude-code"
seriesOrder: 15
pubDate: 2026-12-29
---

## TL;DR

- OpenCode is an MIT-licensed coding agent that runs almost any model: hosted ones on your own key, free ones from its own service, or open-weight ones on your own GPU. Its parts map closely onto Claude Code's: Build and Plan agents, subagents, AGENTS.md (with a fallback to CLAUDE.md), MCP, plugins and undo.
- The defaults differ. OpenCode allows every tool and path except `.env` files without asking, and documents no operating-system sandbox. Claude Code asks first and can sandbox shell commands.
- Anthropic's terms say Claude subscription logins are for Claude Code and Anthropic's own apps; other tools should use an API key. OpenCode removed its Claude Pro/Max login in March 2026 after "anthropic legal requests".
- On a laptop GPU, one free 9B model fixed 25 of 28 bug runs inside OpenCode and 19 of 28 inside Claude Code, with Claude Code told the model's real window and output size. The gap could be chance (paired p = 0.11), and Anthropic doesn't support Claude Code on non-Claude models; its first prompt was three times larger and it compacted in half the runs. Claude Code on Haiku 5.5 fixed all 28, 8 to 10 times faster by median time.

## Why it matters

Fourteen parts of this series studied one harness. A harness is the program around a model: it sends the prompt, offers tools such as "read a file" and "run a command", runs the tools the model asks for, and decides what stays in the conversation. Claude Code is Anthropic's harness for Claude models. OpenCode is the best-known open-source one, and it runs nearly any model.

It gets a full part because it shows which parts of Claude Code are design choices: permissions, instruction files, subagents and undo exist in both, with different defaults. It is the usual answer when Claude Code can't be used, such as code that must stay on the machine or a company that buys models elsewhere. And the rules changed in 2026: many developers ran OpenCode on a Claude subscription until Anthropic stopped it.

The demo asks a question this series couldn't ask before: with the model held fixed, does the harness change the result?

## The intuition

Claude Code is a car sold with its engine. You can adjust the seats, mirrors and radio (Parts 3 to 10), but the engine is a Claude model and the maker decides where the warranty applies.

OpenCode is a kit car. The chassis and dashboard are open source, and you bolt in any engine that fits: a hosted model paid per token, a free model from OpenCode's own service, or an open-weight model on your own GPU. The kit even has a mount labelled "Claude", but whether you may run it on your subscription is the engine maker's call.

The analogy breaks in two places. A harness and its model are not designed apart: each model is trained on some tool formats and prompt styles more than others, so one harness can behave very differently with another model. And the kit's owner fits the brakes: OpenCode ships with permissive defaults and no sandbox, where Claude Code ships with permission prompts and an optional sandbox.

## Step 1: one server, many clients, any provider

### The architecture

[OpenCode](https://opencode.ai/docs/) calls itself "an open source coding agent", "available as a terminal-based interface, desktop app, or web app". The code is at [github.com/anomalyco/opencode](https://github.com/anomalyco/opencode) under the MIT license (the old sst/opencode address redirects there), with 233,034 stars on December 14, 2026. The docs cover OpenCode 2; the newest release was v2.5.1 on December 9, and the demo ran v2.2.5.

The design is client and server. Per the [CLI docs](https://opencode.ai/docs/cli/), "By default, OpenCode discovers or starts one shared background server for your user account. Every local OpenCode client connects to that server, which owns sessions, configuration, integrations, permissions, and tool execution." The TUI (the full-screen terminal interface), the desktop app, a web UI and your own scripts are all clients; the server publishes an HTTP API with a TypeScript client.

Claude Code works the other way round. Each `claude` process is its own agent, and programs drive it through stream-json output or the Agent SDK ([Part 11](/blog/claude-code-headless-ci/) covers headless runs; Part 13 covers the SDK).

For scripts, `opencode run "..."` sends one prompt without the interface, and `--standalone` runs "a private server instead of the background service", so a CI job or an experiment never attaches to a server some other process configured:

```bash
opencode run --standalone --format json --model ollama/ornith:9b \
  "Find the cause of the bug in ISSUE.md and fix it"
```

`--format json` prints one JSON event per line, the counterpart of Claude Code's `--output-format stream-json`.

### Providers and models

OpenCode reads its model list from [models.dev](https://models.dev), an open catalog, and you connect a provider with `/connect` in the TUI or `opencode auth login`. Three kinds of model are on offer:

- Paid hosted models: your own key for Anthropic, OpenAI, Google and many others, or OpenCode's [Console](https://opencode.ai/docs/console/models/) service.
- Free hosted models: the Console lists about a dozen marked free "for a limited time". Some come with data terms; for Big Pickle, "The team is using this time to collect feedback and improve the model."
- Local models: per the [providers page](https://opencode.ai/docs/providers/), "OpenCode probes `http://127.0.0.1:11434`, discovers completion models, and adds them to `/models` without an account connection." That is the default port of [Ollama](https://ollama.com), a local model server built on llama.cpp.

## Step 2: agents, instructions and permissions

### Build, Plan and subagents

OpenCode ships two primary agents and two subagents ([agents docs](https://opencode.ai/docs/agents/)):

| Agent | Kind | What it may do by default |
|---|---|---|
| Build | primary | "Default coding agent. Tools and access outside the workspace are allowed by default; sensitive environment-file reads ask for approval." |
| Plan | primary | "Explores and plans without editing normal project files." |
| General | subagent | Research and multi-step work, but "cannot launch more subagents" |
| Explore | subagent | "Searches and reads code or web sources without editing files." |

Shift+Tab cycles between primary agents. Subagents "run with fresh context in their own child sessions", and custom agents are Markdown files in `.opencode/agents/` with their own model, prompt and permission rules. Plan is the nearest thing to Claude Code's plan mode ([Part 2](/blog/claude-code-workflow/)), except that in OpenCode it is a separate agent and in Claude Code a permission mode.

### opencode.json and AGENTS.md

Configuration is JSON in `~/.config/opencode/opencode.json` (global) or `opencode.json` in the project ([config docs](https://opencode.ai/docs/config/)). Version 2 renamed most keys (`providers`, `agents`, `permissions`, `policies`, `plugins`, `mcp.servers`), but per the [migration page](https://opencode.ai/docs/migrate-v1/) "The V1 config format remains supported".

Project instructions go in AGENTS.md, the cross-tool file [Part 3](/blog/claude-md-memory/) measured. OpenCode also reads Claude Code's files ([instructions docs](https://opencode.ai/docs/instructions/)):

> In any directory without an `AGENTS.md`, OpenCode reads `CLAUDE.md` instead. Without a global `~/.config/opencode/AGENTS.md`, it reads `~/.claude/CLAUDE.md`.

So your personal Claude Code instructions follow you into OpenCode unless you create a global AGENTS.md or set `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1`. OpenCode also searches `.claude/skills` ([skills docs](https://opencode.ai/docs/skills/)), so a skill from [Part 6](/blog/claude-code-skills/) can load in both. Claude Code does the mirror image: it reads AGENTS.md when no CLAUDE.md exists.

### Permissions: open by default, and no sandbox

Permissions differ most. The [permissions docs](https://opencode.ai/docs/permissions/) give the rules every agent starts from:

```jsonc
[
  { "action": "*", "resource": "*", "effect": "allow" },
  { "action": "read", "resource": "*.env", "effect": "ask" },
  { "action": "read", "resource": "*.env.*", "effect": "ask" },
  { "action": "read", "resource": "*.env.example", "effect": "allow" },
]
```

Everything is allowed except reading `.env` files, and reads and edits outside the project "proceed without a prompt". The migration notes say: "V1 asks before accessing paths outside the project. V2 does not." Rules are `{action, resource, effect}` entries where "The last matching rule wins", so you tighten the defaults by appending rules.

The docs describe no operating-system sandbox. The `shell` tool "executes a command in the host user's shell" with "the host user's filesystem, process, and network authority" ([tools docs](https://opencode.ai/docs/tools/)). Claude Code asks before edits and commands by default, and on macOS, Linux and WSL2 can run shell commands in an OS sandbox you turn on with `/sandbox` ([sandboxing docs](https://code.claude.com/docs/en/sandboxing); [Part 5](/blog/claude-code-permissions/) measured it). So the demo ran every OpenCode session inside bubblewrap (bwrap), the Linux tool Claude Code's own sandbox uses, with no network and the home folder hidden.

## Step 3: extensions, and the map to Claude Code

### MCP, plugins, LSP and GitHub

MCP servers go under `mcp.servers`. OpenCode 2 turns on Code Mode by default: instead of listing every MCP tool in every request, one `execute` tool "runs JavaScript in Code Mode so the agent can call and combine tools from the catalog". It attacks the problem Claude Code's tool search solves ([Part 9](/blog/claude-code-mcp/)): tool definitions cost tokens on every request. The Code Mode runtime also "provides `fetch` for HTTP requests", a network path that bypasses the shell.

Plugins are JavaScript or TypeScript files that register hooks in code, such as `execute.before` before any tool runs. Claude Code's hooks ([Part 8](/blog/claude-code-hooks/)) are shell commands declared in settings.

LSP (Language Server Protocol, the standard editors use to get errors and go-to-definition from a language server) went the other way in each tool. The migration page says OpenCode 2 "accepts and preserves `lsp` configuration, but it does not run language servers, expose LSP tools, or produce LSP diagnostics". Claude Code has an `LSP` tool that "automatically reports type errors and warnings" after each edit once a plugin provides a language server ([tools reference](https://code.claude.com/docs/en/tools-reference)).

GitHub mentions (`/opencode` in a comment) are documented only for OpenCode 1 ([v1 GitHub docs](https://opencode.ai/v1/docs/github/)); Claude Code's counterpart is `@claude` through its GitHub Action ([Part 11](/blog/claude-code-headless-ci/)).

### Side by side

| Area | OpenCode 2 (docs, December 2026) | Claude Code 2.1.346 | The difference that matters |
|---|---|---|---|
| Models | Any provider on models.dev, local servers, free hosted models | Claude models (direct, Bedrock, Vertex, Foundry); other models only through a gateway Anthropic doesn't support | Choice of model is OpenCode's main reason to exist |
| Process model | One shared background server; TUI, desktop, web and scripts are clients | One process per session; SDK and stream-json for programs | Use `--standalone` for isolated or CI runs |
| Headless | `opencode run --format json` | `claude -p --output-format stream-json` | Both emit line-delimited JSON events |
| Agents | Build and Plan; General and Explore subagents | One agent with permission modes; Explore, Plan and general-purpose subagents | Plan is an agent in OpenCode, a mode in Claude Code |
| Instructions | AGENTS.md; falls back to CLAUDE.md, including `~/.claude/CLAUDE.md` | CLAUDE.md; reads AGENTS.md when no CLAUDE.md exists | One AGENTS.md can serve both |
| Permissions | Allow by default; ordered allow, ask and deny rules | Asks by default; modes plus allow, ask and deny rules | OpenCode needs rules written before you trust it |
| OS sandbox | None documented | Optional bubblewrap or Seatbelt sandbox for shell commands | Run OpenCode in a container or sandbox yourself |
| MCP | `mcp.servers`, Code Mode on by default | `claude mcp add`, `.mcp.json`, tool search | Both avoid loading every tool definition up front |
| Extensions | JS/TS plugins with hooks in code | Hooks as shell commands; plugins bundle skills, agents, hooks, MCP | Hooks are code in OpenCode, config in Claude Code |
| Language servers | Not run in version 2 | `LSP` tool through plugins | Claude Code gets type errors after edits |
| Undo | `/undo` and `/redo` with Git-backed snapshots | Checkpoints and `/rewind` | Similar; both say keep committing |
| GitHub | `/opencode` mentions (version 1 docs) | `@claude` mentions through the GitHub Action | Similar |

## Step 4: Claude subscriptions and third-party harnesses

A third-party harness is any agent program other than Anthropic's own apps that calls Claude. Calling Claude from one with an API key has always been fine; you pay per token. What changed in 2026 was whether such a tool may sign in with a Claude Pro, Max or Ultra subscription instead. The record, from primary sources:

| Date | Who | What they said or did |
|---|---|---|
| January 9, 2026 | Thariq Shihipar, then on Anthropic's Claude Code team ([X](https://x.com/trq212/status/2009689809875591565)) | "Yesterday we tightened our safeguards against spoofing the Claude Code harness after accounts were banned for triggering abuse filters from third-party harnesses using Claude subscriptions." And: "Third-party harnesses using Claude subscriptions create problems for users and are prohibited by our Terms of Service." |
| By February 18, 2026 | Anthropic's Legal and compliance page ([Internet Archive copy](https://web.archive.org/web/20260218171531/https://code.claude.com/docs/en/legal-and-compliance)) | "Using OAuth tokens obtained through Claude Free, Pro, or Max accounts in any other product, tool, or service — including the Agent SDK — is not permitted" |
| March 19, 2026 | OpenCode maintainers, [PR #18186](https://github.com/anomalyco/opencode/pull/18186) "anthropic legal requests" | "Remove opencode-anthropic-auth builtin plugin"; the [v1.3.0 changelog](https://opencode.ai/changelog/v1.3.0) (March 22) reads "Removed anthropic oauth plugin" |
| April 3, 2026 | Boris Cherny, Anthropic ([X](https://x.com/bcherny/status/2040206440556826908)) | "Starting tomorrow at 12pm PT, Claude subscriptions will no longer cover usage on third-party tools like OpenClaw. You can still use these tools with your Claude login via extra usage bundles (now available at a discount), or with a Claude API key." |
| October 30, 2026 | OpenCode, [PR #58782](https://github.com/anomalyco/opencode/pull/58782) | Adds a "Claude Agent" provider that "runs Claude models through the user's own Claude Code login, using the Claude Agent SDK" |
| December 2026 (current) | Anthropic's Legal and compliance page | OAuth "is designed to support ordinary use of Claude Code and other native Anthropic applications"; developers "should use API key authentication through Claude Console or a supported cloud provider" |

The current page draws the line this way:

> Anthropic does not permit third-party developers to offer Claude.ai login into their own applications, or to route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users. Moreover, developers may not collect, store, or intermediate Claude.ai credentials or session tokens — sign-in to a Claude account must complete through Anthropic's own flow.

It adds that this does not "prevent an end user from signing in to the unmodified Claude Code binary with their own Claude subscription". Anthropic's [support article on logging in](https://support.claude.com/en/articles/13189465-log-in-to-your-claude-account) (updated December 8, 2026) calls API keys "the preferred way to access Anthropic services using third-party software", says Anthropic "may at its discretion allow paid subscribers who have enabled usage credits to use certain third-party tools", and prohibits tools that "misrepresent their identity to Anthropic's servers" or "attempt to route third-party traffic against subscription limits".

OpenCode's newer Claude Agent provider launches your installed Claude Code, signed in through Anthropic's own flow; per its [docs page](https://opencode.ai/docs/claude-agent/), "Claude Code calls the model, and OpenCode does everything else". We found no Anthropic statement about it, and this article takes no position. The demo didn't use it: by the site owner's rule, OpenCode here never touched an Anthropic key or a Claude subscription. If you want Claude models in OpenCode without doubt, use an API key.

## Try it

### The setup

Two harnesses ran on the same free local model, with Claude Code on Claude Haiku 5.5 as a reference.

![Diagram of the lab. Inside a bwrap sandbox with no network and the home folder hidden, OpenCode 2.2.5 runs headless and reaches the model only through a socat bridge. The bridge and Claude Code 2.1.346 (with a dummy token and no login) both send requests to a logging proxy, OpenCode in the OpenAI-style chat format and Claude Code in the Anthropic Messages format. The proxy forwards to Ollama 0.40.22 serving ornith:9b on an 8 GB laptop GPU. Separately, Claude Code 2.1.346 with Haiku 5.5 talks to the Anthropic API on a subscription login as the reference.](/diagrams/c15-local-harness-lab.svg "The lab: two harnesses on one local model behind a logging proxy, and a Claude Code reference arm.")

Both local harnesses used one Ollama server through one proxy that logged each request's tokens and credentials.

- Tasks: 14 of the 28 bugs from [Agentic AI Part 8](/blog/coding-agents/), every other one in alphabetical order, picked before any local run and covering all 9 libraries. Each run got a fresh copy of the repository; a grader then restored the hidden tests and ran them offline. A run is resolved only if every fail-to-pass test passes and no pass-to-pass test breaks.
- Prompt: [Part 1](/blog/how-claude-code-works/)'s prompt, word for word.
- Model: `ornith:9b`, a 9-billion-parameter coding model released under the MIT license by Deep Reinforce in June 2026, built on Qwen 3.5. It supports tool calls and thinking, and its 5.6 GB 4-bit download fits an 8 GB RTX 4060 Laptop GPU. Ollama 0.40.22 served it with a 65,536-token window and a 4-bit KV cache (the attention layers' per-token memory), which kept all 33 layers on the GPU at about 29 tokens a second.
- OpenCode arm: OpenCode 2.2.5, `opencode run --standalone --format json --auto` (approve everything not denied), the default Build agent, only the `ollama` provider allowed, web fetches denied, a fresh empty home folder per run, all inside bwrap.
- Claude Code local arm: `claude -p` with `acceptEdits`, its sandbox on and Bash allowed inside it, `ANTHROPIC_BASE_URL` pointed at Ollama, a dummy `ANTHROPIC_AUTH_TOKEN`, an empty config folder with no login, `CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536` and `CLAUDE_CODE_MAX_OUTPUT_TOKENS=16384`.
- Reference arm: `claude-haiku-5-5` on the site owner's subscription login, same prompt, sandbox and permissions.
- Every arm ran each task twice (28 runs), with the lab's 1,200-second limit per run. The local arms took turns on the GPU. Claude Code was version 2.1.346 in every run of both its arms: the installed CLI updated itself to 2.1.347 during the batch, but every Haiku run reported 2.1.346 at startup, and the local arm used a pinned 2.1.346 binary.

The AI writing agent wrote the runner, proxy and analysis for this article, runs were graded by the hidden tests, and no person reviewed them. Haiku's dollar figure is the CLI's list-price estimate, not a charge.

A two-task pilot, not counted, set two things. An 8-bit KV cache pushed layers off the GPU and slowed generation to about 2 tokens a second, hence 4-bit. And with its default 32,000-token output reserve for unknown models, Claude Code compacted at about 30K tokens and then repeated one shell command about 60 times until the limit, hence the 16,384 cap.

### What happened

| Arm | Resolved (95% CI) | Mean wall time (95% CI) | Median wall time | Timeouts | Model requests per run | Output tokens per run |
|---|---|---|---|---|---|---|
| Claude Code + Haiku 5.5 | 28/28 (88-100%) | 19 s (18-21) | 20 s | 0 | 6.4 | 1,991 |
| Claude Code + ornith:9b | 19/28 (49-82%) | 455 s (309-617) | 194 s | 5 | 19.8 | 11,596 |
| OpenCode + ornith:9b | 25/28 (73-96%) | 227 s (165-303) | 161 s | 0 | 16.2 | 6,381 |

![Two bar charts. Left: runs resolved with 95% intervals: Claude Code with Haiku 5.5 28 of 28, Claude Code with ornith:9b 19 of 28, OpenCode with ornith:9b 25 of 28. Right: mean wall time per run on a log scale: 19 seconds for Haiku, 455 seconds for Claude Code with the local model, 227 seconds for OpenCode with the local model.](/diagrams/c15-local-harness.svg "Same local model, two harnesses, and Claude Code on Haiku 5.5 for reference. 14 bugs, 2 runs per bug per arm.")

With the model fixed, OpenCode resolved 25 of 28 runs and Claude Code 19, at half the mean time. Haiku 5.5 resolved all 28 in about 20 seconds each, at $0.005 a run at list price.

The gap between the harnesses could still be chance. Paired by task and repeat, OpenCode fixed 8 runs Claude Code missed and Claude Code fixed 2 that OpenCode missed; an exact McNemar test, which looks only at those disagreeing pairs, gives p = 0.11. The repeats differed too: 12 against 11 in the first, 13 against 8 in the second. Median times (161 and 194 seconds) are close; Claude Code's mean is high because 5 runs hit the time limit.

The logs show where the difference came from:

- Prompt size. OpenCode's first request was about 5,500 tokens with 10 tools; Claude Code's was about 16,500 tokens with 12 tools. Claude Code started with a quarter of the 65,536-token window gone.
- Output. Claude Code asked the model for adaptive thinking at `effort: high`; OpenCode sent no thinking settings. The model wrote 11,596 output tokens per run under Claude Code against 6,381 under OpenCode, and 5 Claude Code runs hit the 16,384-token cap in one turn.
- Compaction, which replaces older conversation with a summary when the window fills. Claude Code compacted in 14 of 28 runs, OpenCode in none. Twice the model returned an empty summary and Claude Code ended with "Prompt is too long · automatic compaction failed: summarization produced empty response", reported as a success with no edit made.

OpenCode's 3 failures: a fix that broke two existing tests, which the model explained away (the failing test "was testing the buggy truncation behavior"); a partial fix; and a run that filled the window without compacting and stopped with "Response still truncated after two output token limit continuations". Claude Code's 9: 5 timeouts, the 2 failed compactions and 2 wrong fixes.

The transcripts showed two more things. In 4 Claude Code runs the model went looking for the repository in the lab's shared `/tmp` folder instead of its working folder. Claude Code's sandbox allows reads outside the project by default; in one run the model found an older copy of the same task, kept reading it and timed out (it counts as a failure; without it Claude Code scores 19 of 27). OpenCode inside bwrap could see only its own repository. And in one run Claude Code committed its fix with `git commit` unasked.

Every credential check passed. All 1,420 requests the proxy logged from the two harnesses, pilots included, carried only the dummy token; Claude Code reported `apiKeySource: none`, and OpenCode's resolved config listed only `ollama`. Claude Code's 16 calls to the token-counting endpoint all got HTTP 404 from Ollama, which doesn't support it, and the runs carried on.

What this doesn't show: 14 small single-file bugs, one 9B model at 4 bits, one laptop, two runs per task. Claude Code was built for Claude models and OpenCode ran untuned defaults; another local model, a larger window or harder tasks could change the order. The local arms kept the GPU busy for 5.3 hours at about 50 W.

## When to use it and when not

Use OpenCode when:

- You need models Claude Code doesn't drive: a provider your company already pays, an open-weight model on your own hardware, or code that must not leave the machine. In the demo, nothing left the laptop.
- You want one agent server behind several front ends, or an agent inside your own TypeScript program.
- Your repository already has AGENTS.md and `.claude/skills` and your team uses several agents: OpenCode reads both.

Prefer Claude Code when:

- You use Claude models anyway, especially on a subscription: Anthropic's terms are written for Claude Code, and an API key is the documented route for anything else.
- You want safe defaults: Claude Code asks before edits and commands and can sandbox shell commands; OpenCode allows both and leaves isolation to you.
- You want language-server feedback after edits, or hooks declared as config.

For a local model on a laptop, in either harness: use it for code that can't leave the machine. It fixed most of these small bugs, but each run took minutes where Haiku took seconds. OpenCode's lighter prompt suited the small model better than Claude Code's, which needed two settings changed before it ran properly.

## Setup checklist

Checked against the OpenCode 2 docs (December 2026; the demo ran 2.2.5), the Ollama docs, and the Claude Code docs for 2.1.346.

1. Install OpenCode, and use `--standalone` in scripts so a run never attaches to a shared server configured by someone else:

   ```bash
   curl -fsSL https://opencode.ai/v2/install | bash
   opencode --version
   opencode run --standalone --format json "Summarize this repository"
   ```

2. Tighten the defaults before pointing it at a real repository. The last matching rule wins; this asks before any shell command, web fetch or access outside the project, and allows the test runner. Put it in `opencode.json`:

   ```json
   {
     "$schema": "https://opencode.ai/config.json",
     "permissions": [
       { "action": "shell", "resource": "*", "effect": "ask" },
       { "action": "shell", "resource": "python -m pytest *", "effect": "allow" },
       { "action": "shell", "resource": "git status *", "effect": "allow" },
       { "action": "external_directory", "resource": "*", "effect": "ask" },
       { "action": "webfetch", "resource": "*", "effect": "ask" }
     ]
   }
   ```

3. Give it an OS boundary yourself: a dev container, a VM, or a bwrap wrapper like the lab's (no network, `/home` hidden, only the repository writable). Use `opencode run --auto`, which approves everything not denied, only inside such a boundary.

4. Serve a local model with a big enough window. Ollama's docs say coding agents need "at least 64000 tokens"; on an 8 GB card a 4-bit KV cache kept the whole 9B model on the GPU:

   ```bash
   OLLAMA_CONTEXT_LENGTH=65536 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q4_0 ollama serve
   ollama pull ornith:9b
   opencode run --model ollama/ornith:9b "Fix the failing test in tests/test_dates.py"
   ```

5. Pin the providers OpenCode may use, so a stray login can't be picked up. Policies "never prompt, and only ever tighten":

   ```json
   {
     "policies": [
       { "action": "provider.use", "resource": "*", "effect": "deny" },
       { "action": "provider.use", "resource": "ollama", "effect": "allow" }
     ]
   }
   ```

6. Share one AGENTS.md at the repository root between both tools. To keep `~/.claude/CLAUDE.md` out of OpenCode, create `~/.config/opencode/AGENTS.md` or set `OPENCODE_DISABLE_CLAUDE_CODE_PROMPT=1`.

7. To try Claude Code on a local model (unsupported by Anthropic; see the [LLM gateway](https://code.claude.com/docs/en/llm-gateway) page), point it at Ollama's Anthropic-compatible API and give it the real window and a smaller output reserve:

   ```bash
   export ANTHROPIC_BASE_URL=http://127.0.0.1:11434
   export ANTHROPIC_AUTH_TOKEN=ollama            # any value; Ollama ignores it
   export CLAUDE_CODE_MAX_CONTEXT_TOKENS=65536   # the window Ollama serves
   export CLAUDE_CODE_MAX_OUTPUT_TOKENS=16384    # default is 32000 for unknown models
   export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1
   claude --model ornith:9b
   ```

   Per the [authentication docs](https://code.claude.com/docs/en/authentication), `ANTHROPIC_AUTH_TOKEN` takes precedence over an API key and over `/login`, so the dummy token is what gets sent. The lab also used an empty config folder with no login at all.

## In the real world

- OpenCode ships several releases a week (v2.4.6 on December 8, v2.5.0 and v2.5.1 on December 9); version 1.0.0 shipped on October 31, 2025.
- Ollama opened the Claude Code route in January 2026. Its [announcement](https://ollama.com/blog/claude) of January 16 says "Ollama v0.14.0 and later are now compatible with the Anthropic Messages API, making it possible to use tools like Claude Code with open-source models." Its [compatibility page](https://docs.ollama.com/api/anthropic-compatibility) lists what is missing, including token counting, `tool_choice` and prompt caching.
- Model makers now test small open models inside these harnesses. The [Ornith-1.0 post](https://deep-reinforce.com/ornith_1_0.html) reports 69.4 on SWE-bench Verified for the 9B model with the OpenHands harness, and 40.6 on Terminal-Bench 2.1 with "Claude Code 2.1.126", over 5 runs with a modified chat template and up to 131,072 new tokens. Those are the vendor's numbers, not reproduced here.
- Anthropic draws its support line at the gateway: the [LLM gateway page](https://code.claude.com/docs/en/llm-gateway) says Anthropic "doesn't support routing Claude Code to non-Claude models through any gateway". The route works, as the demo shows, but you are on your own when it breaks.

## Common misconceptions

- **"OpenCode is Claude Code with the logo filed off."** It is a separate code base with its own design: a shared server, rules that allow by default, plugins written as code, and no language servers in version 2.
- **"An open-source harness is safer because you can read it."** Reading the code doesn't sandbox it. OpenCode's Build agent may run any shell command and touch files outside the project without asking, and its docs describe no OS sandbox.
- **"You can use your Claude subscription in any tool you like."** Anthropic's terms say subscription sign-in is for "ordinary use of Claude Code and other native Anthropic applications", and OpenCode removed its Claude Pro/Max login in March 2026 after "legal requests". API keys are the documented route for other tools.
- **"A free local model makes the harness free."** Each local run took a median of about 3 minutes, against Haiku's 20 seconds at $0.005 a run. Five GPU-hours bought 44 fixes that Haiku would have made for under 30 cents. The local route pays off when code must not leave the machine.
- **"Pointing Claude Code at another model is a supported setup."** It works through `ANTHROPIC_BASE_URL`, but Anthropic doesn't support non-Claude models behind a gateway, and the defaults assume Claude. You have to set the real window yourself, and the 32,000-token output reserve for unknown models left so little of a 64K local window that Claude Code compacted at about 30K tokens.

## Key takeaways

- OpenCode and Claude Code share most concepts; the differences are in defaults, chiefly permissions and sandboxing, which you set yourself in OpenCode.
- One AGENTS.md at the repository root serves both tools. Watch for OpenCode reading your personal `~/.claude/CLAUDE.md`.
- Use an API key, not a Claude subscription login, to run Claude models in tools other than Claude Code and Anthropic's own apps.
- With the model fixed, the harness seemed to matter: the same 9B model resolved 25 of 28 runs in OpenCode and 19 of 28 in Claude Code (paired p = 0.11), where its first prompt was three times larger and it compacted in half the runs.
- A free local model costs time: minutes per bug against Haiku's seconds. Choose it for privacy, with a light harness and a window of at least 64K tokens.

## What's next

Fifteen parts have each measured one piece of driving a coding agent. Part 16 puts them together into a playbook: which model and effort level to pick, what the series' measured settings are worth combined, how to watch cost with OpenTelemetry, how teams roll Claude Code out, and a security checklist built from Parts 5, 8, 9, 10 and 11.

## Further reading

- [OpenCode docs](https://opencode.ai/docs/): version 2 guides to the CLI, agents, config, permissions, policies, MCP servers, plugins and providers.
- [OpenCode: Migrate from V1](https://opencode.ai/docs/migrate-v1/): what changed in version 2, including permission defaults and the end of LSP support.
- [OpenCode: Claude Agent](https://opencode.ai/docs/claude-agent/) and [PR #18186](https://github.com/anomalyco/opencode/pull/18186): the current Claude provider and the 2026 removal of the subscription login plugin.
- [Legal and compliance (Claude Code docs)](https://code.claude.com/docs/en/legal-and-compliance): the authentication and credential rules quoted above.
- [LLM gateway](https://code.claude.com/docs/en/llm-gateway) and [Model configuration](https://code.claude.com/docs/en/model-config#correct-the-window-for-a-gateway-or-custom-model-id) (Claude Code docs): how Claude Code talks to other endpoints, and the window variables the demo set.
- [Log in to your Claude account (Anthropic support)](https://support.claude.com/en/articles/13189465-log-in-to-your-claude-account): Anthropic's current wording on third-party tools.
- [Claude Code 101 (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-101): the Claude Code basics this part compares against.
- [Anthropic compatibility](https://docs.ollama.com/api/anthropic-compatibility) and [Context length](https://docs.ollama.com/context-length) (Ollama docs): what Ollama's Messages API supports, and the 64,000-token advice.
- [Ornith-1.0 (Deep Reinforce, 2026)](https://deep-reinforce.com/ornith_1_0.html): the demo's model and its reported benchmark setups.
