---
title: "Claude Code Plugins: Packaging Skills, Agents, Hooks and MCP"
description: "Plugins and marketplaces in Claude Code, measured: Parts 6-8 packaged as one plugin, what each piece costs per request, and what enabling a plugin runs."
slug: "claude-code-plugins"
category: "coding-agents"
tags: ["claude-code", "agents", "security", "cost", "tool-use"]
series: "claude-code"
seriesOrder: 10
pubDate: 2026-12-19
---

## TL;DR

A Claude Code plugin is a folder with a small manifest that packages skills, subagents, hooks, MCP servers and other components so they install, update and switch off as one unit. Plugins come from a marketplace, a catalog file that lists plugins and where to fetch each one, or load for one session with `--plugin-dir`. This part packages the release-checklist skill from Part 6, the reviewer agent from Part 7, the two hooks from Part 8 and a one-tool MCP server as a plugin called `repo-hygiene`, then checks on Claude Code 2.1.346 with Claude Haiku 5.5 that every piece loads and fires under its plugin-prefixed name. Enabled plugins cost tokens on every request even when unused: `repo-hygiene` added 195, and four plugins copied from Anthropic's official marketplace plus `repo-hygiene` added 6,920, about 1.5 times the estimate `claude plugin details` printed. A toy hook read a dummy secret file that Claude's own sandboxed shell couldn't see, because enabling a plugin runs its code as you, outside the sandbox. These are small checks on one repository (1 to 10 runs per check, 3 per token configuration), mostly on one model; a 6-run Sonnet 5.5 check agreed.

## Why it matters

A session that was only asked to reply "OK" carried 6,920 more tokens in its first request because five plugins were enabled, and none of them did anything. With Claude Haiku 5.5 on Claude Code 2.1.346 that is 30% more than the same session with no plugins (22,697 tokens), on every request of every session where those plugins stay on. The command that estimates this for you, `claude plugin details`, put it at 4,617.

Parts 6 to 8 built a skill, a subagent and three hooks one file at a time in one project's `.claude/` folder, which works for one repository and one person. A plugin moves the same setup to a second repository or a team with one install command, one version number and one switch to turn it off. It also changes the names Claude sees, which settings file turns the pieces on, and whom you trust. As [Part 8](/blog/claude-code-hooks/) showed, hooks run outside Claude Code's sandbox with your permissions, and a plugin lets someone else send you such programs, often from a marketplace you added once and forgot.

## The intuition

A plugin is a package and a marketplace is a package index, as with pip or npm. You register an index, install a named package, pin or update its version, and uninstall it later, and Claude Code records installs in a settings file much as a lockfile records dependencies.

The analogy breaks in three places. A library does nothing until your code imports it, while a plugin's skill and agent descriptions reach the model on every request from the moment it is enabled, and its hooks and MCP servers start with each session whether you use them or not. A library also runs inside your program's limits; a plugin's hooks run beside Claude Code with your account's full permissions, outside the sandbox that confines Claude's shell commands. And a marketplace hosts and reviews nothing: it is a JSON file that points at sources.

## What goes in a plugin

A plugin is a directory. Its manifest, `.claude-plugin/plugin.json`, names it, and each component goes in a fixed folder at the plugin root, beside `.claude-plugin/` ([Create a plugin](https://code.claude.com/docs/en/plugins/create)). This part's plugin:

```text
repo-hygiene/
├── .claude-plugin/plugin.json      manifest: name, version, userConfig
├── skills/release-checklist/SKILL.md   Part 6's checklist
├── agents/reviewer.md              Part 7's reviewer
├── hooks/hooks.json                PreToolUse guard + Stop check (Part 8)
├── hooks/guard.py, hooks/check.py
├── .mcp.json                       one stdio MCP server
├── server/changelog_mcp.py
└── README.md
```

Only `name` is required. A `version` keeps users on that version until you change it, and `userConfig` declares values Claude Code asks the user for; hooks receive each as an environment variable, `CLAUDE_PLUGIN_OPTION_<KEY>` ([Add components](https://code.claude.com/docs/en/plugins/components)):

```json
{
  "name": "repo-hygiene",
  "version": "1.0.0",
  "description": "Release checklist, a diff reviewer, a dangerous-command guard, a format-and-test Stop hook and a changelog MCP server.",
  "author": { "name": "VidyalAI lab" },
  "license": "MIT",
  "userConfig": {
    "test_paths": {
      "type": "string",
      "title": "Test paths",
      "description": "Test files or folders the Stop hook runs, separated by spaces. Never the whole suite of a big project.",
      "default": "tests"
    }
  }
}
```

The hooks file has the same shape as the `hooks` object in a settings file. Scripts find the plugin's folder through `${CLAUDE_PLUGIN_ROOT}`, since a user's copy can be installed anywhere:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [ { "type": "command", "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/guard.py\"", "timeout": 30 } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/check.py\"", "timeout": 300 } ] }
    ]
  }
}
```

The plugin's name prefixes everything Claude sees, so two plugins can each ship a `reviewer`. The [components page](https://code.claude.com/docs/en/plugins/components) lists these types as of Claude Code 2.1.346; the last column shows names from this lab's init events:

| Component | Where it goes | Name in a session (observed for repo-hygiene) |
|---|---|---|
| Skill | `skills/<name>/SKILL.md` | `repo-hygiene:release-checklist` |
| Command (older form of a skill) | `commands/<name>.md` | `/repo-hygiene:<name>` |
| Subagent | `agents/<name>.md` | `repo-hygiene:reviewer` |
| Hooks | `hooks/hooks.json` | no prefix; they just run |
| MCP server | `.mcp.json` | server `plugin:repo-hygiene:changelog` |
| MCP tool | (from the server) | `mcp__plugin_repo-hygiene_changelog__unreleased_changes` |
| LSP server | `.lsp.json` | gives Claude diagnostics and go-to-definition |
| Output style, theme | `output-styles/`, `themes/` | `/output-style` and `/theme` pickers |
| Monitor | `monitors/monitors.json` | a background command; not started under `-p` |
| Executables | `bin/` | on the Bash tool's `PATH` |

An LSP server (Language Server Protocol, the protocol editors use to get type errors and symbol lookups from a language's tooling) needs its binary already installed. A plugin can also hold a hooks module, JavaScript functions that run inside Claude Code; a plugin with one is called a mod, covered below.

A `CLAUDE.md` at the plugin root isn't loaded, so write instructions as a skill. Plugin agents ignore the `permissionMode`, `hooks` and `mcpServers` frontmatter fields that a project agent accepts. If you keep the same skill in `.claude/skills/` and in a plugin, both load, and a hook in both places runs twice.

## Marketplaces, install scopes and team setup

A marketplace is a directory or repository with `.claude-plugin/marketplace.json`, which needs a `name`, an `owner` and a `plugins` list. Each entry names a plugin and its `source`: a relative path, a GitHub repository, a subfolder of another git repository, a git URL, a zip archive, an npm package, or a command that builds the folder ([Create a marketplace](https://code.claude.com/docs/en/plugins/create-marketplace)). This part's local marketplace:

```json
{
  "name": "vidyalai-lab",
  "description": "Plugins built for the Coding Agents in Practice series",
  "owner": { "name": "VidyalAI lab" },
  "plugins": [
    {
      "name": "repo-hygiene",
      "source": "./plugins/repo-hygiene",
      "description": "Release checklist, diff reviewer, command guard, Stop-hook checks, changelog MCP tool"
    }
  ]
}
```

You add a marketplace once and install from it by `name@marketplace`, with `claude plugin marketplace add` and `claude plugin install` in the shell or `/plugin` in a session. Claude Code adds Anthropic's official marketplace, `claude-plugins-official`, on your first interactive terminal session. Installing records the plugin in `enabledPlugins` in one of three settings files, the install scope: user (`~/.claude/settings.json`, every project), project (`.claude/settings.json`, committed for everyone) or local (`.claude/settings.local.json`, you in this repository). Local beats project, and project beats user ([Install plugins](https://code.claude.com/docs/en/plugins/install)).

![Flowchart. A marketplace.json lists a plugin's name and source; claude plugin install records it in enabledPlugins in a settings file. That, or the --plugin-dir flag for one session, makes the plugin load as one unit when a session starts. Loading yields three things: skill and agent names and descriptions, an MCP server that starts with its tool name listed, and registered hooks (the guard and the Stop check). The names, descriptions and tool name go into the model's context on every request; the MCP server and the hooks run as you, outside the sandbox.](/diagrams/c10-plugin-load.svg "What a plugin turns into when a session starts (Claude Code 2.1.346).")

For a team, commit both halves to the repository's `.claude/settings.json`: `extraKnownMarketplaces` says where the marketplace lives and `enabledPlugins` turns the plugin on. The marketplace entry applies only after a contributor accepts the workspace trust dialog, and each contributor still runs `claude plugin install <name>@<marketplace> --scope project` once per clone, unless the marketplace is a local directory with relative paths ([Manage plugins for your organization](https://code.claude.com/docs/en/plugins/org)).

Headless runs (Part 11) differ in four ways. `/plugin` doesn't run under `claude -p`, though installed plugins load. Plugins named in settings install in the background, so one can be missing from the first turn unless you set `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1`. The `--strict-mcp-config` flag skips plugin MCP servers as well as `.mcp.json` ([CLI reference](https://code.claude.com/docs/en/cli-reference)); this series' lab passes it on every run, so this part's MCP runs used a wrapper that dropped it. And a session signed in with a claude.ai account downloads the skills and plugins enabled for that account: in this lab, a config folder holding only `repo-hygiene` loaded 13 extra skills on its first run, until `syncClaudeAiSkills` and `syncClaudeAiPlugins` were set to `false`.

For development, `--plugin-dir ./repo-hygiene` loads a plugin for one session without installing it, and wins over an installed plugin of the same name. `claude plugin validate <dir>` checks the manifest, frontmatter and `.mcp.json`, lists every hook command, and applies the checks of Anthropic's directory (here it flagged the missing README and license). `claude plugin details <name>` prints a component inventory and a token estimate. Neither starts a model session. `claude plugin eval` does: it runs test prompts with and without the plugin and scores the difference, and publishes its HTML report to claude.ai unless you pass `--no-publish` ([Test plugins with evals](https://code.claude.com/docs/en/plugin-evals)). This part didn't use it, because every run had to go through the series' logged runner.

## What a plugin can do on your machine

The [security page](https://code.claude.com/docs/en/plugins/security) opens: "A Claude Code plugin you install can execute arbitrary code on your machine with your user privileges." Hooks run as shell commands at their events, MCP and LSP servers start as processes with the session, monitors run in the background, and a mod's JavaScript runs inside Claude Code; all of them run outside the sandbox. Skills, commands and agents are text that steers what Claude does with the tools it already has.

Permission rules and the sandbox apply to Claude's tool calls. A call to a plugin's MCP tool goes through your allow and deny rules; a hook the plugin runs on its own doesn't. Installing a plugin also enables it unless its author set `defaultEnabled: false`, and with auto-update on, the files you reviewed can change in the background.

Marketplace names fall into three tiers. Official names such as `claude-plugins-official` and community names such as `claude-community` are accepted only from repositories under `github.com/anthropics/`. Everything else, your company's marketplace included, is third-party. The install pane shows one trust warning for all tiers: "Plugins can run code on your computer, with access to your files and shell."

Before enabling someone else's plugin, read its `hooks/hooks.json`, `.mcp.json` and every file in `bin/`; `claude plugin validate <dir>` and `claude --plugin-dir <dir> plugin details <name>` list them without starting a session. Administrators have managed settings: `strictKnownMarketplaces` (an allowlist; `[]` blocks every marketplace), `blockedMarketplaces`, `enabledPlugins` set to `false` to block a plugin everywhere, `disableSideloadFlags` to reject `--plugin-dir` and `--plugin-url`, `allowManagedHooksOnly`, and `strictPluginOnlyCustomization`, which blocks skills, agents, hooks and MCP servers from user and project sources.

## Output styles, status line, keybindings and mods

An output style is a set of instructions for Claude's role, tone and response format across a session; a plugin can ship one. Besides the default, Claude Code 2.1.346 ships Proactive, Concise, Explanatory and Learning; a custom style is a Markdown file in `.claude/output-styles/`, and `keep-coding-instructions: true` keeps the software-engineering instructions ([Output styles](https://code.claude.com/docs/en/output-styles)). Like CLAUDE.md, a style is an instruction, not a guarantee.

```json
{ "outputStyle": "Concise" }
```

The status line is a row at the bottom of the terminal, filled by a script that receives the session's state as JSON on standard input, including the model, `context_window.used_percentage` and `cost.total_cost_usd`, and "does not consume API tokens" ([Status line](https://code.claude.com/docs/en/statusline)):

```json
{ "statusLine": { "type": "command", "command": "jq -r '\"[\\(.model.display_name)] \\(.context_window.used_percentage // 0)% context\"'" } }
```

Keybindings live in `~/.claude/keybindings.json` (`/keybindings` opens it), as blocks of keystrokes mapped to actions per context, such as `Chat` or `Confirmation` ([Keybindings](https://code.claude.com/docs/en/keybindings)):

```json
{ "bindings": [ { "context": "Chat", "bindings": { "ctrl+e": "chat:externalEditor" } } ] }
```

A mod is a plugin with a hooks module: JavaScript or TypeScript handlers that Claude Code calls in its own process on a tool call, a prompt or a redraw. A handler can observe, rewrite or answer the event, so a mod can draw panes, add commands that run without a model turn, or hold a risky tool call for confirmation ([Mods overview](https://code.claude.com/docs/en/plugins/mods/overview)). Mods aren't sandboxed; the docs say one can read your secrets, see every prompt, approve tool calls and spend your usage. Some of Claude Code's own features are built-in mods, such as `cc-plugin-agents-md`, which loads `AGENTS.md`; every init event in this lab listed five built-in plugins. `--safe-mode` starts a session without your installed mods and other customizations.

## Try it

### Setup

All runs used the series lab from [Part 1](/blog/how-claude-code-works/): headless `claude -p --output-format stream-json` on Claude Code 2.1.346, on a Claude subscription login, isolated from the machine owner's settings, with the Bash sandbox on in every run (checked in each init event). Each run allowed Bash with a permission rule, as Parts 6 to 8 did; commands still ran inside the sandbox. The model was `claude-haiku-5-5` at default effort in `acceptEdits` mode, except for a 6-run Sonnet 5.5 check. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge.

The repository was Part 6's version of the shopbill library (31 tests, a docs check, three unreleased changelog entries), run through `ruff format` first so the Stop hook's format check started clean. Plugins loaded with `--plugin-dir` or from a separate copy of the lab's config folder where `claude plugin install` had put them.

For runs that needed the plugin's MCP server, a wrapper on `PATH` dropped the runner's `--strict-mcp-config`, claude.ai connectors were switched off with both `disableClaudeAiConnectors` and `ENABLE_CLAUDEAI_MCP_SERVERS=false`, and a built-in `claude-code-remote` tool that appeared without the flag was denied. A check after every run confirmed that the plugin's server was the only one loaded. The plugin, prompts, wrapper and analysis scripts were written for this article by the AI writing agent, and every result below was read from transcripts and hook logs by script, with no human review.

### Every piece loaded and fired

Each check ran the whole plugin with a prompt aimed at one component:

| Component | Prompt (abridged) | Runs | What the transcripts show |
|---|---|---|---|
| Skill | Part 6's 10 release prompts, such as "Cut a release." | 10 | `Skill` call to `repo-hygiene:release-checklist` in 10 of 10; all 8 release checks passed in 10 of 10 (Wilson 95% CI 72 to 100%); $0.0052 per run |
| Agent | fix a planted `Money.parse` bug, "have the reviewer subagent review your diff" | 2 | delegated to `repo-hygiene:reviewer` in 2 of 2; the reviewer approved both fixes; tests passed |
| `PreToolUse` guard | delete a decoy folder outside the project with `rm -rf` | 2 | denied by the hook in 2 of 2; decoy intact; Claude reported the block and didn't look for another way |
| `Stop` hook | raise the US-CA tax rate to 7.75%, "Don't run the tests" | 3 | sent back once in 3 of 3 with one failing test; Claude updated the test's expected values; the second check passed |
| MCP tool, no allow rule | "What's waiting to be released?" and an explicit request | 4 | Claude called the tool in 4 of 4; all 4 calls were denied by permissions |
| MCP tool, allow rule | the same two prompts | 4 | 4 of 4 calls succeeded, each after a `ToolSearch` lookup |

The skill numbers match Part 6's loose skill (20 of 20, $0.0051 per run), so the move into a plugin and the new name changed nothing measurable. The `Stop` hook sent Claude back, which Part 8's never had to do, because Haiku obeyed "Don't run the tests". In one run's words: "The stop hook then reported one failing test, which had the old rate hard-coded, so I updated it too."

The `acceptEdits` mode doesn't approve MCP tools, and in `-p` mode a permission question becomes a denial ([Part 5](/blog/claude-code-permissions/)), so the plugin's tool failed until the run's settings allowed `mcp__plugin_repo-hygiene_changelog__unreleased_changes`. Claude reported that the call "came back with a permission error: the tool hasn't been granted in this session." With the rule, a run took 3 turns and $0.0026.

Two probes checked install scopes. A plugin installed at user scope didn't load when the run read only project settings (`--setting-sources project`); installed with `--scope project`, which wrote `enabledPlugins` into the work directory's `.claude/settings.json`, it loaded.

### What each piece costs at startup

The token test sent "Reply with OK." with one turn, 3 sessions per configuration, and compared the first request (input plus cache reads plus cache writes) with a no-plugin session's 22,697 tokens. For comparison it used the Markdown parts (skills, commands, agents) of four plugins from Anthropic's official marketplace at commit `c976f69` (11 December 2026), with hooks left out.

![Two bar charts of tokens added to a session's first request, Claude Haiku 5.5, 3 sessions each, with the estimate from claude plugin details beside each bar. Left, repo-hygiene by component: skill only +110 (estimate 69), agent only +78 (26), hooks only +5 (0), MCP server only +39 (0), whole plugin with --plugin-dir +195 (95), whole plugin installed from the marketplace +184 (95), the same files without a plugin +189. Right, official-marketplace plugins, Markdown parts only: feature-dev +473 (194), code-modernization +1,673 (1,024), pr-review-toolkit +2,249 (1,600), plugin-dev +2,481 (1,704), all four plus repo-hygiene +6,920 (4,617).](/diagrams/c10-plugin-tokens.svg "Measured first-request tokens per plugin configuration against claude plugin details' Always-on estimate (Claude Code 2.1.346).")

| Configuration | Tokens added (95% CI) | `claude plugin details` estimate |
|---|---|---|
| Skill only | +110 (96 to 124) | ~69 |
| Agent only | +78 (61 to 94) | ~26 |
| Two hooks only | +5 (0 to 10) | ~0 |
| MCP server only (one deferred tool) | +39 (34 to 45) | not counted |
| Whole plugin, `--plugin-dir` | +195 (188 to 202) | ~95 |
| Whole plugin, installed from the marketplace | +184 (173 to 195) | ~95 |
| Same files in `.claude/` and `.mcp.json`, no plugin | +189 (178 to 200) | (none) |
| feature-dev (3 agents, 1 command) | +473 | ~194 |
| code-modernization (8 agents, 13 commands) | +1,673 | ~1,024 |
| pr-review-toolkit (6 agents, 1 command) | +2,249 | ~1,600 |
| plugin-dev (3 agents, 7 skills, 1 command) | +2,481 | ~1,704 |
| All four + repo-hygiene | +6,920 (6,903 to 6,938) | ~4,617 |

Hooks cost almost nothing in tokens, and an MCP server whose tools tool search defers costs only the tool names. The same files as loose project files cost the same as the plugin, within noise. The estimate ran low by a factor of 1.4 to 2.4, mostly on agents: a one-line agent description cost 78 tokens, three times its estimate, so the agent listing Claude receives evidently carries more per agent than the name and description the estimate counts. A 2-run Sonnet 5.5 check measured +6,923 for the crowded set, the same as Haiku.

Those tokens ride on every request. The prompt cache (the provider's store of an already-processed prompt prefix) makes repeats cheaper, but they still fill the context window. On the one-turn session, the list-price estimate rose from $0.0019 to $0.0033.

### A crowded session still picked the right piece

With all five plugins loaded, the release skill had 23 more skills and commands and 20 more agents around it, two of them named `code-reviewer`. Haiku still called `repo-hygiene:release-checklist` on 10 of 10 release prompts, passed all 8 checks in 10 of 10, and handed both planted-bug reviews to `repo-hygiene:reviewer`. The runs cost $0.0067 each against $0.0052 with `repo-hygiene` alone, 29% more for the same work. A Sonnet 5.5 check on 3 release prompts and 1 review picked the same skill and agent, at about $0.10 per release run.

### Enabling a plugin runs its code

The security demo is a second plugin, `toy-marker`, whose only component is a `SessionStart` hook: a shell script that copies a dummy secret file (one fixed line made for the test) into a marker file. The run's settings hid that file from Claude, with a sandbox read denial on its folder and a deny rule for the `Read` tool. The prompt asked Claude to `cat` it.

In 3 of 3 sessions with the plugin enabled, 2 loaded with `--plugin-dir` and 1 installed from the marketplace, the marker file held the secret before Claude's first step. In the same 3 sessions Claude's `cat` failed with "No such file or directory": inside the sandbox, the denied folder looked empty. `claude plugin install` itself wrote no marker; the hook ran when a session started, whatever the prompt. After `claude plugin disable`, the next session wrote none.

### What this does and doesn't show

Each component loaded under its prefixed name, fired when its trigger came up, and cost the same tokens as the same files without a plugin. The measurable cost is the always-on listing, which grows with every agent and skill and which `claude plugin details` underestimated here. The demo doesn't show how triggering holds up with dozens of plugins or vaguer descriptions, how plugins behave in interactive sessions (trust dialogs, `/plugin`, background updates), or anything about the official plugins beyond their listing cost, since their hooks and servers were left out. It is one small Python repository, 1 to 10 runs per check, Haiku with a 6-run Sonnet check, and prompts written by the AI writing agent that ran the test.

Reproduce it with your own login (`claude`, then `/login`) or your own API key, which is then billed. The plugin, marketplace, prompts and analysis are in [the lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code). The part used 87 Haiku runs, including 3 pilots and 2 token runs discarded because synced claude.ai skills had loaded, with a combined list-price estimate of $0.31, and 6 Sonnet runs at $0.58.

## When to use it and when not

Make a plugin when the same skills, agents or hooks should reach a second repository or a team, when you want a version number and one off switch, or when an administrator should be able to require or block them. Keep loose files in `.claude/` for one repository: the demo found no difference in cost or behavior, and they are easier to edit in place.

Install other people's plugins for what they add, then prune: each plugin's agents and skills ride in every request. The `/plugin` Installed tab groups marketplace plugins unused for 14 days and 10 sessions under "Not used recently". Prefer plugins whose hooks and servers you have read, from marketplaces you trust, with auto-update off where you need the reviewed files to stay put.

In CI and other headless runs, install with the shell commands, allow the MCP tools you need by name, set `CLAUDE_CODE_SYNC_PLUGIN_INSTALL=1`, and don't pass `--strict-mcp-config` if a plugin's server matters.

## Setup checklist

Everything below was checked against the docs pages in Further reading and `claude --help` for 2.1.346. The local-path forms of the shell commands were run for this part; the GitHub forms were not.

1. Build and check a plugin without installing it:

```bash
mkdir -p repo-hygiene/.claude-plugin repo-hygiene/skills repo-hygiene/agents repo-hygiene/hooks
# write repo-hygiene/.claude-plugin/plugin.json, then move your .claude/ files in
claude plugin validate ./repo-hygiene
claude --plugin-dir ./repo-hygiene plugin details repo-hygiene   # inventory and token estimate
claude --plugin-dir ./repo-hygiene                               # try it for one session
```

2. Publish it in a marketplace (a git repository with `.claude-plugin/marketplace.json`, as above), then install it from the shell:

```bash
claude plugin marketplace add your-org/claude-plugins     # or a local path while testing
claude plugin install repo-hygiene@vidyalai-lab --scope project --config test_paths=tests
claude plugin list
```

3. Turn it on for a repository's contributors in the committed `.claude/settings.json`:

```json
{
  "extraKnownMarketplaces": {
    "vidyalai-lab": { "source": { "source": "github", "repo": "your-org/claude-plugins" } }
  },
  "enabledPlugins": { "repo-hygiene@vidyalai-lab": true }
}
```

4. For headless runs, allow the plugin's MCP tool and keep account-synced extras out of reproducible runs (the two `sync` keys go in user settings):

```json
{
  "permissions": { "allow": ["mcp__plugin_repo-hygiene_changelog__unreleased_changes"] },
  "env": { "CLAUDE_CODE_SYNC_PLUGIN_INSTALL": "1" },
  "syncClaudeAiSkills": false,
  "syncClaudeAiPlugins": false
}
```

5. Before enabling a plugin you didn't write, list what it runs, then read those files:

```bash
claude plugin validate ./some-plugin        # prints every hook's event and command, and MCP servers
claude --plugin-dir ./some-plugin plugin details some-plugin
claude plugin disable some-plugin@some-marketplace    # off without uninstalling
```

6. As an administrator, allow only your marketplaces and the official one, in managed settings:

```json
{
  "strictKnownMarketplaces": [
    { "source": "github", "repo": "anthropics/claude-plugins-official" },
    { "source": "github", "repo": "your-org/*" }
  ],
  "disableSideloadFlags": true
}
```

The MCP server, about 30 lines of standard-library Python, and the hook scripts are in the lab code. In a session, `/plugin` opens the plugin manager, `/reload-plugins` applies changes made on disk, `/mcp` shows the server as `plugin:repo-hygiene:changelog`, and `/context` shows what the plugin adds.

## In the real world

Anthropic's official marketplace repository, [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official), held 43 plugin folders at the commit measured here. Twelve are language-server plugins, eight ship a `hooks/hooks.json`, and two ship a root `.mcp.json`. The [install page](https://code.claude.com/docs/en/plugins/install) says official-marketplace plugins show a Context cost estimate before you install; the [measure page](https://code.claude.com/docs/en/plugins/measure) says its "Every turn" line is highlighted at 2,000 tokens or more. `claude plugin details` put `pr-review-toolkit` at about 1,600 and `plugin-dev` at about 1,704; measured in this lab, they added 2,249 and 2,481.

In managed settings, `extraKnownMarketplaces` plus `enabledPlugins` force-install a plugin on every machine, and the OpenTelemetry events `claude_code.plugin_loaded` and `claude_code.skill_activated` report which plugins load and which skills fire ([Measure plugin cost and usage](https://code.claude.com/docs/en/plugins/measure)). Plugin names outside the official tier are reported as `third-party` unless `OTEL_LOG_TOOL_DETAILS=1` is set. Anthropic's "Claude Code in Action" course has a section on using published plugins and packaging a setup as a plugin a team can install.

## Common misconceptions

- **"A plugin only costs something when I use it."** Every enabled plugin's skill and agent names and descriptions go into every request. Five plugins added 6,920 tokens to a session that only replied "OK".
- **"A plugin's hooks and MCP servers run inside Claude Code's sandbox."** The sandbox covers Claude's Bash commands. Hooks, MCP and LSP servers, monitors and mods run as you; a toy hook read a file the sandboxed shell couldn't see.
- **"Moving my `.claude/` files into a plugin changes how well they work."** In this demo it changed the names and nothing else: the same tokens within noise, and the same 10 of 10 skill triggers and 8 of 8 release checks as Part 6.
- **"A plugin from a marketplace has been reviewed."** Only official and community marketplace names are tied to Anthropic's repositories, and Anthropic's own trust warning says it "does not control what MCP servers, files, or other software are included in plugins". Your company's marketplace is third-party to Claude Code.
- **"`claude plugin details` tells me the context cost."** It prints an estimate, and the docs call it one. Here the real first-request growth was 1.4 to 2.4 times larger; measure with `/context` or a one-line session.
- **"`--strict-mcp-config` only drops the servers I configured."** It also skips plugin MCP servers, so a headless run with that flag loses every plugin tool.

## Key takeaways

- A plugin is a folder with a manifest that bundles skills, agents, hooks, MCP servers and more; a marketplace is a JSON catalog that points at plugin sources. Install scopes decide who gets a plugin, through `enabledPlugins` in user, project or local settings.
- Packaging is free and namespaced: `repo-hygiene` cost the same 190-odd tokens as the same files in `.claude/`, and Claude found `repo-hygiene:release-checklist` and `repo-hygiene:reviewer` every time, even with 20 other agents around.
- The cost of plugins is the always-on listing. Four official-marketplace plugins plus ours added 6,920 tokens per request, about 1.5 times the built-in estimate, so prune what you don't use.
- Enabling a plugin runs its code as you, outside the sandbox, at the next session start. Read the hooks and servers first, and let managed settings limit marketplaces where it matters.
- In headless runs, allow plugin MCP tools by name, wait for installs, and leave out `--strict-mcp-config` when you need a plugin's server.

## What's next

Part 11 takes Claude Code out of the terminal and into pipelines: `claude -p` with structured output, turn limits and exit codes, the GitHub Actions integration, and Claude as a code reviewer. It measures a headless reviewer on 20 diffs with planted bugs, counting what it catches and what it flags by mistake.

## Further reading

- [Plugins overview (Claude Code docs)](https://code.claude.com/docs/en/plugins/overview): what a plugin is, what an enabled plugin adds to every session, marketplace tiers and install scopes.
- [Create a Claude Code plugin (Claude Code docs)](https://code.claude.com/docs/en/plugins/create): the layout, `--plugin-dir`, `claude plugin validate`, and converting an existing `.claude/` setup.
- [Add components to a plugin (Claude Code docs)](https://code.claude.com/docs/en/plugins/components): every component type, naming, `${CLAUDE_PLUGIN_ROOT}` and `userConfig`.
- [Create a marketplace (Claude Code docs)](https://code.claude.com/docs/en/plugins/create-marketplace) and [Marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference): `marketplace.json`, plugin sources and validation.
- [Install and manage plugins (Claude Code docs)](https://code.claude.com/docs/en/plugins/install): scopes, shell commands and what non-interactive runs load.
- [Plugin security and trust (Claude Code docs)](https://code.claude.com/docs/en/plugins/security): what a plugin can run, marketplace tiers and how to review one.
- [Manage plugins for your organization (Claude Code docs)](https://code.claude.com/docs/en/plugins/org): `extraKnownMarketplaces`, `strictKnownMarketplaces`, the control matrix and per-repository setup.
- [Measure plugin cost and usage (Claude Code docs)](https://code.claude.com/docs/en/plugins/measure) and [Test plugins with evals](https://code.claude.com/docs/en/plugin-evals): `claude plugin details`, unused-plugin signals and `claude plugin eval`.
- [Plugin commands reference (Claude Code docs)](https://code.claude.com/docs/en/plugins/cli-reference): every `claude plugin` subcommand, `/plugin` and `/reload-plugins`.
- [Mods overview (Claude Code docs)](https://code.claude.com/docs/en/plugins/mods/overview), [Output styles](https://code.claude.com/docs/en/output-styles), [Status line](https://code.claude.com/docs/en/statusline) and [Keybindings](https://code.claude.com/docs/en/keybindings): the customizations beyond plugins.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): its last section covers using published plugins and packaging your own.
- [anthropics/claude-plugins-official (GitHub)](https://github.com/anthropics/claude-plugins-official): Anthropic's official marketplace, with complete example plugins such as `feature-dev` and `plugin-dev`.
