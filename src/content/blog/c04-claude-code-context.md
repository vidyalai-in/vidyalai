---
title: "Managing Claude Code's Context Window: Clear, Compact or Resume"
description: "What fills Claude Code's context window, how /context, /clear, /compact, sessions and prompt caching work, and what each choice cost on 12 chained bug fixes."
slug: "claude-code-context"
category: "coding-agents"
tags: ["agents", "caching", "cost", "claude-code"]
series: "claude-code"
seriesOrder: 4
pubDate: 2026-12-07
updatedDate: 2026-12-13
---

## TL;DR

Claude Code re-sends the whole conversation on every request, so the context window decides both what the model knows and what each turn costs. This part covers what fills it, the controls that empty it (`/clear`, `/compact`, auto-compaction, `/rewind`, `/btw`), sessions, and the prompt caching that makes long sessions cheap. A demo fixed 12 bugs in three Python repos one after another, three ways, three times each, on `claude-haiku-5-5`: one long resumed session, a fresh session per bug, and `/compact` between bugs. All 108 fixes passed their hidden tests, a ceiling that can't separate the three on accuracy. On cost, the long session was about a third cheaper per bug than fresh sessions, and compacting was the dearest. One "read the whole codebase first" request pushed later requests past Haiku 5.5's 100,000-token price line and made each fix 7 times as expensive.

These numbers come from one model, small Python fixes and sessions under 45,000 tokens, priced as list-price estimates from a subscription run; a one-repeat Sonnet 5.5 check pointed the same way.

## Why it matters

In this demo, `/clear` between tasks was the more expensive habit. On Claude Haiku 5.5, bug fixes made one after another in a single resumed Claude Code session cost $0.0042 each on average, against $0.0065 each with a fresh session per bug, and every fix in both passed its hidden tests.

Every new session pays to write about 9,100 tokens of fresh context into the prompt cache, at twice the input price on a subscription, while a running session rereads its history at a tenth of it. The long session also stopped re-exploring: 8 tool calls on its first bug, about 3 on its fifth.

The advantage disappears once the history gets big. After one request that read the whole sqlparse package into the session, the same five fixes started at 166,000 tokens and cost $0.0255 each, 7 times the long session's price on that repo, because every request paid Haiku 5.5's five-fold long-prompt rate.

[Context Engineering](/blog/context-engineering/) (Agentic AI Part 5) built these ideas into a hand-made agent and [Cost and Latency of Agents](/blog/agent-cost-latency/) (Agentic AI Part 15) priced the levers. This part is about Claude Code's own controls.

## The intuition

Picture a meeting around one whiteboard. Everything written stays on the board, and before every answer the person at the board rereads it from the top. By the afternoon the board holds three unrelated topics, and every answer starts with a long reread.

You have three moves. Wipe the board and photograph it first (`/clear`, with the old session saved on disk). Replace it with a one-page summary (`/compact`). Or leave it, walk out, and come back to the same room later (resuming a session).

The analogy breaks in two places. The reader pays per word reread, at a tenth of the price or less if the board hasn't changed since the last glance: that is prompt caching. And the model writes the summary itself, so what survives `/compact` is what it judged important, which may differ from what you would have kept.

## What fills the window

The context window is everything the model reads on one request: instructions, tool definitions and the conversation so far. The API is stateless, so every request carries all of it again. The [context window guide](https://code.claude.com/docs/en/context-window) lists what loads before you type: CLAUDE.md files (Part 3), auto memory, the names of MCP tools (tools from external servers, Part 9) and one-line descriptions of every skill (Part 6). As Claude works, every file read, command output and edit lands in the conversation.

`/context` shows the breakdown. Here it is from a fresh headless session in the lab from Part 1 (Claude Code 2.1.346, `claude-haiku-5-5`, no CLAUDE.md, no MCP servers, no plugins of its own):

| Category | Tokens | What it is |
|---|---|---|
| System prompt | 2.5K | Claude Code's core instructions |
| System tools | 8.8K | Definitions of the built-in tools (Read, Edit, Bash, Task and the rest) |
| System tools (deferred) | 15.2K | Tools listed by name only, loaded through tool search when needed; not in the total |
| Skills | 2.6K | Descriptions of 16 built-in skills |
| Messages | 10 | The conversation (empty so far) |
| Total in use | 13.9K of 400K | The 400K is the auto-compact window, not the model's limit |

The model's window is 1M tokens: the result event reports `contextWindow: 1000000` for Haiku 5.5 and Sonnet 5.5, as the [models overview](https://platform.claude.com/docs/en/about-claude/models/overview) says. `/context` divides by 400K because Claude Code's default auto-compact window on current 1M models is `auto`, tuned to 400K, and compaction runs at about 367K tokens ([model configuration](https://code.claude.com/docs/en/model-config#compaction-near-400k-on-a-1m-model)).

The 13.9K total is an underestimate for the first turn. The first request of every new Haiku session in the demo carried about 23,100 tokens: exactly 14,043 read from the cache, which matches the system prompt, tools and skills, and about 9,100 written fresh that `/context` doesn't itemize (the opening message carries the working directory and a git status snapshot, among other things). Later in a conversation the two agree: a session `/context` put at 31.2K had sent 31,197 tokens on its last request.

On Haiku 5.5, a request whose prompt is over 100,000 tokens pays five times the per-token price for the whole request, cache reads included: $0.05 per million cache reads instead of $0.01 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)). With compaction near 367K, a Haiku session can spend a long stretch above that line. Sonnet 5.5 has no such step. [Long-Context Inference](/blog/long-context-inference/) (Inference Part 11) explains why long prompts cost more to serve.

![Flowchart: the system prompt and tools (about 14K tokens, cached across sessions) come first, then project context (CLAUDE.md, memory, environment), then the conversation (prompts, file reads, test output). At the next task there are three paths: resume sends the whole history again, cheap if the cache is warm; /compact replaces the history with a summary and rebuilds the project context; /clear starts an empty conversation and keeps the old session on disk.](/diagrams/c04-session-layers.svg "The three layers of every request, and what each way of starting the next task does to them.")

## Clearing, compacting and the other context controls

Five controls decide what stays in the window, all on the [commands page](https://code.claude.com/docs/en/commands) as of version 2.1.346.

`/clear` starts a new conversation with an empty context. The old session stays on disk, and `/resume` brings it back; `/clear release-prep` names it first. The [best practices page](https://code.claude.com/docs/en/best-practices#keep-cost-and-context-down) recommends it between unrelated tasks and after two failed corrections, because a third "mostly adds to a conversation that already contains two failed attempts."

`/compact` replaces the conversation with a summary the model writes. `/compact focus on the auth bug fix` says what to keep; a `# Compact instructions` section in the project CLAUDE.md does it for every compaction. The [context window guide](https://code.claude.com/docs/en/context-window#what-survives-compaction) lists what survives:

| After compaction | What happens |
|---|---|
| System prompt, output style | Unchanged |
| Project-root CLAUDE.md, unscoped rules, auto memory | Reloaded from disk |
| Files Claude read or edited | Up to five of the most recently modified come back, as text or as a path to read again |
| Invoked skill bodies | Re-added up to a per-skill and a total limit, oldest dropped first |
| Path-scoped rules, nested CLAUDE.md files | Summarized away, reloaded only when a matching file is touched again |
| Everything else in the conversation | Summarized |

Auto-compaction runs the same summary when the conversation nears the auto-compact window. `/autocompact 500k` changes the window for the current model, `--autocompact` for one launch, and the `autoCompactWindow` setting or `CLAUDE_CODE_AUTO_COMPACT_WINDOW` variable everywhere (minimum 100K). `DISABLE_AUTO_COMPACT=1` turns the automatic pass off and leaves `/compact` working. If one huge tool output refills the window after each summary, Claude Code stops after a few attempts with an error instead of looping ([how Claude Code works](https://code.claude.com/docs/en/how-claude-code-works#when-context-fills-up)), and an interactive session past 200K tokens left idle for about an hour on the one-hour cache is compacted before the cache expires (`idleCompaction`).

`/rewind` (or Esc twice) can "Summarize from here" or "Summarize up to here", a targeted compaction ([checkpointing](https://code.claude.com/docs/en/checkpointing)); a plain rewind truncates back to a prefix that is already cached. `/btw what was that config file called?` answers a side question from what is already in context, with no tools, and keeps it out of the history ([interactive mode](https://code.claude.com/docs/en/interactive-mode#side-questions-with-%2Fbtw)). Subagents work in their own window and return a summary; in the guide's illustrative session, a subagent used 9,890 tokens and handed back 420. Part 7 measures that trade.

## Sessions: continue, resume, branch

A session is one saved conversation tied to a project directory. Claude Code writes it continuously to `~/.claude/projects/<project>/<session-id>.jsonl` and deletes transcripts after 30 days unless you change `cleanupPeriodDays` ([sessions](https://code.claude.com/docs/en/sessions)). The entry points:

| Command | What it does |
|---|---|
| `claude --continue` (`-c`) | Reopens the most recent session in this directory |
| `claude --resume` (`-r`) | Opens the session picker; with a name, ID or transcript path, resumes that session |
| `claude -n auth-refactor` | Starts a session with a name you can resume by |
| `/rename auth-refactor` | Names the current session |
| `/branch try-streaming` | Copies the conversation so far into a new session and switches you into it |
| `claude --continue --fork-session` | The same branching, from the shell |
| `/resume` | Switches to another session from inside one |

Three details trip people up. Sessions started with `claude -p` (headless mode) or the Agent SDK don't appear in the picker or plain `--continue`; resume them by ID. Flags such as `--mcp-config`, `--add-dir` and `--settings` aren't restored on resume. And two processes resuming one session write into one transcript unless each adds `--fork-session`. Resuming also sends the whole conversation again: cheap while the cache is warm, reprocessed in full after a long break, which is why Pro, Max and Ultra users may see a "Resume this conversation?" dialog estimating its share of the five-hour usage limit.

In scripts, the [headless docs](https://code.claude.com/docs/en/headless#continue-conversations) chain runs by session ID, as the demo below does:

```bash
session_id=$(claude -p "Start a review" --output-format json | jq -r '.session_id')
claude -p "Continue that review" --resume "$session_id"
```

## Prompt caching: why a long session is cheap until it isn't

Prompt caching stores the processed start of a request, its prefix, so a later request beginning with exactly the same tokens reads it back at a fraction of the input price ([Prefix Caching](/blog/prefix-caching/), Inference Part 6, explains the server side). Claude Code orders every request so the parts that change least come first ([prompt caching in Claude Code](https://code.claude.com/docs/en/prompt-caching)):

| Layer | Content | Changes when |
|---|---|---|
| System prompt | Core instructions, tool definitions | The set of loaded tool definitions changes |
| Project context | CLAUDE.md, auto memory, unscoped rules | Session start, `/clear`, `/compact` |
| Conversation | Your messages, replies, tool results | Every turn |

A normal turn appends, so everything before it is a cache hit; a change early in the prefix makes everything after it a miss. The docs list the causes: switching models, changing effort on older models (the 5.5 models keep the cache with an API key or subscription), toggling fast mode, connecting an MCP server when tools aren't deferred, compacting, dropping old images and upgrading Claude Code. Editing files, editing CLAUDE.md mid-session (it isn't reloaded until `/clear` or `/compact`), changing permission mode, invoking skills, `/rewind` and spawning a subagent keep it.

The cache's TTL (time to live) depends on how you pay. On a subscription within plan usage, the main conversation gets one hour; with an API key, a cloud provider or usage credits, five minutes. Most side requests, compaction included, get five minutes either way, and `promptCacheTtl` overrides the main conversation's choice. The demo's transcripts show that split: every main-conversation cache write was `ephemeral_1h_input_tokens`, and the only five-minute writes were in compaction requests.

A one-hour write costs twice the input price (five minutes: 1.25 times), while a read costs a tenth of it on Haiku 5.5 and a twentieth on Sonnet 5.5 ([pricing](https://platform.claude.com/docs/en/about-claude/pricing); [Cutting LLM Cost by 70%](/blog/cut-llm-cost-70-percent/) works through when each TTL breaks even). A long session is cheap while each turn mostly reads; the expensive moments are writes: a new session's first request, the request after a compaction, the first turn after expiry.

The docs say the cache is effectively per machine and directory, since the prompt embeds the working directory, auto memory paths and a git status snapshot. In the lab, with auto memory off, the 14,043-token system prompt and tools were still read from the cache by every new session, in every work directory. `/usage` shows a `Prompt cache (main)` line with your hit rate and misses ([costs](https://code.claude.com/docs/en/costs#prompt-cache-statistics)).

## Try it

### The setup

The tasks come from the 28-task benchmark in [Coding Agents](/blog/coding-agents/) (Agentic AI Part 8): real Python bug fixes with hidden tests. A script written for this article by the AI writing agent reverted several tasks' fixes into one copy of their shared repository: sqlparse with 5 bugs, parse with 4, tomlkit with 3. No reverts conflicted; the builder checked that each bug's hidden tests fail on the combined repo and pass once that bug alone is fixed, and dropped from each pass-to-pass list the few tests belonging to another bug in the chain.

Each bug went in as its own `claude -p` run, in a fixed order, with the same prompt (the issue text, "fix it with the smallest change", hidden tests will check). Three arms:

- Long session: bug 1 starts a saved session; every later bug resumes it with `--resume <session-id>`.
- Fresh session per bug: a new session for every bug in the same, progressively fixed work dir. This is what `/clear` does interactively.
- Compact between bugs: the long session, plus a separate `claude -p "/compact" --resume <session-id>` run after every bug but the last.

`/compact` works as a headless prompt in 2.1.346: the run emits a `compact_boundary` event with the token counts before and after, and the next resumed run starts from the summary.

Every run used `claude-haiku-5-5` at default effort, `acceptEdits`, Claude Code's sandbox on (no network, no access to the hidden tests) and the lab from Part 1, on a subscription login. After each bug, a copy of the work dir was graded with that bug's hidden tests and every earlier bug's. Each chain ran 3 times per arm: 108 bug runs and 27 compaction runs. Rates get a 95% Wilson interval (an interval for a proportion that behaves near 0% and 100%); costs get a bootstrap over the 9 chain runs per arm. One scripting trap: on a resumed session, `total_cost_usd` is the running total for the whole session; the per-run figure, used below, is in `model_usage_since_last_result`.

### Accuracy: a ceiling

| Arm | Fixes resolved (95% CI) | Still passing at the end of the chain | Ran the test suite |
|---|---|---|---|
| Long session | 36/36 (90-100%) | 36/36 | 27/36 |
| Fresh session per bug | 36/36 (90-100%) | 36/36 | 36/36 |
| Compact between bugs | 36/36 (90-100%) | 36/36 | 35/36 |

Every fix passed and no later edit broke an earlier one: 108 of 108 pooled (Wilson 96.6-100%). These are 2 to 16 line fixes in sessions far below the sizes where long-context accuracy slips, so the demo measures cost and behavior; it can't tell whether clutter causes mistakes.

One behavior differed. In 9 of 36 long-session runs the model never ran the test suite: bugs 2 to 4 of the parse chain in all three repeats, where it had run pytest on bug 1 and then checked each later fix with a one-off `python -c` snippet. Fresh sessions ran the suite every time.

### Cost, tokens and context

| Per bug (mean) | Long session | Fresh session | Compact between bugs |
|---|---|---|---|
| List-price estimate | $0.0042 (0.0036-0.0050) | $0.0065 (0.0059-0.0072) | $0.0078 (0.0073-0.0085) |
| of which compaction | none | none | $0.0022 |
| Context at the bug's first request | 31,936 | 23,167 | 26,159 |
| Cache reads | 165,636 | 186,622 | 142,593 |
| Cache writes | 6,894 | 15,545 | 17,392 |
| Output tokens | 2,427 | 3,137 | 2,579 |
| Uncached input tokens | 10 | 15 | 11 |
| Tool calls | 5.1 | 7.3 | 5.6 |
| Turns | 6.1 ± 0.9 | 8.3 ± 1.0 | 6.6 ± 0.9 |
| Wall time | 17 ± 3 s | 27 ± 11 s | 18 ± 3 s, plus 21 s per compaction |

Dollar figures are the CLI's list-price estimates, not a charge, and ± values are 95% t-intervals over the 36 runs. Paired by repo and repeat, the long session cost 0.65 times as much as fresh sessions (bootstrap 95% CI 0.54-0.77), and compacting 1.19 times as much (1.08-1.31). Three things drive that.

Starting costs a cache write. Every first request read the same 14,043-token prefix from the cache and wrote the rest: about 9,100 tokens for a fresh session, 13,100 after a compaction (summary plus rebuilt project context), about 640 for a resumed session. One-hour writes cost $0.20 per million on Haiku 5.5, twenty times a read.

The long session kept what it learned. Its tool calls per bug fell from 8.0 on the first bug to 3.3 on the fifth; fresh sessions stayed between 5.9 and 8.9, finding their way around the repository each time.

The history stayed small: 2,000 to 8,000 tokens per bug, never past 44,847 in total, cheap to reread at $0.01 per million. No request crossed 100,000 tokens.

![Line chart of tokens in each API request across one five-bug sqlparse chain (repeat 0), one line per arm. The long session climbs steadily from 23,200 tokens to 41,500 over 20 requests, with each bug starting where the last ended. The compact arm climbs within each bug and drops back to about 26,000 to 28,000 at each new bug. The fresh-session arm resets to about 23,100 at each bug's first request and takes 25 requests in all.](/diagrams/c04-context-timeline.svg "Tokens per request across one five-bug chain (sqlparse, repeat 0, claude-haiku-5-5). Dots mark each bug's first request.")

The 27 compactions shrank the conversation from 31,499 tokens on average (40,777 at most) to 7,739, in about 20 seconds each. At these sizes that saved little: the summary cost about $0.0016 of output, and the next bug paid to write the rebuilt context into the cache.

### The kitchen-sink session

One extra sqlparse chain (one repeat: an example, not a measurement) began by asking Haiku to read every Python file in the package and its tests. It read 36 files; the session reached 162,909 tokens, and that request cost $0.095. The five fixes that followed started at 165,820 to 175,322 tokens. They took two tool calls each and all passed, yet cost $0.0255 each on average: 7.3 times the long session on the same repo and 4.5 times a fresh session, because every request paid Haiku 5.5's long-prompt rates.

### A Sonnet 5.5 check

The sqlparse chain ran once per arm on `claude-sonnet-5-5` (19 runs, one repeat: an example). All 15 fixes passed. Per bug: long session $0.049, fresh $0.084, compact $0.103 including $0.027 per compaction. Same order as Haiku; on Sonnet 5.5 a one-hour write costs 40 times a read, so fresh starts are relatively dearer still.

### What this does and doesn't show

It shows how cost, tokens and tool use differ for consecutive related fixes in one repository. It shows no accuracy difference because there was none to find at this difficulty. It doesn't test unrelated tasks in one session, sessions long enough to auto-compact, cache expiry between tasks (each run followed the last within seconds), or an API key's five-minute TTL. All of it is one model family on Python repos. The whole demo, pilots included, was 143 Haiku and 19 Sonnet runs, with per-run list-price estimates of $0.89 and $1.18.

## When to use it and when not

A rough rule follows from list prices. Clearing costs one cache write of the startup context, about 9,100 tokens: $0.0018 on Haiku 5.5's one-hour cache. Keeping the session costs a reread of the old history on every request, at $0.01 per million tokens. With about 7 requests per task, clearing pays once the history you don't need passes roughly `0.0018 / (7 × 0.00000001) ≈ 26,000` tokens. That is price-list arithmetic, not a measurement; the same sum gives about 16,000 tokens on an API key's five-minute cache and 52,000 on Sonnet 5.5. Past 100,000 tokens on Haiku 5.5, rereads cost five times as much.

Keep going in the same session (or `--resume` it) when:

- The next task touches the same code: later fixes took half the tool calls of a fresh start.
- The history is small (under 45,000 tokens after five fixes here).
- You return within the cache lifetime: an hour on a subscription, five minutes with an API key.

Run `/clear` (or start a new session) when:

- The next task is unrelated: old history buys nothing and is reread on every request.
- The session holds something big you no longer need, like a whole-codebase read or a long log. The kitchen-sink chain paid 7 times as much per fix.
- You have corrected the same mistake twice.
- You want verification back: fresh sessions always ran the tests; the long session sometimes didn't.

Use `/compact` when you need the thread but not the bulk, such as a long debugging session whose conclusions matter and whose logs don't, and give it a focus (`/compact keep the failing test names and the fix plan`). Between small tasks it was the most expensive option. Name sessions you will return to (`/rename`, `claude -n`), and put quick questions in `/btw`.

## Setup checklist

Every key, flag and command below is on the linked docs pages for Claude Code 2.1.346.

In a session:

```text
/context                          what is using the window now
/usage                            session tokens, plus the Prompt cache (main) hit-rate line
/clear oauth-migration            new conversation; the old one is saved under that name
/compact keep the API changes and the test commands
/rename oauth-migration           name the current session
/branch try-streaming             copy this conversation and switch into the copy
/btw which file had the retry logic?
/autocompact 200k                 compact earlier for the current model (saved to user settings)
```

From the shell:

```bash
claude -n oauth-migration                 # start a named session
claude --resume oauth-migration           # come back to it
claude --continue                         # the most recent session in this directory
claude --continue --fork-session          # branch it instead of continuing it
claude --autocompact 200k                 # one launch with a smaller auto-compact window
```

In `~/.claude/settings.json` or the project's `.claude/settings.json` ([settings reference](https://code.claude.com/docs/en/settings-reference)), only if the defaults don't suit you:

```json
{
  "autoCompactWindow": 200000,
  "idleCompaction": false,
  "promptCacheTtl": "1h",
  "permissions": {
    "deny": ["Read(./**/dist/**/*)", "Read(./**/vendor/**/*)"]
  }
}
```

`autoCompactWindow` moves the automatic summary earlier; the smallest accepted value is 100,000. `idleCompaction: false` keeps an idle session's history intact past the cache expiry. `promptCacheTtl: "1h"` is already the default for the main conversation on a subscription; set it with an API key only if you often pause longer than five minutes, since each write then costs twice the input price. The `Read` deny rules keep build output and vendored code out of file reads, the first tip on the [large codebases page](https://code.claude.com/docs/en/large-codebases).

In the project's CLAUDE.md, to steer every compaction ([costs](https://code.claude.com/docs/en/costs#manage-context-proactively)):

```markdown
# Compact instructions

When you are using compact, please focus on test output and code changes
```

To reproduce the demo, sign in with your own account (`claude`, then `/login`) or set your own API key, which is then billed. The lab code for this series, including the chain builder and the runner used here, is at [github.com/vidyalai-in/vidyalai/tree/main/code/claude-code](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code).

## In the real world

- Anthropic builds Claude Code around the cache. In [Prompt caching is everything](https://claude.com/blog/lessons-from-building-claude-code-prompt-caching-is-everything) (April 30, 2026), Thariq Shihipar writes that the team runs "alerts on our prompt cache hit rate and declare SEVs if they're too low," and that 100K tokens into an Opus conversation it "would actually be more expensive to switch to Haiku than to have Opus answer."
- The official advice has shifted. The best practices page lists "The context window is your main constraint, manage it aggressively" as advice you can stop following, given 1M windows, while still recommending `/clear` between tasks "because a focused context gets you better answers and costs less."
- In large repositories the docs act on what enters the window: `Read` deny rules for generated and vendored code, `claudeMdExcludes`, per-directory CLAUDE.md and skills, and code intelligence plugins that find definitions without reading candidate files ([large codebases](https://code.claude.com/docs/en/large-codebases)).
- Parallel work multiplies context: Anthropic's [costs page](https://code.claude.com/docs/en/costs#manage-agent-team-costs) says agent teams use "approximately 7x more tokens than standard sessions when teammates run in plan mode." Part 12 covers parallel work.

## Common misconceptions

- **"`/clear` between tasks always saves money."** A new session pays to write its startup context into the cache. For small related tasks here, one long session was about a third cheaper per fix; clearing wins once the unneeded history is large.
- **"`/compact` is a cheaper `/clear`."** It runs a summarization request ($0.0022 each here), and the next request rewrites the cache. It was the most expensive arm on small tasks. Use it to keep a long thread going.
- **"A 1M-token window means context no longer matters."** Claude Code compacts near 367,000 tokens by default, and on Haiku 5.5 every request over 100,000 tokens costs five times as much. The kitchen-sink session never came near the window and still paid 7 times as much per fix.
- **"`/context` shows exactly what the first request sends."** On a fresh session it estimated 13,900 tokens; the first request carried about 23,100.
- **"Resuming a session reloads it for free."** The saved conversation is sent again. Within the cache lifetime that is mostly cache reads; after it, the whole history is reprocessed at full price, which is why Claude Code may warn before resuming a long session.
- **"Editing CLAUDE.md takes effect immediately."** The project-root and user CLAUDE.md are read at session start and kept in memory; changes apply after `/clear`, `/compact` or a restart. That is also why editing them doesn't break the cache.

## Key takeaways

- Every request carries the whole conversation. In Claude Code that starts at about 23,000 tokens before your repository says a word, and prompt caching is what keeps rereading it cheap.
- For a run of small, related tasks, staying in one session was about a third cheaper per fix than starting fresh each time, with the same accuracy, because the model kept what it had learned and every fresh start paid a cache write.
- `/compact` frees room in the window. Between small tasks it was the most expensive choice; save it for long sessions whose thread you need.
- Big, unneeded history is what makes long sessions expensive. One whole-codebase read made every later fix 7 times as costly on Haiku 5.5, whose price steps up five-fold past 100,000 tokens.
- Clear when the next task is unrelated or the session has filled with things you don't need; resume when it is the same code and the cache is still warm; and watch `/context` and `/usage` to know which case you are in.

## What's next

Context is what Claude Code knows. Part 5 turns to what it is allowed to do: the settings hierarchy, allow, ask and deny rules, the permission modes from default to bypassPermissions, the auto-mode classifier, and the sandbox that kept every command in this article away from the network and the hidden tests. Its demo counts permission prompts per task in each mode and plants a harmless prompt-injection README to see what the sandbox stops.

## Further reading

- [Explore the context window (Claude Code docs)](https://code.claude.com/docs/en/context-window): what loads at startup and as Claude works, and the full table of what survives compaction.
- [How Claude Code uses prompt caching (Claude Code docs)](https://code.claude.com/docs/en/prompt-caching): the three cache layers, every action that invalidates them, the TTL rules by billing type, and cache scope.
- [Manage sessions (Claude Code docs)](https://code.claude.com/docs/en/sessions): continue, resume, naming, branching, and where transcripts live.
- [Model configuration: context window and auto-compaction (Claude Code docs)](https://code.claude.com/docs/en/model-config#context-window-and-auto-compaction): the 400K `auto` window, `/autocompact`, and Haiku 5.5's long-prompt pricing.
- [Manage costs effectively (Claude Code docs)](https://code.claude.com/docs/en/costs): `/usage`, the prompt cache statistics line, and why usage climbs in a long session.
- [Best practices for Claude Code (Claude Code docs)](https://code.claude.com/docs/en/best-practices#keep-cost-and-context-down): when to clear, when to compact, and the advice that current models made obsolete.
- [Set up Claude Code in a monorepo or large codebase (Claude Code docs)](https://code.claude.com/docs/en/large-codebases): per-directory CLAUDE.md, `claudeMdExcludes`, read deny rules and code intelligence.
- [Lessons from building Claude Code: Prompt caching is everything (Shihipar, Anthropic, 2026)](https://claude.com/blog/lessons-from-building-claude-code-prompt-caching-is-everything): why Claude Code's prompt is laid out the way it is, and how compaction reuses the cache.
- [Claude Code 101 (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-101): the context management lesson covers `/compact`, `/clear` and `/context`.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): the Steering Long Sessions module covers directing compaction and the rewind menu.
- [Effective context engineering for AI agents (Rajasekaran et al., Anthropic, 2025)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents): the general case behind compaction, note-taking and subagents.
