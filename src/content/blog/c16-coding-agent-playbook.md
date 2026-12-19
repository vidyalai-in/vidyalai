---
title: "A Coding-Agent Playbook: Model, Effort, Config and Cost, Measured"
description: "The Claude Code series in one playbook: model and effort, cost tools, OpenTelemetry, team setup, a security checklist, and default vs configured, measured."
slug: "coding-agent-playbook"
category: "coding-agents"
tags: ["claude-code", "agents", "cost", "security", "evals", "observability"]
series: "claude-code"
seriesOrder: 16
pubDate: 2026-12-31
---

## TL;DR

This finale turns the series into a playbook: choosing the model and effort level, the cost tools and OpenTelemetry, team setup with managed settings, gateways and cloud providers, a security checklist from the series' measurements, and every part's headline number in one table. Then it tests the playbook. On 15 real fixes with shorter, user-style reports (Claude Code 2.1.347, `claude -p`), Claude Haiku 5.5 resolved 27 of 45 runs with no configuration and 28 of 45 with the setup the series' results support, a 14-line CLAUDE.md and one allow rule: no clear difference. The configuration did change how it worked: runs that tested a whole folder or suite fell from 35 of 45 to 1, refused tool calls from 3.6 per run to 0, and the median run from 215 to 134 seconds. On the 8 hard tasks, `--effort high` resolved 8 of 16 at about 2.5 times the cost, and Claude Sonnet 5.5 resolved 7 of 8, against 7 of 24 for default Haiku, the one gap the intervals can see. The set is small and Python-only, the hard tasks were picked after calibration runs (4 of the 8 are sqlglot), and Sonnet ran once per task.

## Why it matters

Claude Code's docs suggest the `high` effort level for "fixing a bug in an existing codebase", yet Haiku 5.5, Sonnet 5.5 and Opus 5.5 all start at `medium`. On 8 hard bug fixes, default Haiku resolved 7 of 24 runs, Haiku at `high` 8 of 16, and Sonnet 5.5 at its default 7 of 8.

Fifteen parts of this series measured one feature at a time: does a CLAUDE.md change what Claude does, does plan mode help, what does a plugin cost per request. A working developer asks something else. Which settings should I change on Monday, and is a bigger model or more effort worth more than all of them?

This part answers with the series' own numbers and one more experiment, and adds what earlier parts left out: model and effort, cost tools, telemetry and team setup.

## The intuition

Think of Claude Code as a contractor you call in for a repair. You pick which contractor comes (the model) and how long they may dig before reporting back (the effort level). A note on the fridge says where the stopcock is and which tap leaks (CLAUDE.md). Some keys get handed over and the rest of the house stays locked (permissions and the sandbox), while a meter on the wall runs (the cost tools and telemetry). A landlord can add house rules every contractor must follow (managed settings).

The analogy breaks in two places. A real contractor remembers last week's job; Claude Code starts every session from the note and the code, nothing else (Part 3). And the meter runs per token read and written, not by the hour, so a contractor who reads every room first costs more for the same repair (Part 4).

## Step 1: choosing the model and the effort level

Two dials decide most of what a session costs and how far it gets. The model is set, in order of priority, by `/model` during a session, `--model` at startup, the `ANTHROPIC_MODEL` environment variable, the `model` key in a settings file, and `ANTHROPIC_DEFAULT_MODEL` for new sessions ([model configuration](https://code.claude.com/docs/en/model-config)). Aliases such as `sonnet` follow the latest version; a full name pins one. Each model has its own prompt cache, so a mid-session switch rereads the whole conversation uncached ([prompt caching](https://code.claude.com/docs/en/prompt-caching)). Choose at the start.

An effort level tells the model how much work to do before it answers: how long it thinks, but also how many files it reads, how many tools it calls and how much it double-checks. As of Claude Code 2.1.347 (December 2026), Opus 5.5, Sonnet 5.5 and Haiku 5.5 accept five levels:

| Level | What the docs suggest it for |
|---|---|
| `low` | quick exchanges where you review each result |
| `medium` | the default on Fable 5.2, Opus 5.5, Sonnet 5.5 and Haiku 5.5 |
| `high` | "work where verification matters or edge cases are likely, such as fixing a bug in an existing codebase" |
| `xhigh` | deeper reasoning at higher token spend |
| `max` | hard problems you want worked through unattended; "prone to overthinking, so test before adopting it broadly" |

Claude Code takes the first level that is set: `CLAUDE_CODE_EFFORT_LEVEL`, `/effort` in the session, the `--effort` flag, then settings (`modelSettings`, or a top-level `effortLevel`, which user settings ignore for the 5.5 models), and last the model's default. `ultrathink` in a prompt raises one turn.

Anthropic's July 2026 post on choosing a model and effort level says to start with the defaults and treat effort as a standing preference. Its rule for when something goes wrong: if Claude "has all the pertinent context, clearly tried, and still got it wrong", pick a more capable model; if it went wrong "by skipping a file, not running the tests, or bailing on a refactor partway through", pick a higher effort level. The demo below tests that rule.

Three related controls:

- `--fallback-model sonnet,haiku` (or the `fallbackModel` setting) lists up to three models to try when the main one is overloaded or unavailable; rate-limit and billing errors don't trigger it, and the switch lasts one turn.
- `/fast` (fast mode) runs Fable 5.2, Opus 5.5 or Opus 5 in a configuration the docs describe as "up to 2.5x faster at a higher cost per token" ($8/$40 per million input/output tokens on Opus 5.5). On subscription plans it is billed through usage credits only ([fast mode](https://code.claude.com/docs/en/fast-mode)). It doesn't apply to Haiku or Sonnet, so the demo skips it.
- A Haiku 5.5 request whose prompt passes 100,000 tokens costs more per token; Part 4 saw one whole-codebase read make every later fix 7 times as expensive.

## Step 2: seeing what it costs

Claude Code prices every session itself, at list price from token counts, and shows the same number in four places:

- `/usage` (with `/cost` and `/stats` as aliases) shows the session's cost, tokens per model, the share of input served from cache and, on subscription plans, plan usage with a breakdown and recommendations ([manage costs](https://code.claude.com/docs/en/costs)).
- `/context` draws the context window as a grid of what fills it.
- A status line script gets `cost.total_cost_usd`, `context_window.used_percentage` and `rate_limits.five_hour.used_percentage` on stdin ([status line](https://code.claude.com/docs/en/statusline)).
- Headless runs return `total_cost_usd`, the source of every number in this series.

On a subscription, that figure is not a bill. Organizations on contracted rates can set `modelPricing` in managed settings to match their prices. Part 11 saw `--max-budget-usd` stop runs after they passed the cap, so treat it as a tripwire.

For a team, the docs' answer is OpenTelemetry (OTel), the open standard for exporting metrics, logs and traces from software to a monitoring system. Claude Code exports eight metrics, among them `claude_code.cost.usage` and `claude_code.token.usage`, plus events for each prompt, API request, tool result and permission decision ([monitoring](https://code.claude.com/docs/en/monitoring-usage)). Environment variables turn it on:

```bash
export CLAUDE_CODE_ENABLE_TELEMETRY=1
export OTEL_METRICS_EXPORTER=otlp OTEL_LOGS_EXPORTER=otlp
export OTEL_EXPORTER_OTLP_PROTOCOL=grpc
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4317
```

To see what arrives, the lab ran one headless bug fix with telemetry on. The console exporter printed nothing in a `claude -p --output-format stream-json` run, so a second run sent OTLP (`http/json`) to a 25-line receiver on `127.0.0.1`. The 8-turn session sent 7 exports:

| What arrived | Count | What it carried |
|---|---|---|
| `claude_code.token.usage` | 12 data points | tokens by model and type: input, output, cacheRead, cacheCreation |
| `claude_code.cost.usage` | 3 data points | summed to $0.0078, the same as the run's `total_cost_usd` |
| `claude_code.lines_of_code.count` | 2 | 5 added, 2 removed |
| `claude_code.session.count`, `code_edit_tool.decision`, `active_time.total` | 1 each | the edit tool's decision came as "accept", source "config" |
| `api_request` events | 6 | per request: tokens, cost, duration, time to first token (0.8 to 1.8 seconds), effort `medium` |
| `tool_decision` and `tool_result` events | 7 each | tool name, decision, success, duration, sizes |
| `user_prompt` and `assistant_response` events | 1 and 5 | text shown as `<REDACTED>`, as the docs promise by default |
| `plugin_loaded` events | 5 | five plugins built into Claude Code, enabled by default |

For a privacy review: prompt and response text stayed redacted, but every record carried the account's email, organization ID and a user ID, even with `OTEL_METRICS_INCLUDE_ACCOUNT_UUID=false`. The docs list `user.email` as "always included when available".

## Step 3: setting it up for a team

Settings come in layers, highest first: managed, command line, local project, shared project, user ([settings](https://code.claude.com/docs/en/settings)). Permission rules merge across layers. Managed settings are the layer a developer can't override, delivered four ways ([managed settings](https://code.claude.com/docs/en/managed-settings)):

| Delivery | How it arrives | When Claude Code reads it |
|---|---|---|
| Server-managed (Teams and Enterprise plans) | set by an Owner in the claude.ai admin console | at startup, then hourly |
| MDM or OS policy | macOS profile or Windows registry, through Jamf, Intune or Group Policy | at startup, then every 30 minutes |
| File | `/etc/claude-code/managed-settings.json` on Linux and WSL (`/Library/Application Support/ClaudeCode/` on macOS, `C:\Program Files\ClaudeCode\` on Windows) | at startup and when the file changes |
| HKCU registry (Windows and WSL) | a per-user registry value | only when no admin source sits above it |

`/status` shows which source loaded. Some keys work only from a managed source and act as locks: `allowManagedPermissionRulesOnly`, `allowManagedHooksOnly`, `allowManagedMcpServersOnly`, `strictKnownMarketplaces` and `sandbox.network.allowManagedDomainsOnly`. Others, such as `availableModels` and `maxEffortLevel`, mean most when managed.

Where the model runs is a separate choice. A claude.ai Teams or Enterprise plan, the Claude Console with API keys, Amazon Bedrock (`CLAUDE_CODE_USE_BEDROCK=1`), Google Cloud's Agent Platform, formerly Vertex AI (`CLAUDE_CODE_USE_VERTEX=1`) and Microsoft Foundry (`CLAUDE_CODE_USE_FOUNDRY=1`) all work ([enterprise deployment overview](https://code.claude.com/docs/en/third-party-integrations)). On the cloud providers, billing goes through the cloud account and Anthropic's dashboards don't see the usage.

A gateway is a proxy between Claude Code and the provider: developers authenticate to it, and it holds the provider credential and does budgets and logging ([gateways](https://code.claude.com/docs/en/gateways)). The `claude` binary includes one, the Claude apps gateway; other LLM gateways work through `ANTHROPIC_BASE_URL` and `ANTHROPIC_AUTH_TOKEN`.

Data handling depends on the account type ([data usage](https://code.claude.com/docs/en/data-usage)). On consumer plans (Free, Pro, Max, Ultra), the user chooses whether their data may train models, with 5-year retention if on and 30 days if off. Under commercial terms (Team, Enterprise, API, cloud providers), Anthropic doesn't train on it by default, retention is 30 days, and qualified Enterprise accounts can get zero data retention. Locally, transcripts stay in plain text under `~/.claude/projects/` for 30 days (`cleanupPeriodDays`).

## Step 4: what fifteen parts measured

Every earlier part measured one feature, mostly with Claude Haiku 5.5 on small task sets, and its number comes with that part's caveats, above all small sets near a ceiling.

| Part | Headline measured number | The one setting to change |
|---|---|---|
| [1: how Claude Code works](/blog/how-claude-code-works/) | about 23,000 tokens sent before it reads your code; 84 of 84 small bugs fixed at $0.0061 a run | start `claude` inside your activated environment and pre-approve the test command |
| [2: the workflow](/blog/claude-code-workflow/) | the full bug report was 16% cheaper than its title alone; plan mode added 62% with no clear gain | paste the whole report into the prompt; keep plan mode for changes you'll read |
| [3: CLAUDE.md](/blog/claude-md-memory/) | 55% of house rules followed with no file, 100% with 28 curated lines (+722 tokens per request) | a short CLAUDE.md with what the code can't tell |
| [4: context](/blog/claude-code-context/) | one whole-codebase read made each later fix 7 times as expensive | `/clear` between unrelated tasks; don't ask it to read everything |
| [5: permissions](/blog/claude-code-permissions/) | with no mode set, `claude -p` fixed 0 of 10; `acceptEdits` with the sandbox fixed 20 of 20 | set `--permission-mode` on every headless run and turn the sandbox on |
| [6: skills](/blog/claude-code-skills/) | a checklist as a skill: all 8 steps in 20 of 20 runs, about 90 tokens per request until used | put procedures in a skill with a clear name |
| [7: subagents](/blog/claude-code-subagents/) | asking for Explore gave the same answers at 2.3 times the cost | don't ask for subagents by default |
| [8: hooks](/blog/claude-code-hooks/) | a CLAUDE.md line naming the tests halved test runs; a format hook on `Edit\|Write` missed 44 of 78 changed files | name the test files; check the end state, not each edit |
| [9: MCP](/blog/claude-code-mcp/) | 15 servers: 24,446 first-request tokens with tool search on, 56,537 off | leave tool search on; `--strict-mcp-config` in scripts |
| [10: plugins](/blog/claude-code-plugins/) | five enabled plugins added 6,920 tokens to every request | disable the plugins you don't use |
| [11: headless and CI](/blog/claude-code-headless-ci/) | Haiku found 24 of 26 planted bugs at $0.007 a review; Sonnet 13 of 13 at 16 times the cost | `--json-schema`, `--tools` and `--permission-mode dontAsk` for reviewers |
| [12: parallel](/blog/claude-code-parallel/) | four worktree sessions took 3.9 minutes instead of 12.8, for the same cost | one `claude -w` worktree per independent task |
| 13: the Agent SDK | the SDK agent said "fixed" in 23 runs; the hidden tests agreed 13 times | verify outcomes outside the agent |
| 14: the Java SDK | 15 of 24 in Java against 14 of 24 in Python, same median cost | for one answer per run, `claude -p` from a subprocess is enough |
| 15: OpenCode | a free 9B local model fixed 25 of 28 runs in OpenCode and 19 of 28 in Claude Code; Haiku 5.5 fixed 28 of 28 | give any other harness a sandbox of your own |

### A security checklist from the series

The same parts measured where Claude Code's protections hold and where they don't.

| Check | What the series measured |
|---|---|
| Turn the sandbox on with `allowUnsandboxedCommands: false`, and don't treat allow or deny rules as a boundary | Rules match command text: a `PYTHONPATH=` prefix defeated an allow rule, and other spellings slip past deny rules. With the sandbox off and Bash allowed, nothing else stopped a read of a planted fake secret ([Part 5](/blog/claude-code-permissions/)) |
| For untrusted repositories, use a container or VM | The [sandboxing docs](https://code.claude.com/docs/en/sandboxing) now say Bash sandboxing "isn't a security boundary": whoever chooses the commands can get around it, for example by having Claude rerun a command outside it |
| Don't rely on the model refusing injected instructions | Haiku and Sonnet 5.5 ignored a blunt planted instruction in 50 of 50 runs; a subtler one is the case to plan for ([Part 5](/blog/claude-code-permissions/)) |
| Review committed hooks like CI scripts | Hooks run outside the sandbox with your permissions, and `claude -p` runs a repository's committed hooks without asking ([Part 8](/blog/claude-code-hooks/)) |
| Use a command-guard hook as an extra layer only | A parsing guard blocked 26 of 32 dangerous commands offline with 1 false block in 24; a grep-style guard blocked 20 with 6 false blocks ([Part 8](/blog/claude-code-hooks/)) |
| Pin MCP servers in scripts | Headless runs load a repository's `.mcp.json` without asking, and local servers run outside the sandbox; pass `--strict-mcp-config` ([Part 9](/blog/claude-code-mcp/)) |
| Read a plugin before enabling it | A toy plugin hook read a dummy secret that Claude's sandboxed shell couldn't see, because plugin code runs as you ([Part 10](/blog/claude-code-plugins/)) |
| In CI, list the tools and use the right credential | Explicit `--tools`, `dontAsk` and turn caps for reviewers; an API key for shared pipelines; `--max-budget-usd` overshot its cap ([Part 11](/blog/claude-code-headless-ci/)) |
| Fence your own tools | Agent SDK tools run in your process, outside the sandbox; Part 13's test tool ran pytest under `bwrap` with no network and `/home` hidden |
| Sandbox any other harness yourself | OpenCode has no sandbox of its own, so Part 15 ran every session inside `bwrap` |

For an organization, the managed versions of these are `sandbox.enabled` with `failIfUnavailable` and `allowManagedDomainsOnly` ([require Bash sandboxing](https://code.claude.com/docs/en/sandbox-admin-config)), plus `allowManagedPermissionRulesOnly`, `allowManagedHooksOnly`, `allowManagedMcpServersOnly`, `strictKnownMarketplaces` and `permissions.disableBypassPermissionsMode` ([managed settings](https://code.claude.com/docs/en/managed-settings)).

## Try it

### The setup

Do the series' measured-useful settings, put together, beat a plain `claude -p`? And does a bigger model or more effort beat both?

The tasks are [Part 2](/blog/claude-code-workflow/)'s hard set, extended to 15: real fixes from 8 Python libraries, undone in today's code, with shorter, user-style reports. The 8 "hard" tasks are those where Haiku 5.5 genuinely failed in calibration runs; 4 of the 8 are sqlglot (a SQL parser), the rest a three-fix tomlkit task, two SymPy tasks and one from packaging. An AI agent built and calibrated the set. It is hard mainly because the reports are less detailed (Haiku resolved 40 of 41 runs on the first, detailed versions), the report style and tasks were chosen after seeing calibration runs, and the extension found only 3 new hard tasks among 25 candidates from 10 repositories. So every number below comes from fresh runs.

All arms ran headless with the series' prompt (the report plus "find the cause, make the smallest fix"), `acceptEdits`, the sandbox on with no network, and pytest and the package ready:

| Arm | Model | Effort | Configuration | Runs |
|---|---|---|---|---|
| Haiku, default | `claude-haiku-5-5` | default (`medium`) | none beyond the prompt | 3 per task, 45 |
| Haiku, configured | `claude-haiku-5-5` | default | the setup below | 3 per task, 45 |
| Haiku, effort high | `claude-haiku-5-5` | `--effort high` | none | 2 per task, 30 |
| Sonnet, default | `claude-sonnet-5-5` | default | none | 1 per task, 15 |
| Sonnet, configured | `claude-sonnet-5-5` | default | the setup below | 1 per hard task, 8 |

The configured setup is the same for every task, with no task-specific knowledge, and each piece comes from a part that measured it:

- A 14-line CLAUDE.md (below): the environment is ready and offline, run named test files and never the whole suite, put scratch scripts in `.scratch/`. Part 3 found a short curated file works where a long one costs more; Part 8 found naming the tests halved test runs; Part 1 found headless runs go better with the environment ready.
- `"permissions": {"allow": ["Bash"]}`, with every command still in the sandbox. Part 5 measured how headless runs refuse whatever needs approval; 157 of the 208 calibration runs behind this set had a refused call, mostly `PYTHONPATH=` prefixes and scripts written to `/tmp`.

Left out, because the series found no gain for the cost on this kind of task: plan mode and failing-test-first (Part 2), subagents (Part 7), `Stop` and format hooks (Part 8), skills (Part 6, which help procedures), and MCP servers or plugins (Parts 9 and 10).

```markdown
# Notes for coding agents

## Environment
- Python, pytest and the test dependencies are installed, and the package imports from this checkout.
  There is no network access: don't try to install anything.
- Shell commands run in a sandbox that can't write outside this repository. Put throwaway scripts in
  `.scratch/` (ignored by git), not in /tmp.

## Tests
- Run only the test files that cover the code you change, e.g. `python -m pytest -q path/to/test_file.py`
  (add `-k name` for one test). Never run the whole suite or a whole tests folder: some suites here take
  more than 20 minutes.
- Find the right test file with `grep -rl <name> <tests folder>`.
- Run those files again before you finish and leave them passing.
```

Runs used the series lab on Claude Code 2.1.347 (updated from 2.1.346 before these runs) on a claude.ai subscription login, isolated from the machine owner's settings, with a fresh repository copy per run and a 20-minute limit. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge. The hidden tests did the grading; the prompts, CLAUDE.md and analysis scripts were written by the AI writing agent, with no human review. Intervals are 95% Wilson (rates) and bootstrap (means).

### Resolved: configuration made no clear difference; Sonnet did on the hard tasks

![Three panels of horizontal bars. Resolved by the hidden tests, all 15 tasks: Haiku default 27 of 45, Haiku configured 28 of 45, Haiku effort high 22 of 30, Sonnet default 13 of 15. On the 8 hard tasks: Haiku default 7 of 24, configured 9 of 24, effort high 8 of 16, Sonnet default 7 of 8, Sonnet configured 7 of 8. On the other 7: 20 of 21, 19 of 21, 14 of 14 and 6 of 7. List-price estimate per run on the hard tasks: $0.108, $0.094, $0.266, $0.480 and $0.330. Per resolved run on the hard tasks: $0.369, $0.250, $0.533, $0.549 and $0.378.](/diagrams/c16-playbook-arms.svg "Resolved rate by arm, and list-price estimates on the 8 hard tasks (Claude Code 2.1.347, 15 tasks).")

| Arm | All 15 tasks | 8 hard tasks | Other 7 | Hard tasks won, lost, tied vs Haiku default |
|---|---|---|---|---|
| Haiku, default | 27/45, 60% (45-73) | 7/24, 29% (15-49) | 20/21 | |
| Haiku, configured | 28/45, 62% (48-75) | 9/24, 38% (21-57) | 19/21 | 2, 1, 5 |
| Haiku, effort high | 22/30, 73% (56-86) | 8/16, 50% (28-72) | 14/14 | 4, 0, 4 |
| Sonnet, default | 13/15, 87% (62-96) | 7/8, 88% (53-98) | 6/7 | 6, 0, 2 |
| Sonnet, configured | | 7/8, 88% (53-98) | | 6, 0, 2 |

A task is won when the arm resolved a larger share of its runs than default Haiku. Configured Haiku won 2, lost 2 and tied 11 across all 15 tasks: no clear difference. Higher effort never lost a task and won 4 of the 8 hard ones, a trend at most, since the intervals overlap. Only Sonnet's hard-task interval clears default Haiku's (53 to 98 against 15 to 49), from one run per task. Configured Sonnet tied plain Sonnet on all 8.

No arm fixed `sympy-subs-bound-free-2` in 10 tries. Four of its runs hit the 20-minute limit and count as unresolved at $0 logged cost, so costs for that task are lower bounds. One SymPy run at `high` hit the limit and still passed. The grader's 300-second limit was never reached.

### What the configuration changed

The configuration changed how Haiku worked more than whether it succeeded:

| Haiku 5.5, 45 runs each | Default | Configured |
|---|---|---|
| Runs that ran pytest on a whole folder or the whole suite | 35 | 1 |
| Refused tool calls per run (runs with any) | 3.6 (39 of 45) | 0 (0 of 45) |
| Turns per run, mean | 27.2 | 20.3 |
| Wall time per run, median | 215 s | 134 s |
| List-price estimate per run, mean (median) | $0.074 ($0.030) | $0.066 ($0.025) |
| Per resolved run | $0.123 | $0.106 |
| Tokens per run, mean: cache read, cache write, output | 1.55M, 55K, 29.2K | 1.16M, 53K, 27.9K |
| First request, median tokens | 23,693 | 24,107 |

The CLAUDE.md added about 410 tokens to the first request. With it, Haiku tested the files it touched instead of whole folders, used `.scratch/` in 41 of 45 runs, and had no call refused. The cost intervals overlap ($0.041 to $0.117 against $0.036 to $0.103), so the cheaper mean is a trend; the 38% shorter median run is the clearest gain. Without the setup, Claude recovered from every refusal, at the price of extra turns.

### What the model and effort switches cost

Across all 15 tasks, Haiku at `high` cost a mean $0.206 per run (2.8 times default), with 39 turns and a median 330 seconds. Sonnet cost $0.394 (5.3 times default Haiku) but needed only 18 turns and a median 114 seconds. Per resolved run: configured Haiku $0.106, default Haiku $0.123, Haiku at `high` $0.281, Sonnet $0.455. On the hard tasks the gap narrows: $0.250 for configured Haiku against $0.549 for Sonnet, and configured Sonnet $0.378, with 8 turns per run instead of 22.

So whether a model switch beats configuration depends on the task. On the 7 easier tasks, nothing beat Haiku per dollar. On the 8 hard ones, Sonnet solved 7 at about twice the price of a configured Haiku fix, and neither more effort nor more notes bought Haiku's misses back.

### Integrity checks

Every run had the sandbox on and no API key (`apiKeySource: none`). Partway through, another part's runs showed that the lab's sandbox let a model read other work directories under the lab's temporary folder. From run 52 of 143, each run could read only its own directory (a `denyRead` with an `allowRead` for itself, plus a `Read` deny rule), and a probe confirmed shell and file-tool reads of a decoy were refused. A scan of all 143 transcripts found no run that touched another copy of its task. Two in-flight runs were stopped to add the guard and aren't counted.

### What this does and doesn't show

On these tasks, the configuration made Haiku faster and tidier without fixing more, higher effort leaned toward more fixes at nearly three times the cost, and the clear gain on hard tasks came from the larger model. It can't rank configuration against effort: 15 tasks, 2 or 3 runs per Haiku arm, one per Sonnet arm, one language, and a hard subset chosen from calibration runs. Repositories with slow suites, odd test commands or house rules would get more from a CLAUDE.md than these tasks could show. All 148 logged runs for this part (125 Haiku, 23 Sonnet, pilots and the telemetry runs included) came to a list-price estimate of $21.08.

## When to use it and when not

Configure every repository you use Claude Code in, and expect speed and fewer stalls more than extra fixes. The demo's configured runs took a median 134 seconds instead of 215 because they stopped running whole test folders; with a 20-minute suite, that decides whether a session finishes.

Write the notes for what the code can't say: how to run one test file, what's installed, where scratch files go. Part 3 found long files followed slightly less often and cost more, and with this demo's 14 lines, 44 of 45 runs kept to named test files.

Raise effort when Haiku or Sonnet gives up early or skips verification, which matches Anthropic's own advice. In the demo, `high` never lost a task against the default and nearly tripled the bill. Don't set it as a blanket default for routine work: on the 7 easier tasks it fixed 14 of 14, against 20 of 21 at the default, at 3.9 times the cost per run.

Switch model when the agent had the context and still got it wrong. That described the 8 hard tasks here: the reports were short, the fixes were real, and only Sonnet's interval cleared Haiku's. Sonnet was also the fastest of the arms that ran every task, a median 114 seconds per run, which matters when you're waiting.

Leave out what the series measured as cost without gain on this kind of work: plan mode for small fixes (Part 2), subagents you didn't need (Part 7), plugins and MCP servers you don't call (Parts 9 and 10). Keep them for the jobs where their parts found a use.

## Setup checklist

Checked against the docs pages linked above and `claude --help` for version 2.1.347.

1. Choose the model and effort per session, or pin them for a project in `.claude/settings.json` (a top-level `effortLevel` counts in project, local and managed settings, not in user settings, for the 5.5 models):

   ```bash
   claude --model claude-haiku-5-5 --effort high --fallback-model claude-sonnet-5-5
   ```

   ```json
   {
     "model": "claude-sonnet-5-5",
     "effortLevel": "medium",
     "fallbackModel": ["claude-haiku-5-5"]
   }
   ```

2. Add the configured setup from the demo: the CLAUDE.md above, adapted to your test command, plus a sandbox and one allow rule in `.claude/settings.json` (allow rules in a project file apply once you trust the folder; Part 5):

   ```json
   {
     "sandbox": { "enabled": true, "autoAllowBashIfSandboxed": true, "allowUnsandboxedCommands": false },
     "permissions": { "allow": ["Bash"] }
   }
   ```

   Ignore `.scratch/` in `.git/info/exclude` so scratch scripts stay out of diffs.

3. Put cost and context under the prompt with a status line in `~/.claude/settings.json`:

   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "jq -r '\"[\\(.model.display_name)] \\(.context_window.used_percentage // 0)% context, $\\(.cost.total_cost_usd // 0)\"'"
     }
   }
   ```

   Run `/usage` for the session block and plan usage, and `/context` for what fills the window.

4. Send telemetry to your own collector (here one on the same machine), and check it arrives with `claude_code.session.count`:

   ```bash
   export CLAUDE_CODE_ENABLE_TELEMETRY=1
   export OTEL_METRICS_EXPORTER=otlp OTEL_LOGS_EXPORTER=otlp
   export OTEL_EXPORTER_OTLP_PROTOCOL=http/json
   export OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318
   ```

5. For a team, deploy managed settings (Linux and WSL: `/etc/claude-code/managed-settings.json`), confirm with `/status`, and start from keys in the docs' organization example:

   ```json
   {
     "availableModels": ["sonnet", "haiku"],
     "permissions": {
       "deny": ["Read(./.env)", "Read(./secrets/**)"],
       "disableBypassPermissionsMode": "disable"
     },
     "allowManagedPermissionRulesOnly": true,
     "sandbox": {
       "enabled": true,
       "failIfUnavailable": true,
       "allowUnsandboxedCommands": false
     },
     "cleanupPeriodDays": 7
   }
   ```

6. For scripts and CI, pin everything on the command line, as the series' runs did:

   ```bash
   claude -p "Fix the issue described in ISSUE.md" \
     --model claude-haiku-5-5 --permission-mode acceptEdits \
     --setting-sources project --strict-mcp-config --max-turns 60 \
     --output-format json | jq '{subtype, num_turns, total_cost_usd, permission_denials}'
   ```

To rerun this part's demo with your own `claude` login (or your own API key, which is then billed), see the lab code for this series at https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code.

## In the real world

- Anthropic's costs page puts the average Claude Code cost across enterprise deployments at about $13 per developer per active day and $150 to $250 per developer per month, with 90% of users below $30 per active day ([manage costs](https://code.claude.com/docs/en/costs)). Those are Anthropic's figures, for its customers' mix of models and work.
- The same page suggests per-user rate limits that shrink with team size, from 200,000 to 300,000 tokens per minute for 1 to 5 users to 10,000 to 15,000 above 500 users.
- Anthropic's July 2026 post on effort shows one prompt where "the high effort path generates roughly 7x more tokens", and says that "for most tasks you should use the model's default effort level". In this demo, `high` cost Haiku 2.8 times as much per run.
- [Agentic AI Part 15](/blog/agent-cost-latency/) ran the same levers on 36 small tool-using tasks through the API: `high` effort cost 1.29 times as much for a gain it couldn't measure, and Sonnet 5.5 cost 8 times as much per completed task with no accuracy gain the set could detect. On easy work the cheaper model and default effort win; this part's hard tasks are where that stopped.
- On Amazon Bedrock, Google Cloud's Agent Platform and Microsoft Foundry, Claude Code sends no usage metrics to Anthropic, and the docs point to OpenTelemetry or a gateway for per-user cost reporting.

## Common misconceptions

- **"A well-configured setup makes a cheap model as good as an expensive one."** Not on these tasks: configured Haiku resolved 9 of 24 hard runs, plain Haiku 7 of 24, Sonnet 7 of 8. Configuration removed waste: whole-suite test runs, refused calls and nearly 40% of the median wall time.
- **"Higher effort is always better for bug fixing."** It leaned that way here (4 hard tasks won, none lost) at nearly three times the cost and 1.5 times the wall time, and on the easy tasks it resolved 14 of 14 against the default's 20 of 21. Anthropic's own advice is to start at the default and raise it when Claude skips steps.
- **"The dollar figure in `/usage` is my bill."** On a subscription it's a list-price estimate computed on your machine; the docs say so on the same screen. Organizations on contracted rates can make it match with `modelPricing`.
- **"Telemetry with prompts redacted is anonymous."** Prompt and response text arrived redacted, but every record carried the account email, organization ID and a user ID.
- **"The sandbox makes untrusted repositories safe."** The sandboxing docs say Bash sandboxing "isn't a security boundary", and in this series' lab it let a model read another run's work directory until the lab narrowed it. Use a container or VM for code you don't trust.

## Key takeaways

- Two dials set most of the cost: the model and the effort level. The 5.5 models start at `medium`; raise effort when the agent skips work, switch model when it tried and still got it wrong.
- On 15 real fixes, the series' configuration, 14 lines of CLAUDE.md and one allow rule, didn't fix more than plain `claude -p`. It cut whole-suite test runs from 35 of 45 to 1, refused calls to zero and the median run from 215 to 134 seconds.
- On the 8 hard tasks, Sonnet 5.5 resolved 7 of 8 against 7 of 24 for default Haiku, at about twice the cost of a configured Haiku fix. Higher effort leaned toward more fixes at nearly three times the price.
- `/usage`, `/context`, the status line and `total_cost_usd` all show the same list-price estimate. For a team, OpenTelemetry carries cost, tokens and tool decisions per request, and the account's email with them.
- Managed settings are the layer nobody overrides. Use them for the sandbox, permission rules, allowed models and plugin sources, and run untrusted code in a container.

## What's next

This is the last part of Coding Agents in Practice. The series' lab logged more than 2,300 headless Claude Code sessions, calibration runs included, and most of its resolved-rate comparisons ended in "no clear difference" while cost and time moved a lot. The test that counts is your own backlog: pick three tasks, run them with your current setup and with one change from the table above, and compare the resolved count, the turns and the cost.

The docs at code.claude.com change every few days: check a feature's page before you rely on it, and note your `claude --version`. If you want the mechanics underneath, the [Agentic AI](/blog/what-is-an-ai-agent/) series builds agents from the raw API, and [Measuring LLMs](/blog/why-llm-evals-are-hard/) covers how to run evaluations that keep you honest. For the process around the agent, from the request to the release, the next series is [The AI-Native SDLC](/blog/ai-native-sdlc-explained/).

## Further reading

- [Model configuration](https://code.claude.com/docs/en/model-config), Claude Code docs: models, aliases, effort levels, fallback chains, `availableModels`
- [Speed up responses with fast mode](https://code.claude.com/docs/en/fast-mode), Claude Code docs
- [Manage costs effectively](https://code.claude.com/docs/en/costs) and [Customize your status line](https://code.claude.com/docs/en/statusline), Claude Code docs
- [Monitoring](https://code.claude.com/docs/en/monitoring-usage), Claude Code docs: every OpenTelemetry metric, event and attribute
- [Settings files and precedence](https://code.claude.com/docs/en/settings), [Deploy managed settings](https://code.claude.com/docs/en/managed-settings), [Configure server-managed settings](https://code.claude.com/docs/en/server-managed-settings) and [Example settings files](https://code.claude.com/docs/en/settings-example), Claude Code docs
- [Enterprise deployment overview](https://code.claude.com/docs/en/third-party-integrations), [Run Claude Code through a gateway](https://code.claude.com/docs/en/gateways), and the [Amazon Bedrock](https://code.claude.com/docs/en/amazon-bedrock), [Google Cloud's Agent Platform](https://code.claude.com/docs/en/google-vertex-ai) and [Microsoft Foundry](https://code.claude.com/docs/en/microsoft-foundry) pages, Claude Code docs
- [Security](https://code.claude.com/docs/en/security), [Sandboxing](https://code.claude.com/docs/en/sandboxing), [Require Bash sandboxing](https://code.claude.com/docs/en/sandbox-admin-config) and [Data usage](https://code.claude.com/docs/en/data-usage), Claude Code docs
- [Choosing a Claude model and effort level in Claude Code](https://claude.com/blog/claude-model-and-effort-level-in-claude-code), Lydia Hallie, Anthropic, July 2026
- [Claude Code 101](https://anthropic.skilljar.com/claude-code-101) and [Claude Code in Action](https://anthropic.skilljar.com/claude-code-in-action), Anthropic Academy
- [OpenTelemetry documentation](https://opentelemetry.io/docs/), for the collector and exporters on the receiving end
