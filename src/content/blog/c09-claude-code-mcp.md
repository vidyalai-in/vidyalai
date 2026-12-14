---
title: "MCP in Claude Code: Servers, Scopes and Tool Search"
description: "How Claude Code connects to MCP servers: add commands, scopes, .mcp.json, tool search, permissions and managed control, measured with 15 toy servers."
slug: "claude-code-mcp"
category: "coding-agents"
tags: ["claude-code", "mcp", "tool-use", "agents", "cost"]
series: "claude-code"
seriesOrder: 9
pubDate: 2026-12-17
---

## TL;DR

MCP (the Model Context Protocol) servers give Claude Code tools for systems outside your repository, such as issue trackers, chat and databases. This part covers adding them (`claude mcp add`, scopes, `.mcp.json`), tool search, resources, prompts, permissions and managed control. With 15 toy servers and 93 tools written for this article, the first request of a Claude Haiku 5.5 session carried 24,446 tokens with tool search on (the default) and 56,537 with it off, about 17,000 of the gap being Claude Code's own tools, which the same switch loads. Haiku picked the right tool and arguments in 36 of 36 runs either way. That is a ceiling on 18 clearly mapped requests with toy servers lighter than real ones, and it doesn't prove tool choice never suffers. A 31-line tracker server let Haiku fix 4 of 4 bugs from an issue ID alone.

## Why it matters

Connect 15 MCP servers to Claude Code, turn tool search off, and the first request of every Claude Haiku 5.5 session in the demo below carried 56,537 tokens before any work began. With tool search on, it carried 24,446, only 1,730 more than with no servers at all.

Those tokens ride along on every request, in the context [Part 4](/blog/claude-code-context/) showed filling up. Real servers are heavier than toys: Anthropic's [post on advanced tool use](https://www.anthropic.com/engineering/advanced-tool-use) describes five servers whose 58 tools take "approximately 55K tokens before the conversation even starts."

[Agentic AI Part 6](/blog/model-context-protocol/) covered the protocol and measured tool choice on the raw Claude API. This part is about Claude Code as the client: the commands and files that connect a server, what Claude Code sends the model, and who may connect what.

## The intuition

Think of a hotel concierge. On the desk is a card listing every service in town by name; the brochures stay in a drawer. When a guest wants a ferry ticket, the concierge reads the card, pulls the ferry brochure and books the trip. Tool search is the card and the drawer: Claude sees every tool's name and loads the full definition of the one it needs. Turning it off spreads every brochure across the desk, every day, whether anyone asks or not.

The analogy breaks in two places. The card works only if names are descriptive: "Service 7" sends the concierge through every drawer. And each MCP server is a running program with your keys to the building, which matters more than any token count.

## Adding servers: transports, scopes and `.mcp.json`

### Three ways to connect

A stdio server is a local program that Claude Code starts as a child process and talks to over its standard input and output. An HTTP server is a remote endpoint; the docs call it "the recommended option for connecting to remote MCP servers" ([MCP docs](https://code.claude.com/docs/en/mcp)). The older SSE (server-sent events) transport is deprecated: since 2.1.265, `--transport http` tries HTTP first and falls back to SSE on its own. A fourth type, WebSocket (`"type": "ws"`), exists for servers that push events, and is configured only in JSON.

```bash
# Local stdio server: everything after -- is the command that starts it
claude mcp add --transport stdio tracker -- python issues_server.py ./issues

# Remote HTTP server, with a header
claude mcp add --transport http sentry https://mcp.sentry.dev/mcp
claude mcp add --transport http secure-api https://api.example.com/mcp --header "Authorization: Bearer $TOKEN"

# Any server from a JSON entry (the shape other MCP clients use)
claude mcp add-json gh-local '{"type":"stdio","command":"python","args":["toy_server.py","github"]}'

claude mcp list            # every server, with a health check
claude mcp get tracker     # one server: scope, status, command
claude mcp remove tracker
```

Without the `--`, Claude Code would parse the server's own flags as its own. Inside a session, `/mcp` shows each server's status and tool count, runs sign-in, and toggles servers off without deleting them. `claude mcp list` health-checks every server: in the lab a stdio server showed `✔ Connected`, an HTTP server at a reserved `.invalid` domain showed `✘ Failed to connect`, and a `.mcp.json` server showed `⏸ Pending approval` and wasn't started.

### Scopes: who gets the server

Every `claude mcp add` writes to a scope, `local` unless you pass `--scope` (`-s`):

| Scope | Loads in | Shared with the team | Stored in |
|---|---|---|---|
| `local` (default) | This project only | No | `~/.claude.json`, under the project's path |
| `project` | This project only | Yes, through version control | `.mcp.json` at the project root |
| `user` | All your projects | No | `~/.claude.json` |

When two scopes define the same name, local beats project beats user, then plugin servers (Part 10) and claude.ai connectors, and the winning entry is used whole. MCP's "local" scope lives in your home directory, not in `.claude/settings.local.json`.

`claude mcp add --scope project` wrote this file in the lab (paths shortened):

```json
{
  "mcpServers": {
    "tracker": {
      "type": "stdio",
      "command": "/path/to/venv/bin/python",
      "args": ["/path/to/issues_server.py", "/path/to/issues/humanize"],
      "env": {}
    }
  }
}
```

Paths like these break on a teammate's machine, so `command`, `args`, `env`, `url` and `headers` accept `${VAR}` and `${VAR:-default}`. An unset variable with no default stays unexpanded with a warning; in the lab, `claude mcp list` printed `Missing environment variables: C09_DIR` and showed the command as `${C09_PY} ${C09_DIR}/issues_server.py`, never the values. In a remote server's `url` and `headers`, credential variables such as `ANTHROPIC_API_KEY` and `NPM_TOKEN` always read as empty, so a repository's `.mcp.json` can't ship your credentials to a server it names.

## Tool search: what the model sees

Tool search is on by default. At session start Claude Code sends the model each MCP tool's name and each server's instructions (a short text saying what the server is for), and nothing more. A tool in this state is deferred: the model can see its name, but its definition stays out of the prompt until the model asks for it through a built-in tool called `ToolSearch` ([MCP docs](https://code.claude.com/docs/en/mcp#scale-with-mcp-tool-search)). Here is one call from the demo below, with 15 servers connected, for "Let our partners at Globex know in the shared channel 'Globex-Acme' that the API change ships on Friday.":

```text
tool_use     ToolSearch {"query": "select:mcp__teams__send_message,mcp__teams__list_channels"}
tool_result  [{"type": "tool_reference", "tool_name": "mcp__teams__send_message"},
              {"type": "tool_reference", "tool_name": "mcp__teams__list_channels"}]
tool_use     mcp__teams__send_message {"channel": "Globex-Acme", "text": "Hi Globex team, ..."}
```

![Flowchart. Servers listed in --mcp-config, .mcp.json or ~/.claude.json are started by Claude Code. A stdio server runs as you, outside the Bash sandbox. If tool search is on, the default, the model sees tool names only; it calls ToolSearch with select:name, and the full schema joins the context. If tool search is off, all schemas go out with every request. Either way, a tool call passes the permission rules and then reaches the server.](/diagrams/c09-mcp-flow.svg "How an MCP tool reaches the model in Claude Code 2.1.346.")

A `tool_reference` block is how the Claude API expands a deferred tool into its full definition, the mechanism [Agentic AI Part 6](/blog/model-context-protocol/) measured on the raw API. There the model saw no names and had to guess search words, which is how it once booked a Google Calendar event when the request needed Teams. In Claude Code it sees every `mcp__server__tool` name from the start and can pick by name with `select:`.

### The switch and its thresholds

The `ENABLE_TOOL_SEARCH` environment variable controls it, as of 2.1.346:

| Value | What happens |
|---|---|
| unset or `true` | Every MCP tool is deferred (the default) |
| `auto` | Tools load upfront while their definitions total under 10% of the context window; at 10% or more, tool search turns on |
| `auto:N` | The same with your own percentage, e.g. `auto:5` |
| `false` | Every MCP tool loads upfront |

It also works in a settings file's `env` block. `"alwaysLoad": true` on one server's entry keeps just its tools upfront, and a server author can mark single tools with `_meta["anthropic/alwaysLoad"]`. Tool search needs Sonnet 4, Opus 4, Haiku 4.5 or a later model. For server authors: instructions and upfront descriptions are cut at 4,096 characters, deferred descriptions at 16,384, and search matching reads only the first 4,096. Without tool search, Claude Code also stops telling the model when a server failed to connect.

### Not only MCP tools

The demo found something the MCP page doesn't spell out: `ENABLE_TOOL_SEARCH=false` also loads Claude Code's own deferred built-in tools upfront. [Part 4](/blog/claude-code-context/) found 15.2K tokens of "System tools (deferred)" in a bare session; with tool search off and no MCP server, `/context` showed that line gone and "System tools" grown from 8.8K to 26.3K.

## Resources, prompts, limits and control

### Resources and prompts

Resources are data a server exposes under a URI. In an interactive session you type `@` and pick one from the same menu as files (`@server:protocol://path`), and Claude Code attaches its content. In `claude -p` "a resource mention stays plain text", and the model fetches resources itself with the built-in `ListMcpResourcesTool` and `ReadMcpResourceTool`. Prompts become commands: `/mcp__server__prompt arg1 arg2` injects the server's prompt text into the conversation.

### Limits and timeouts

| Setting | Default | What it does |
|---|---|---|
| `MCP_TIMEOUT` | 30,000 ms | How long a server gets to start |
| `MCP_TOOL_TIMEOUT` | about 28 hours | Ceiling on one tool call; a server's own `"timeout"` field overrides it |
| `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT` | 30 min (stdio), 5 min (HTTP) | Fails a call that sends nothing for this long |
| `MAX_MCP_OUTPUT_TOKENS` | 25,000 | Largest tool result kept in the conversation |
| `MCP_SERVER_CONNECTION_BATCH_SIZE` | 3 | Stdio servers started in parallel |

A bigger result, or any text result over 50,000 characters, is saved to a file and the model gets the path instead, unless the tool declares a larger `anthropic/maxResultSizeChars` (up to 500,000).

### Remote servers and OAuth

Remote servers usually sign in with OAuth 2.0, where you log in through your browser and Claude Code gets a token instead of your password. Run `/mcp` and pick the server, or `claude mcp login <name>` from your shell. Claude Code stores and refreshes the tokens. A `claude -p` run can't run that flow, so sign in once interactively before using such a server headless.

### Permissions

To the permission system from [Part 5](/blog/claude-code-permissions/), an MCP tool is a tool like any other: `mcp__<server>__<tool>`, or `mcp__<server>__*` for a whole server. An allow rule may use a wildcard only after a literal server name, so `mcp__github__get_*` works and an allow rule of `mcp__*` approves nothing ([permissions docs](https://code.claude.com/docs/en/permissions#mcp)); as a deny rule, `mcp__*` removes every MCP tool. `acceptEdits` mode doesn't cover MCP tools, so a `-p` run without allow rules gets each call denied, the conversion Part 5 measured. A server author can force a prompt on every call with `_meta["anthropic/requiresUserInteraction"]: true`, which no rule or mode skips.

### Servers run outside the sandbox

The [sandboxing page](https://code.claude.com/docs/en/sandboxing) is blunt: "Command hooks and local MCP servers run outside the sandbox, with the same access you have." The sandbox wraps the shell commands Claude runs, not the programs Claude Code starts, and a stdio server inherits your shell environment unless you set `CLAUDE_CODE_MCP_ALLOWLIST_ENV=1`. Adding a server amounts to installing a program.

A project's `.mcp.json` needs your approval in an interactive session. Headless runs don't ask: "In `claude -p` runs, Agent SDK sessions, and cloud sessions ... Claude Code can't show that prompt: it loads project-scoped servers without asking." To keep a cloned repository's servers out of a script, pass `--strict-mcp-config` (only `--mcp-config` servers load), leave project settings out with `--setting-sources`, or list the server in `disabledMcpjsonServers`.

### Managed MCP

Administrators get three controls in managed settings ([managed MCP docs](https://code.claude.com/docs/en/managed-mcp)). A `managed-mcp.json` in a system path (`/etc/claude-code/` on Linux) takes exclusive control: only its servers load, even `--mcp-config` can't add more. `managedMcpServers` (2.1.259 or later) gives everyone extra HTTPS servers on top of their own. `allowedMcpServers` and `deniedMcpServers` filter what users configure by `serverUrl`, `serverCommand` or `serverName`, and `allowManagedMcpServersOnly: true` stops users widening the allowlist. The docs warn that a name match "is not a security control", since anyone can call a server `github`.

### Claude Code as a server, and two built-in ones

`claude mcp serve` turns Claude Code into a stdio server whose tools (Read, Edit, Bash and the rest) another MCP client can call; that client is then "responsible for implementing user confirmation for individual tool calls."

Two built-in servers reach further. [Claude in Chrome](https://code.claude.com/docs/en/chrome) (`claude --chrome`) drives your own browser through an extension, with your logins; it needs a direct Anthropic plan and a `/login` sign-in, and doesn't run under WSL. [Computer use](https://code.claude.com/docs/en/computer-use) is a built-in server named `computer-use`, off until you enable it in `/mcp`, and in the CLI needs macOS 14 or later. The docs rank them: an MCP server for the service if you have one, then Bash, then Chrome, and computer use, "the broadest and slowest", last. [Agentic AI Part 9](/blog/computer-use-agents/) measured what screenshots cost and how pixel and page-text agents fail.

## Try it

### Setup

Every run used Claude Code 2.1.346 headless (`claude -p --output-format stream-json`) through the series' lab runner on a subscription login, so dollar figures are the CLI's `total_cost_usd`: a list-price estimate, not a charge. The runner isolates each run from the machine owner's setup, turns the Bash sandbox on with no network, and passes `--strict-mcp-config`, so a run sees only the servers its `--mcp-config` file names. Each run's settings allowed `Bash` (still sandboxed) and `mcp__<server>__*` for every connected server. The model was `claude-haiku-5-5` at default effort, with `claude-sonnet-5-5` for checks.

The 15 toy stdio servers were written for this article by the AI writing agent with the official Python MCP SDK (`mcp` 2.3.0). They imitate GitHub, GitLab, Linear, Jira, Sentry, Slack, Teams, Gmail, Notion, Confluence, Google Drive, Postgres, Datadog, PagerDuty and Stripe: 93 tools, each call returning a placeholder that echoes its arguments, with deliberate near-duplicates such as five `search_issues` tools and three ways to send a message. At about 166 tokens per tool they are lighter than real servers; Anthropic's post puts GitHub's 35 tools at about 26,000 tokens, roughly 740 each.

### What servers cost before you type

A trivial prompt ("Reply with the single word OK.") in an empty repository, run twice per configuration, measured the one request each session sent. Repeats never differed by more than 17 tokens.

| Servers (tools) | Tool search on (default) | Tool search off | Extra with search off |
|---|---|---|---|
| 0 (0) | 22,716 | 39,684 | 16,968 |
| 1 (10) | 22,951 | 42,741 | 19,790 |
| 5 (37) | 23,454 | 47,702 | 24,248 |
| 15 (93) | 24,446 | 56,537 | 32,091 |

![Grouped bar chart of tokens in the first request for 0, 1, 5 and 15 MCP servers. With tool search on, the bars barely rise: 22.7K, 23.0K, 23.5K and 24.4K. With tool search off they start higher and climb: 39.7K, 42.7K, 47.7K and 56.5K.](/diagrams/c09-context-cost.svg "Tokens in the first request (input plus cache reads and writes), claude-haiku-5-5, Claude Code 2.1.346, mean of 2 runs per bar.")

With tool search on, 93 deferred tools and their servers' instructions added 1,730 tokens, about 19 per tool. With it off, they added 16,853, about 181 per tool. The 0-server row was unexpected: turning tool search off with no MCP server at all added 16,968 tokens, because Claude Code's own deferred tools loaded upfront.

`auto` behaved as documented, though not as its name suggests. The 15 servers' 15.4K of definitions sat under 10% of the window, so `auto` loaded everything: 58,041 tokens, 1,504 more than `false`, because the `ToolSearch` tool itself stayed in the list. With `auto:1`, five servers (6.9K) were deferred. Below its threshold, `auto` is tool search off plus one more tool.

On a warm cache the money hardly moves: about $0.002 per request either way. The first session after a change pays to write the prefix to the cache ($0.0079 against $0.0020 for the next). Runs with 15 stdio servers took 4.9 to 5.8 seconds end to end, runs with none 2.6 to 5.4.

### Does tool search change which tool gets picked?

The second test gave 22 requests to a small repository, `acme/shop`, written for this article. Its `CLAUDE.md` maps systems to jobs the way a team's would: engineering work in Linear, support escalations in Jira project SUP, nightly pipelines on the GitLab mirror. Eighteen requests need one specific tool ("Customer escalation SUP-881 was fixed by the last deploy. Move it to Resolved."). Four need none ("What is the message of the most recent commit in this repository?"), where a GitHub tool would be the wrong reach. A script graded each transcript: right means the target tool was called with the required values, such as `SUP-881` and `Resolved`.

| Arm | Runs | Right tool and arguments | Right on the first MCP call | Calls to a wrong server | Turns | Prompt tokens per run | List price per run |
|---|---|---|---|---|---|---|---|
| 15 servers, tool search on | 36 | 36 (90.4-100%) | 33 | 0 | 3.14 ± 0.12 | 78,576 | $0.0033 |
| 15 servers, tool search off | 36 | 36 (90.4-100%) | 35 | 0 | 2.11 ± 0.11 | 116,286 | $0.0033 |
| 1 server, tool search on | 18 | 17 (74.2-99.0%) | 17 | 0 | 2.94 ± 0.25 | 69,071 | $0.0029 |

Ranges are 95% Wilson intervals, a confidence interval for proportions that behaves well near 100%; turns are means with 95% intervals. Prompt tokens add up every request in the run.

Accuracy didn't separate the arms. No run called a tool on the wrong server, and all 16 no-tool runs answered from the repository without touching MCP. The first-call misses were Haiku looking before acting on the right server, fetching a charge before refunding it. The one-server miss was a refusal: Haiku judged `ch_3PqR9` too short for a Stripe charge ID and asked for the full one.

Tool search changed the shape of each run instead. All 36 of its searches were `select:` with exact tool names, never a keyword query: the model chose from the name list, and the search only fetched definitions. That cost one extra turn, about 480 tokens and 0.6 seconds per run, and saved 32,100 tokens on every request (25,070 against 57,170 on the first). Haiku 5.5 reads cached tokens at $0.01 per million, so both arms came to $0.0033 per run.

A harder version removed the map from `CLAUDE.md`, leaving only the servers' one-line instructions, and gave `claude-sonnet-5-5` the 13 requests that don't name their system, once with tool search on and once off. Sonnet was right on the first call in 13 of 13 both ways (77.2-100%). For "Comment on SHOP-412 that the fix is in PR #87" it loaded the comment tools of both Linear and Jira, then picked Linear, whose instructions say it tracks engineering work while Jira's name project SUP. List price: $0.058 per run on, $0.064 off.

### A small server for a real job

The third test built a tracker server that serves a project's issue reports by ID, so a prompt can say "Fix issue ISS-102" instead of pasting the report. Here is the whole server:

```python
"""tracker: an MCP server that serves a project's issue reports from a folder of Markdown files."""
import re, sys
from pathlib import Path
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

ISSUES = Path(sys.argv[1])  # one <ID>.md file per issue; its first line is the title
mcp = MCPServer("tracker", instructions="The project's issue tracker: bug reports by ID, e.g. ISS-101.")

@mcp.tool(structured_output=False)
def list_issues() -> str:
    """List open issues, one 'ID: title' per line."""
    return "\n".join(f"{p.stem}: {p.read_text().splitlines()[0]}" for p in sorted(ISSUES.glob("*.md")))

@mcp.tool(structured_output=False)
def get_issue(issue_id: str) -> str:
    """Return the full text of one issue by its ID, for example ISS-101."""
    if not re.fullmatch(r"ISS-\d+", issue_id) or not (ISSUES / f"{issue_id}.md").is_file():
        raise ToolError(f"No issue {issue_id}")  # the ID check also blocks paths like ../../x
    return (ISSUES / f"{issue_id}.md").read_text()

@mcp.resource("issue://{issue_id}")
def issue(issue_id: str) -> str:
    """One issue as Markdown."""
    return get_issue(issue_id)

@mcp.prompt()
def fix_issue(issue_id: str) -> str:
    """Fix one tracker issue."""
    return f"Read issue {issue_id} with get_issue, fix it in the library's source, and run the tests for the module you changed."

if __name__ == "__main__":
    mcp.run()
```

And the `--mcp-config` file a run passed (`.mcp.json` takes the same shape):

```json
{
  "mcpServers": {
    "tracker": {
      "type": "stdio",
      "command": "/path/to/venv/bin/python",
      "args": ["/path/to/issues_server.py", "/path/to/issues/humanize"]
    }
  }
}
```

Four bugs from the task set of [Agentic AI Part 8](/blog/coding-agents/) (humanize, marshmallow, parse, python-semver) were graded by their hidden tests. The reports sat under the lab's scratch folder in the home directory, which the lab's settings deny to sandboxed commands and the Read tool; the server, running outside the sandbox, read them without trouble. Haiku ran each bug once with "Fix issue ISS-102 from this project's issue tracker (the tracker MCP server has the report)" plus the usual instructions, and once with the report pasted in.

| Arm | Runs | Resolved | Turns (mean) | Prompt tokens per run | List price per run |
|---|---|---|---|---|---|
| Issue ID, report from the tracker | 4 | 4 | 8.75 | 226,064 | $0.0073 |
| Report pasted into the prompt | 4 | 4 | 7.75 | 188,751 | $0.0062 |

Four runs per arm is an anecdote: both arms resolved every bug, and fetching the report cost about one turn. In all four tracker runs Haiku's first action was `mcp__tracker__get_issue`, with no `ToolSearch` call before it; the docs don't say whether Claude Code defers a two-tool server, and `/context` listed its tools at 0 tokens.

Three Sonnet runs checked the rest. `/mcp__tracker__fix_issue ISS-102` alone worked as a command in `-p`: Sonnet fetched the report, fixed the bug and passed the hidden tests. An `@tracker:issue://ISS-102` mention stayed plain text, as documented, and Sonnet fetched the issue with `get_issue` instead. With `--strict-mcp-config` removed (and claude.ai connectors off via `ENABLE_CLAUDEAI_MCP_SERVERS=false`), a `.mcp.json` in the work directory connected with `"source": "project"` and answered a call with no approval step, as the docs say headless runs do.

### What this does and doesn't show

It shows what Claude Code 2.1.346 sends the model with and without tool search, to the token, and that on clearly mapped requests Haiku and Sonnet 5.5 picked the right tool either way. It doesn't show that tool search never costs accuracy: 18 tool requests, toy servers lighter and better named than many real ones, placeholder results, and scores at a ceiling. Agentic AI Part 6's failure mode, a model searching for the wrong thing before seeing its options, is mostly removed by the name list, as long as names say what the tool does.

## When to use it and when not

Connect a server when Claude needs a system it can't reach from the repository and no good command-line tool exists. Where a solid CLI does (`gh`, `psql`), Bash needs no definitions and runs inside the sandbox, though you must allow its network domains. Every MCP server runs outside the sandbox with your access, so add only servers you would trust as installed programs.

Leave tool search on. In the demo it cost one turn and about 480 tokens per run and saved about 32,000 tokens on every request, with no change in which tool was picked. Turn it off only when something forces you, such as a gateway that rejects its fields. For one or two tools needed on almost every turn, set `"alwaysLoad": true` on that server instead.

Write names for the name list. With tool search on, names and server instructions are all the model sees until it loads a tool, and every search in the demo picked by exact name. Call servers what they are (`jira`, not `tools2`), say in the instructions when to use them, and when servers overlap, put a short map in `CLAUDE.md` ([Part 3](/blog/claude-md-memory/)).

Choose the scope by who should get the server: project (`.mcp.json`, with `${VAR}`) for the team, local for anything with your credentials, user for your own tools everywhere. In scripts and CI, pass `--strict-mcp-config --mcp-config <file>` so a cloned repository can't add servers to an unattended run. And for a team-specific job, a 30-line server of your own is cheap; validate its inputs, as the tracker's ID check does, because it runs outside the sandbox.

## Setup checklist

A project `.mcp.json` that works on any teammate's machine (`CLAUDE_PROJECT_DIR` needs a default here, as the docs say):

```json
{
  "mcpServers": {
    "tracker": {
      "type": "stdio",
      "command": "python3",
      "args": ["${CLAUDE_PROJECT_DIR:-.}/tools/issues_server.py", "${CLAUDE_PROJECT_DIR:-.}/issues"],
      "timeout": 60000
    },
    "sentry": {
      "type": "http",
      "url": "https://mcp.sentry.dev/mcp"
    }
  }
}
```

Permission rules in `.claude/settings.json`, with tool search pinned on:

```json
{
  "permissions": {
    "allow": ["mcp__tracker__*", "mcp__github__get_*"],
    "deny": ["mcp__github__create_pull_request"]
  },
  "env": { "ENABLE_TOOL_SEARCH": "true" }
}
```

To reject one of a repository's `.mcp.json` servers for yourself, in `.claude/settings.local.json`:

```json
{ "disabledMcpjsonServers": ["sentry"] }
```

Commands to add, inspect and sign in:

```bash
claude mcp add --scope project --transport stdio tracker -- python3 tools/issues_server.py issues
claude mcp add --transport http sentry https://mcp.sentry.dev/mcp
claude mcp list
claude mcp login sentry          # OAuth from the shell; /mcp does the same in a session
claude mcp reset-project-choices # forget your .mcp.json approvals for this project
```

A headless run that loads only the servers you name:

```bash
claude -p "Fix issue ISS-102 from the tracker" \
  --strict-mcp-config --mcp-config ./ci-mcp.json \
  --allowedTools "mcp__tracker__*" "Edit" "Bash(python -m pytest *)"
```

Useful variables: `MCP_TIMEOUT=10000` (startup, in ms), `MAX_MCP_OUTPUT_TOKENS=50000`, `CLAUDE_CODE_MCP_ALLOWLIST_ENV=1` (stdio servers don't inherit your shell environment).

For administrators, an allowlist in managed settings that users can't widen:

```json
{
  "allowedMcpServers": [
    { "serverUrl": "https://mcp.sentry.dev/*" },
    { "serverCommand": ["python3", "/usr/local/bin/approved-server.py"] }
  ],
  "deniedMcpServers": [{ "serverUrl": "https://*.untrusted.example.com/*" }],
  "allowManagedMcpServersOnly": true
}
```

And two lines for `CLAUDE.md` when servers overlap:

```markdown
- Engineering work: Linear, team SHOP. Customer support escalations: Jira, project SUP.
- CI on pull requests: GitHub Actions (`ci.yml`). Nightly integration pipelines: the GitLab mirror.
```

To reproduce the demos, sign in with your own account (`claude`, then `/login`) or use your own API key, which is billed. The toy servers, task sets and runner are in [the lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code).

## In the real world

- Anthropic's [advanced tool use post](https://www.anthropic.com/engineering/advanced-tool-use) (November 24, 2025) puts GitHub's 35 tools at about 26,000 tokens and Slack's 11 at about 21,000, and says Anthropic has "seen tool definitions consume 134K tokens before optimization." On Anthropic's internal MCP evaluations, "Opus 4 improved from 49% to 74%, and Opus 4.5 improved from 79.5% to 88.1% with Tool Search Tool enabled": Anthropic's figures, older models, raw API.
- The MCP project's [client best practices](https://modelcontextprotocol.io/docs/2026-07-28/develop/clients/client-best-practices) suggest on-demand discovery past a threshold "as a percentage of the context window. For example, 1%-5%." Claude Code defers by default; its opt-in `auto` uses 10%.
- With tools deferred, Claude Code "keeps the tool list from the conversation's first request for the whole conversation, so a server connecting or disconnecting mid-session doesn't disturb anything already cached" ([prompt caching](https://code.claude.com/docs/en/prompt-caching)). With tool search off, a server connecting mid-session breaks the cache, as [Part 4](/blog/claude-code-context/) listed.
- On the raw API, [Agentic AI Part 6](/blog/model-context-protocol/) found Haiku 5.5 right on 157 of 158 requests with 486 tools loaded (55,743 prompt tokens), and on 98.7% with tool search: the same ceiling as here.

## Common misconceptions

- **"Tool search makes Claude pick the wrong tool."** Not here: Haiku 5.5 was right in 36 of 36 runs either way, and Sonnet 5.5 in 13 of 13 either way without a system map. The model sees every name and picked by name.
- **"Turning tool search off only adds MCP definitions."** With no server connected, `ENABLE_TOOL_SEARCH=false` still added 16,968 tokens: Claude Code's own deferred tools.
- **"`auto` is the safe middle setting."** With 93 tools, 15.4K of definitions, `auto` stayed under its 10% threshold and loaded everything: 58,041 tokens, more than `false`.
- **"The sandbox contains my MCP servers."** Local servers "run outside the sandbox, with the same access you have"; the tracker served files sandboxed commands couldn't read.
- **"A repository's `.mcp.json` always asks first."** Only interactively. In the lab, a `-p` run connected one with no approval step; `--strict-mcp-config` keeps them out.
- **"Fewer prompt tokens means a cheaper run."** On a warm cache, Haiku runs cost $0.0033 either way, since cached tokens cost a tenth of the input price. What you save is context space and the first, uncached request.

## Key takeaways

- An MCP server is a program Claude Code starts or connects to. Add it with `claude mcp add`, pick a scope by who should get it, and share team servers in `.mcp.json` with `${VAR}` for anything machine-specific.
- Tool search is on by default: the model sees names and loads definitions when it needs them. With 15 servers it kept the first request at 24,446 tokens instead of 56,537.
- Switching it off also loads about 17,000 tokens of Claude Code's own tools, and `auto` loaded all 93 toy tools because they stayed under its threshold.
- On 18 clearly mapped requests, tool search changed turns and tokens, not which tool was picked. The model picks from names and server instructions, so write them well.
- Local servers run outside the sandbox with your access, and headless runs load a repository's `.mcp.json` without asking. Trust every server you add, and pin headless runs with `--strict-mcp-config`.

## What's next

The tracker is one file and one JSON entry, and sharing it means asking every teammate to copy both. Part 10 packages it properly: a plugin that bundles skills, subagents, hooks and MCP servers into one installable unit from a marketplace, what installing one lets it run, and what each costs in startup context.

## Further reading

- [Connect Claude Code to tools via MCP (Claude Code docs)](https://code.claude.com/docs/en/mcp): the reference for `claude mcp`, scopes, `.mcp.json`, tool search, output limits, resources, prompts and OAuth.
- [Connect to MCP servers (Claude Code docs)](https://code.claude.com/docs/en/mcp-quickstart): a step-by-step first server.
- [Control MCP server access for your organization (Claude Code docs)](https://code.claude.com/docs/en/managed-mcp): `managed-mcp.json`, `managedMcpServers`, allowlists and denylists.
- [Configure permissions (Claude Code docs)](https://code.claude.com/docs/en/permissions#mcp): rule syntax for MCP tools.
- [Bash sandboxing reference (Claude Code docs)](https://code.claude.com/docs/en/sandbox-reference#what-runs-outside-the-sandbox): what runs outside the sandbox, MCP servers included.
- [Environment variables (Claude Code docs)](https://code.claude.com/docs/en/env-vars): `ENABLE_TOOL_SEARCH`, `MCP_TIMEOUT`, `MAX_MCP_OUTPUT_TOKENS` and the rest.
- [Use Claude Code with Chrome](https://code.claude.com/docs/en/chrome) and [Let Claude use your computer from the CLI](https://code.claude.com/docs/en/computer-use) (Claude Code docs): the two built-in servers.
- [Tool search tool (Claude API docs)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool): the API feature underneath Claude Code's tool search.
- [Introducing advanced tool use (Anthropic Engineering, 2025)](https://www.anthropic.com/engineering/advanced-tool-use): why tool search exists, with Anthropic's token and accuracy numbers.
- [Introduction to Model Context Protocol (Anthropic Academy)](https://anthropic.skilljar.com/introduction-to-model-context-protocol): building servers and clients with tools, resources and prompts in Python.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): the course's MCP lessons show servers in a real Claude Code workflow.
- [MCP client best practices (modelcontextprotocol.io)](https://modelcontextprotocol.io/docs/2026-07-28/develop/clients/client-best-practices): progressive discovery and thresholds from the protocol's maintainers.
