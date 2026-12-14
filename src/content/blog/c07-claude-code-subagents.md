---
title: "Subagents in Claude Code: What Delegation Costs and When It Pays"
description: "How Claude Code's subagents and custom agents work, and what delegating cost on 19 codebase questions and 12 bug fixes with Haiku 5.5."
slug: "claude-code-subagents"
category: "coding-agents"
tags: ["agents", "claude-code", "cost", "architecture"]
series: "claude-code"
seriesOrder: 7
pubDate: 2026-12-13
---

## TL;DR

- A subagent is a helper Claude Code starts with the `Agent` tool. It works in its own context window from a brief Claude writes, and only its final report comes back. Claude Code 2.1.346 ships Explore, Plan, general-purpose and a few others; your own go in `.claude/agents/*.md`.
- On 12 questions about sqlglot and SymPy, telling Haiku 5.5 to use Explore gave the same answers (24 of 24) at 2.3 times the list-price and 2.8 times the wall time. A one-run Sonnet 5.5 check agreed. Neither model delegated on its own in 52 runs.
- A subagent kept the main window smaller only when the main conversation would otherwise read whole files, and the total still went up.
- A custom reviewer agent on 12 real bug fixes with short, user-style reports resolved 19 of 24, the same as without it, at about twice the cost. The set was picked after calibration runs and 4 of its 5 hardest tasks are sqlglot: no clear difference, not a verdict on reviewers.

## Why it matters

Ask Claude Code to "use the Explore subagent" for a question about sqlglot, and with Haiku 5.5 you get the same correct answer you would have got anyway, 22 seconds later instead of 8, for 2.3 times the list-price. Explore is the agent Claude Code built for codebase search, and "Use subagents to protect your context window" used to be the docs' own advice. As of Claude Code 2.1.346 (December 2026), the docs list that line under advice you can stop following.

Subagents still have uses. Claude Code's own `/code-review`, `/simplify` and `/batch` run on them, and a fresh window is the one way to get a second opinion that hasn't seen your reasoning. Each one costs a brief, a start-up, a report and often an extra turn, and knowing that bill decides whether you write `.claude/agents/` files or delete them.

## The intuition

Picture sending a research assistant to the library. You write a note, they spend the afternoon in the stacks, and they come back with a one-page memo. You never see the forty books they opened. That is a subagent: Claude Code writes the note, the helper works in its own context window, and only the memo comes back.

The analogy breaks in three places. The assistant knows only your note, so a vague note gets a vague memo. You pay for every page they read, on top of your own reading. And the assistant is no expert: by default it is the same model as you, so it reads no better, only somewhere else.

## What a subagent is in Claude Code

A subagent is a helper that Claude Code starts with the `Agent` tool to handle one side task in its own context window (the text a model can read on one request) and return a summary. In the [subagents page](https://code.claude.com/docs/en/sub-agents)'s words, "Each subagent runs in its own context window with a custom system prompt, specific tool access, and your permission rules." The tool was called `Task` before version 2.1.63, and the stream-json init event in 2.1.346 still lists it under that name. [Agentic AI Part 7](/blog/multi-agent-systems/) built the same pattern from scratch and measured where it breaks; this part is about Claude Code's version.

A non-fork subagent starts with:

- its own system prompt (the agent's prompt plus environment details), not Claude Code's;
- the task message, a brief that Claude writes when it delegates;
- your CLAUDE.md files and a git status snapshot, except for the built-in Explore and Plan agents, which skip both "to keep research fast and inexpensive";
- the full text of any skills its definition preloads.

It does not see your conversation or the files Claude already read. Its last message goes back as the result of the `Agent` call, and every tool result it collected stays behind.

![A flowchart. Your prompt goes to the main conversation, which holds Claude Code's system prompt, CLAUDE.md and the history. An Agent tool call carries a brief Claude writes down to a subagent with a fresh window, its own system prompt and tool set. The subagent searches, reads and runs commands in a loop, and the tool results stay in its own window. Only its final report goes back up to the main conversation, which writes the answer to you.](/diagrams/c07-delegation.svg "A subagent sees only the brief; the main conversation sees only the report.")

### The built-in agents

The init event of every run in this article's lab listed six agents on Claude Code 2.1.346: `claude`, `Explore`, `general-purpose`, `Plan`, `statusline-setup` and `web-fetch`. The docs describe each:

| Agent | Model | What Claude uses it for |
|---|---|---|
| Explore | The parent conversation's model (Opus when the parent runs Fable on a subscription) | Searching and understanding a codebase, read-only (no Edit, Write or NotebookEdit); the docs say Claude asks for a thoroughness of quick, medium or very thorough |
| Plan | The parent's model | Designing an implementation during plan mode, read-only |
| general-purpose | The parent's model | Multi-step tasks that need both exploration and changes, with every tool available to subagents |
| claude | Follows the subagent model order | A catch-all, and the default agent for background sessions |
| web-fetch | Haiku | Reading a web page for Claude when you sign in with a claude.ai account |
| statusline-setup | Sonnet | Running `/statusline` |

The docs also list a `claude-code-guide` agent, which did not appear in these headless runs. In the lab, Explore ran on `claude-haiku-5-5` under a Haiku parent.

### Background by default, and forks

A subagent that Claude starts from the main conversation runs in the background by default, so you can keep typing. In `claude -p` (headless mode) the run waits for background subagents, up to 10 minutes ([headless docs](https://code.claude.com/docs/en/headless#background-tasks-at-exit)). In 33 of Haiku's 39 delegations to Explore, the main turn ended with a line like "I've sent the search to an Explore subagent and am waiting for its report", and the answer came in a second turn. Sonnet 5.5 asked to wait in all 14 of its delegations.

A fork is different: it inherits the whole conversation, so its first request reads the parent's prompt cache. You start one with `/subtask draft unit tests for the parser changes so far`, and Claude can start forks itself while fork mode is on, the default since 2.1.302. Subagents can nest three layers deep (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`), and at least 20 can run at once.

## Custom agents in .claude/agents/

A custom agent is a Markdown file with YAML frontmatter (a settings block between `---` lines at the top). The body becomes its system prompt. This is the reviewer the bug-fix demo below used, in the work dir's `.claude/agents/reviewer.md`:

```markdown
---
name: reviewer
description: Reviews an uncommitted bug-fix diff against the issue it should fix. Use before finishing a fix.
tools: Read, Grep, Glob, Bash
---

You review a bug fix with fresh eyes. You have not seen the conversation that produced it, so the
task message must give you the issue text; if it doesn't, say so.

1. Run `git diff` (and `git status` for new files) to see the change.
2. Check the diff against every case, rule, name and error message the issue states. Look for cases
   the fix misses, behaviour it breaks, and changes the issue did not ask for.
3. Run only the test files that cover the changed code, by path. Never run the whole test suite.

Do not edit any files. Reply with a verdict line, `VERDICT: approve` or `VERDICT: changes needed`,
then each problem with the file, the line and a concrete fix. Keep the report under 300 words.
```

Only `name` and `description` are required. The [frontmatter reference](https://code.claude.com/docs/en/sub-agents#frontmatter-reference) lists the rest as of 2.1.346:

| Field | What it does |
|---|---|
| `tools`, `disallowedTools` | Allowlist or denylist of tools; omitted, the agent inherits every tool available to subagents |
| `model` | `sonnet`, `opus`, `haiku`, `fable`, a full model ID, or `inherit` |
| `permissionMode` | `default`, `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions` or `plan`; ignored when the main session is in `acceptEdits`, auto or `bypassPermissions` |
| `maxTurns` | Stops the agent after that many turns and marks its output partial |
| `skills` | Skills whose full text is loaded into the agent at startup |
| `memory` | `user`, `project` or `local`: a directory the agent keeps notes in across sessions |
| `background` | `true` keeps it in the background even when Claude asks to wait |
| `isolation` | `worktree` runs it in a temporary git worktree, a separate checkout of the repository |
| `effort` | Its own effort level |
| `hooks`, `mcpServers` | Hooks and MCP servers that apply only while this agent runs |
| `omitClaudeMd` | Starts it without your CLAUDE.md files |

A misspelled field is ignored without an error; `claude --debug` logs `does not recognize or apply` for it.

### Where agents live

When two definitions share a name, the higher one wins:

| Location | Scope |
|---|---|
| Managed settings | Your organization |
| `--agents '{...}'` on the command line | This session only |
| `.claude/agents/` | This project, shared through git |
| `~/.claude/agents/` | All your projects |
| A plugin's `agents/` directory | Wherever the plugin is enabled (no `hooks`, `mcpServers` or `permissionMode`) |

Claude Code picks up a new or edited agent file within seconds. Since 2.1.198, `/agents` no longer opens a wizard; it tells you to ask Claude to write the file or to edit it yourself. The Anthropic Academy course on subagents still teaches the wizard.

### How Claude decides to delegate

Claude reads every agent's `description` and decides from your request and the current context. The docs suggest phrases like "use proactively" in a description to encourage delegation. To take the decision away from Claude:

- Name it in the prompt: "Have the reviewer subagent look at my recent changes."
- @-mention it: `@"reviewer (agent)" look at the auth changes`.
- Run the whole session as it: `claude --agent reviewer`, or `"agent": "reviewer"` in `.claude/settings.json`; its prompt then replaces Claude Code's system prompt.

To stop it, `"permissions": {"deny": ["Agent"]}` removes the tool, `Agent(Explore)` in the deny list blocks one agent, and `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1` removes only Explore and Plan.

## What a subagent costs

The docs are plain: a subagent "sends its own requests, which count toward the same usage limits as your main conversation." The lab's transcripts (Haiku 5.5, Claude Code 2.1.346) show four costs.

The menu. Having the `Agent` tool available adds tokens to every request, delegated or not. The first request of a session carried 22,834 tokens on average with the tool and 20,500 with it denied, so about 2,300 tokens ride along each turn.

The start-up. Explore's first request carried about 13,400 tokens of its own system prompt and tool definitions: 5,100 read from the prompt cache and 8,300 written fresh. A fork avoids most of this by reusing the parent's cached prefix.

The cache lifetime. On a subscription the main conversation's cache writes last an hour, but subagents get five minutes "even on a subscription" ([prompt caching](https://code.claude.com/docs/en/prompt-caching#subagents-and-the-cache)). All 1.66 million subagent cache-write tokens in the lab were five-minute writes, and all 4.0 million main-conversation writes were one-hour writes.

The hand-off. Haiku's briefs to Explore averaged about 1,000 characters and the reports about 1,600, and the report stays in the main conversation for the rest of the session. A background subagent in `-p` also adds a main turn to read it.

What you get back is a main conversation that never sees the subagent's tool results, which matters because tool results fill windows: in [Agentic AI Part 5](/blog/context-engineering/) they were 95% of what an agent read on its last step. It only saves something when those results are big. The [best practices page](https://code.claude.com/docs/en/best-practices#know-what-subagents-cost) now says "Running out of context is rarely the problem anymore", and adds: "Handing the same task to a subagent doesn't make the answer any better. A fresh reviewer does help, because it hasn't seen your reasoning." The demo tests both lines.

To measure this from `claude -p --output-format stream-json`: each `result` event's `usage` covers only the main conversation since the previous result, while `modelUsage` and `total_cost_usd` include every subagent. A run with a background subagent emits two result events, so sum the `usage` blocks and take the last `total_cost_usd`.

## Try it

### The setup

Both experiments ran on the lab from Part 1: Claude Code 2.1.346 headless (`claude -p --output-format stream-json`) on a claude.ai subscription login, in a fresh copy of each repository, with the sandbox on (no network, no access to hidden tests). The model was `claude-haiku-5-5` at default effort. An allow rule for all Bash commands kept `-p` from refusing them, while the sandbox stayed on with unsandboxed commands disallowed. The questions, grader, reviewer agent and scripts were written for this article by the AI writing agent, and no person reviewed the runs. Intervals are 95% Wilson intervals for rates and bootstrap intervals for means and ratios; dollar figures are list-price estimates, not a charge.

### Experiment 1: questions about a big codebase

Two repositories from Part 2's harder task set: sqlglot, a SQL parser and transpiler (93,000 lines of Python in the package), and SymPy (818,000 lines). Nineteen questions have answers computed by a script from the same code:

- 12 targeted questions, such as "Which sqlglot dialects have `SAFE_DIVISION` set to True, counting values inherited from a parent dialect class?" (8 dialects, 5 by inheritance).
- 4 broad sweeps with long answers, such as every dialect's parent (33 pairs) or the 50 classes under `sympy/functions/` that define `_eval_conjugate`.
- 3 read-heavy questions that ask Claude to read whole files: the modules behind sqlglot's 14 default optimizer rules (about 9,000 lines), SymPy's `primetest.py` and `solveset.py` (844 and 4,129 lines).

A script graded each final `ANSWER:` line: exact sets for lists, exact strings for values, with two readings accepted where SymPy defines a method by assigning a lambda. Three arms, same prompt otherwise:

| Arm | What changes |
|---|---|
| Default | Nothing: Claude may delegate on its own |
| Explore asked | The prompt adds "Use the Explore subagent for the searching and reading, then answer from its report." |
| Agent tool denied | `"permissions": {"deny": ["Agent"]}`, so no subagent can start |

Each question ran twice per arm, the read-heavy ones in the first two arms only.

#### Results: same answers, more than twice the bill

![Two bar charts for eight rows in three groups. Left, mean tokens per question split into main conversation and subagent. Targeted questions: default 67K, Explore asked 150K (75K of it in the subagent), Agent tool denied 61K. Broad sweeps: 55K, 141K (66K in the subagent), 47K. Read-heavy questions: default 104K, Explore asked 161K (90K in the subagent). Right, mean list-price per question with 95% bootstrap whiskers: $0.0031, $0.0072, $0.0030; $0.0033, $0.0084, $0.0032; $0.0063 and $0.0116. Every arm answered 23 or 24 of 24 targeted runs, 8 of 8 broad runs and 6 of 6 read-heavy runs correctly.](/diagrams/c07-qa-arms.svg "Tokens and list-price per question by arm, Claude Code 2.1.346 with Haiku 5.5, two runs per question; the read-heavy questions ran in two arms.")

| Haiku 5.5, 12 targeted questions × 2 | Default | Explore asked | Agent tool denied |
|---|---|---|---|
| Correct (95% CI) | 24/24 (86-100%) | 24/24 (86-100%) | 23/24 (80-99%) |
| Runs that used a subagent | 0 | 24 | 0 |
| Tokens per question | 66,575 | 149,873 | 60,991 |
| of which in the subagent | none | 75,396 | none |
| Main conversation's largest request | 24,544 | 25,416 | 22,212 |
| Cache read / write / output | 55,125 / 10,500 / 945 | 120,532 / 25,376 / 3,948 | 50,092 / 9,941 / 952 |
| List-price per question | $0.0031 | $0.0072 | $0.0030 |
| Wall time | 7.9 s | 21.9 s | 7.8 s |

Uncached input was under 20 tokens per question in every arm. Paired by question and repeat, asking for Explore cost 2.31 times as much as the default (95% CI 2.07-2.61), took 2.76 times as long (2.38-3.27) and used 2.25 times the tokens (1.92-2.69). Even the main conversation alone read 1.12 times as much (0.96-1.31), because the brief, the report and the extra turn outweighed the searches it handed off. The broad sweeps agreed: 8 of 8 correct in every arm, Explore at 2.52 times the cost (2.28-2.80) and 3.0 times the wall time.

Haiku never delegated on its own: across 38 default runs, read-heavy ones included, it used the `Agent` tool zero times, on a 50-class sweep of SymPy as on a one-line lookup.

It answered by running code. In 53 of the 64 runs without a subagent, Haiku ran Python against the package. For the 50 `_eval_conjugate` classes, one command walked the syntax tree of every file under `sympy/functions/` and printed the matches. The output of such a command is the answer, a few hundred tokens, so the main window never grew past 29,000 tokens in one request, with or without a subagent, and a subagent had nothing to keep out.

Explore worked the slow way, with 3.7 tool calls per question to the default's 1.8; only 17 of its 106 shell commands ran Python, the rest `grep`, `sed` and `cat`. Its briefs were good (Haiku restated the question, named likely files and asked for line references), and it got the same answers. The one wrong answer came from the arm with no subagent, which left out `singlestore`, a dialect that inherits its setting from MySQL.

#### When the main conversation does read a lot

The read-heavy questions ran in the first two arms, and here the subagent did what the docs promise. With Explore reading, Haiku's main conversation carried 0.69 times the tokens of the default (95% CI 0.58-0.84), and its largest request fell from 33,700 tokens to 26,400 on average. All 12 runs were correct. The total still rose: 1.55 times the tokens (1.14-2.28), 1.84 times the cost ($0.0116 against $0.0063) and 2.1 times the wall time. Haiku also skimmed rather than read 9,000 lines; no default run passed 40,000 tokens in one request.

Sonnet 5.5 did read the files, in one run per arm. On the optimizer question its main conversation reached 110,902 tokens in one request; with Explore it peaked at 27,049 while the subagent's own window reached 179,147. It cost $0.70 instead of $0.46 and took 101 seconds instead of 34.

Whether it pays depends on what comes next. Each token kept out of the window is not re-read on later turns, but at Haiku's cache-read price of $0.01 per million, Haiku's 7,300-token saving would need about 70 more requests to recover the $0.0053 extra per question (price-list arithmetic, not a measurement). It pays sooner when the saving is large, or when it keeps a Haiku window under 100,000 tokens, past which every request costs five times as much ([Part 4](/blog/claude-code-context/) measured that step).

#### A Sonnet 5.5 check

The 12 targeted questions also ran once per arm on `claude-sonnet-5-5`. Sonnet never delegated on its own in 14 default runs. Both arms answered 11 of 12 and missed the same question, leaving out `singlestore`, which inherits `LEAST_GREATEST_IGNORES_NULLS` from MySQL. Explore cost 2.49 times as much (95% CI 2.19-2.82; $0.134 against $0.054) and took 3.2 times as long. One run per question checks direction only.

### Experiment 2: a reviewer agent on harder bug fixes

The second experiment asks whether a fresh pair of eyes helps where outcomes can move. It uses Part 2's harder task set: 12 real fixes from 7 Python libraries (sqlglot 5, SymPy 2, tomlkit, click, dateutil, toolz and astroid), undone in today's code, each with a shorter, user-style report and hidden tests. Read its numbers with the set's caveats. It is hard mainly because the reports are less detailed: Haiku resolved 40 of 41 runs on the first, detailed versions. The report style and the 12 tasks were chosen after seeing calibration runs, by an AI agent, and no calibration run is reused here.

Two arms, Haiku 5.5, two runs per task:

- Plain: Part 2's full-issue arm, "Fix this issue in the repository." plus the report, with Part 2's settings. Its 22 runs on 11 tasks are reused from Part 2, made the same day with exactly this prompt and these settings.
- Reviewer: the same, plus the reviewer agent above committed in `.claude/agents/` and one sentence: "Before you finish, have the reviewer subagent review your diff against the issue, and fix any real problem it finds."

The twelfth task, `sqlglot-doris-modify-comment`, had its report corrected on December 13 to name the `exp.CommentColumnConstraint` class its hidden test checks, so both its plain runs are fresh.

#### Results: the reviewer ran every time and changed nothing on balance

| Haiku 5.5, 2 runs per task | Plain | Reviewer |
|---|---|---|
| Resolved, all 12 tasks (95% CI) | 19/24, 79% (60-91%) | 19/24, 79% (60-91%) |
| 5 hardest tasks | 6/10, 60% (31-83%) | 6/10, 60% (31-83%) |
| Other 6 tasks (Doris task not counted) | 11/12, 92% (65-99%) | 11/12, 92% (65-99%) |
| `sqlglot-doris-modify-comment` (fresh runs, corrected report) | 2/2 | 2/2 |
| Tasks where this arm resolved more runs than the other | 3 | 2 |
| Runs that called the reviewer | 0 | 24 |
| List-price per run, 11 tasks, finished runs | $0.049 | $0.134 |
| Median list-price per run | $0.037 | $0.059 |
| Turns per run | 24.2 | 32.8 |
| Median wall time | 253 s | 449 s |
| Runs stopped at the 20-minute limit | 2 | 1 |

By task, the reviewer arm resolved more runs on 2 tasks (`sqlglot-dollar-param-vs-heredoc`, 2 against 0, and `sympy-rsolve-hyper-divisors`, 2 against 1), fewer on 3 (one run each on `sqlglot-tsql-extract-dow-doy`, `sympy-cse-bound-scopes` and `tomlkit-arrays-edit-composite`) and the same on 7. On the 5 hardest tasks, the ones Haiku failed most in calibration, it won 1, lost 2 and tied 2. Four of those 5 come from one library, sqlglot, and ten runs per arm give an interval of 31-83%. The intervals overlap completely: no clear difference in resolved rate, on the hardest tasks or overall.

Cost did move. Paired by task, the reviewer arm cost 2.11 times as much (95% CI 1.35-2.77). Runs stopped at the time limit are left out of the cost figures, so both are lower bounds. The reviewer's own requests were only 5.7% of a run's tokens; most of the increase came from 8.6 more main-conversation turns per run after the review, each rereading a longer history.

The verdicts show why the outcome didn't move. The reviewer asked for changes in 14 runs and approved 10, and 3 of the approved fixes failed the hidden tests. One `tsql-extract-dow-doy` reviewer wrote "I found no real problems in the diff," listed the checks it made against the report, and missed the case the hidden tests pinned. Of the 14 change requests, 12 ended resolved; the outcome alone can't say whether the changes were what got them there. Some were clearly real: in a `clickhouse-array-join-exprs` run it caught "Tables inside subqueries are silently turned into columns," with a reproduction and the line to change, and that run passed. The reviewer read the same report as the fixer, so where the report left a question open it guessed the same way.

#### What this does and doesn't show

Across the question groups, asking for Explore bought the same answers at 1.8 to 2.5 times the cost and 2.1 to 3.2 times the wait. The demo doesn't cover other models, interactive sessions (where forks and background subagents behave differently), parallel subagents on independent work, or long sessions where a small window pays back over many turns. The questions could be answered by running code, which favours a single agent. It is all Python, two repositories and one task set chosen after calibration. One reviewer run lost its work directory partway through, deleted by a cleanup command from another experiment running on the same machine; it was discarded and rerun. The whole demo, pilots included, was 139 Haiku and 28 Sonnet runs, with list-price estimates of $4.80 and $4.05.

## When to use it and when not

Use a subagent when:

- a side task would dump text you won't need again into your conversation, like a long test log or a dozen files read end to end, and the session will run long enough for a smaller window to pay back;
- you want a second opinion that hasn't seen your reasoning, such as a reviewer or `/code-review`, and you treat its approval as one more check, not proof;
- the work splits into independent pieces that can run at once, as `/batch` does;
- a task needs different tools, permissions or a cheaper model, which a custom agent's frontmatter pins down.

Skip it when one command can answer the question, when your next step needs details a summary would drop, when the session is short, or when you hope the same task delegated will come back better. The docs say it won't, and the demo agreed.

## Setup checklist

Everything below is on the [subagents page](https://code.claude.com/docs/en/sub-agents), the [CLI reference](https://code.claude.com/docs/en/cli-reference) or the [environment variables page](https://code.claude.com/docs/en/env-vars) for 2.1.346.

1. Commit the reviewer above as `.claude/agents/reviewer.md` (the [best practices page](https://code.claude.com/docs/en/best-practices#know-what-subagents-cost) has a version limited to `Read, Grep, Glob`), and ask for it by name:

   ```text
   Before you finish, have the reviewer subagent review your diff against the issue, and fix any real problem it finds.
   ```

2. Push verbose work out of the main conversation explicitly. The docs' example:

   ```text
   Use a subagent to run the test suite and report only the failing tests with their error messages
   ```

3. A project or user agent named `Explore` replaces the built-in one, with its own `model`:

   ```markdown
   ---
   name: Explore
   description: Read-only codebase search. Use for searches that span many files or directories.
   tools: Read, Grep, Glob, Bash
   model: haiku
   ---

   Find the code that answers the question. Report file paths, line numbers and the
   relevant lines, not whole files. Keep the report under 200 words.
   ```

4. In `.claude/settings.json`, deny one agent (or all, with `"Agent"`) and set a model for subagents without one:

   ```json
   {
     "permissions": {
       "deny": ["Agent(Explore)"]
     },
     "env": {
       "CLAUDE_CODE_SUBAGENT_MODEL": "haiku"
     }
   }
   ```

   It doesn't move Explore and Plan unless you also set `"CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1"`.

5. From the shell:

   ```bash
   claude --agent reviewer "Review the diff on this branch"   # the whole session runs as that agent
   claude --disallowedTools "Agent(Explore)"                  # one session without Explore
   claude -p --agents ./agents.json "Review my changes"       # definitions from a JSON file, headless only
   claude --debug                                             # the debug log names frontmatter fields it ignored
   ```

6. In a session, `/tasks` lists subagents, `/subtask <task>` starts a fork, and `/usage` shows the share of usage that went to subagents.

To reproduce the demo, sign in with your own account (`claude`, then `/login`) or set your own API key, which is then billed. The lab code for this series, including this part's questions, grader and runner, is at [github.com/vidyalai-in/vidyalai/tree/main/code/claude-code](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code).

## In the real world

- Anthropic's research feature runs a Claude Opus 4 lead with Claude Sonnet 4 subagents. In [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) (June 13, 2025), Anthropic reports it "outperformed single-agent Claude Opus 4 by 90.2% on our internal research eval," while "multi-agent systems use about 15× more tokens than chats," and notes that "most coding tasks involve fewer truly parallelizable tasks than research."
- In [Building multi-agent systems: when and how to use them](https://claude.com/blog/building-multi-agent-systems-when-and-how-to-use-them) (January 23, 2026), Anthropic writes that multi-agent setups "typically use 3-10x more tokens than single-agent approaches for equivalent tasks" and pay off in three cases: context pollution, parallel work and specialization.
- Claude Code's `/code-review` reviews the diff in a fresh subagent, `/simplify` runs four review agents in parallel, and `/batch` splits a codebase-wide change into 5 to 30 background subagents, each with its own worktree ([commands](https://code.claude.com/docs/en/commands)).
- [Agent teams](https://code.claude.com/docs/en/agent-teams) are experimental and off by default; the [costs page](https://code.claude.com/docs/en/costs#manage-agent-team-costs) says they use "approximately 7x more tokens than standard sessions when teammates run in plan mode." [Agent view](https://code.claude.com/docs/en/agent-view) (`claude agents`, a research preview) manages whole background sessions. Part 12 covers both.
- Cognition's [Don't Build Multi-Agents](https://cognition.com/blog/dont-build-multi-agents) (2025) argues for one context-sharing agent by default: "Share context" and "Actions carry implicit decisions."

## Common misconceptions

**"A subagent saves tokens."** It moves them. Explore added 1.6 to 2.6 times the total tokens in every question group here, and the main conversation shrank only on the read-heavy ones.

**"Claude will delegate when it should."** Neither Haiku 5.5 nor Sonnet 5.5 delegated once in 52 default runs, sweeps across 50 classes included. If you want a subagent, ask for it by name.

**"A subagent is a more careful reader."** By default it runs the parent's model. Explore got the same answers with twice the tool calls, searching with `grep` where the main conversation ran a Python one-liner.

**"A reviewer agent catches what the fixer missed."** It reads the same report, so it shares the fixer's blind spots. It approved 3 fixes that failed hidden tests.

**"Subagents share the main conversation's cache."** A fresh subagent has its own prefix and, on a subscription, a five-minute cache. Only forks reuse the parent's cached prefix.

## Key takeaways

- A subagent is a separate context window with its own prompt and tools; only the brief and the final report cross over.
- Custom agents are Markdown files in `.claude/agents/`; only `name` and `description` are required, and misspelled fields are ignored silently.
- Delegating costs about 2,300 tokens of tool definition per request, about 13,400 to start a subagent, a five-minute cache, and the brief, report and extra turn.
- Asking for Explore on 19 codebase questions didn't change accuracy and cost 1.8 to 2.5 times as much.
- A reviewer agent on 12 real bug fixes roughly doubled the cost and made no clear difference to the resolved rate.
- Ask for subagents by name for verbose side work, fresh second opinions and parallel pieces; the models here never chose one themselves.

## What's next

A subagent runs only when Claude decides it should, and here that was never. Part 8 turns to hooks, which run every time: their events, matchers and exit codes, "format and run the tests before you finish" as a CLAUDE.md line against a `Stop` hook, and a hook that blocks dangerous commands.

## Further reading

- [Create custom subagents (Claude Code docs)](https://code.claude.com/docs/en/sub-agents): built-in agents, every frontmatter field, scopes, background and foreground runs, forks, nesting and what loads at startup.
- [Run agents in parallel (Claude Code docs)](https://code.claude.com/docs/en/agents): subagents next to agent view, agent teams, dynamic workflows and projects, and when to use which.
- [Best practices: know what subagents cost (Claude Code docs)](https://code.claude.com/docs/en/best-practices#know-what-subagents-cost): when delegation pays, the read-only reviewer, and the advice the docs now retire.
- [How Claude Code uses prompt caching: subagents and the cache (Claude Code docs)](https://code.claude.com/docs/en/prompt-caching#subagents-and-the-cache): why a subagent starts cold and gets a five-minute cache.
- [Run Claude Code programmatically: follow subagent messages (Claude Code docs)](https://code.claude.com/docs/en/headless#follow-subagent-messages): `parent_tool_use_id`, `--forward-subagent-text`, and how `-p` waits for background work.
- [Introduction to subagents (Anthropic Academy)](https://anthropic.skilljar.com/introduction-to-subagents): how subagents work, creating and designing them, and when not to use them. Its lessons use the `/agents` wizard, which 2.1.346 replaced with a reminder.
- [How we built our multi-agent research system (Hadfield et al., Anthropic, 2025)](https://www.anthropic.com/engineering/multi-agent-research-system): the lead-and-subagents design, its token cost and its prompting lessons.
- [Building multi-agent systems: when and how to use them (Phillips, Anthropic, 2026)](https://claude.com/blog/building-multi-agent-systems-when-and-how-to-use-them): the three cases where splitting work pays.
- [Why Do Multi-Agent LLM Systems Fail? (Cemri et al., 2025)](https://arxiv.org/abs/2503.13657): a taxonomy of 14 failure modes from annotated traces of multi-agent systems.
- [Don't Build Multi-Agents (Yan, Cognition, 2025)](https://cognition.com/blog/dont-build-multi-agents): the case for one agent that shares its whole context.
