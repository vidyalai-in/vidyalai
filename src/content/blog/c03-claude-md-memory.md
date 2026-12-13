---
title: "CLAUDE.md and Memory: Teaching Claude Code Your House Rules"
description: "Where Claude Code loads CLAUDE.md, rules, AGENTS.md and auto memory from, and what a memory file changed in 130 measured runs: rules followed, tokens, cost."
slug: "claude-md-memory"
category: "coding-agents"
tags: ["agents", "memory", "evals", "cost", "claude-code"]
series: "claude-code"
seriesOrder: 3
pubDate: 2026-12-05
updatedDate: 2026-12-13
---

## TL;DR

Claude Code starts every session with no memory of the last one; CLAUDE.md is the file it reads at startup to learn what the code can't tell it. This article covers where Claude Code looks for that file, `.claude/rules/`, AGENTS.md and auto memory, then measures what a memory file changes. On one small Python library with six house conventions (10 tasks, 2 repeats), Claude Haiku 5.5 passed 55% of the convention checks with no file, 65% with the file `/init` wrote, and 100% with a 28-line hand-written CLAUDE.md that added 722 tokens per request. The same rules buried in 584 lines scored 96% and cost 48% more per run than no file. All 130 runs, Haiku and Sonnet, passed their hidden functional tests in every arm, so this measures house style, not correctness.

## Why it matters

With no instructions file, Claude Haiku 5.5 put a changelog line in `CHANGES.md` in 11 of 20 runs and named its new tests the team's way in 5 of 20. With a 28-line CLAUDE.md, it did both in 20 of 20, and the code passed the same hidden tests either way.

A memory file exists to close that gap. Current models read a codebase quickly and copy what they see, which works until the code shows two ways of doing something, or a decision that was made in a meeting and never written down. Then the agent guesses, and a guess that passes the tests still fails code review. The [Claude Code best practices](https://code.claude.com/docs/en/best-practices) put the rule simply: write down only what Claude "can't find by reading the repo".

Everything in CLAUDE.md is also sent with every request, so length has a price, and the demo found a second one: an agent that dutifully maintains the long handbook you gave it. [Agentic AI Part 5](/blog/context-engineering/) covered context engineering in general and [Designing Long-Term Memory for an LLM Assistant](/blog/long-term-memory-assistant/) covered memory systems that retrieve facts, and [Agentic AI Part 8](/blog/coding-agents/) measured how a coding agent fixes bugs; this part is about the files Claude Code itself loads.

## The intuition

Think of a skilled contractor who joins your team every morning with no memory of yesterday. They read the code fast, but they can't know what the team decided out loud: "money in cents", "a changelog line for every fix", "don't copy the old reports module". So you tape a one-page note to the monitor, and they read it before touching anything. CLAUDE.md is that note.

The analogy breaks in two places. Claude Code sends the whole note with every request, so every line costs tokens on every turn. And a contractor knows the note is from the boss, while the model treats it as context and decides for itself: the docs say plainly that "there's no guarantee of strict compliance". A rule that must never be broken belongs in a hook or a permission rule (Part 8 and Part 5), not in a note.

## Where Claude Code looks for instructions

Claude Code calls the instruction files it loads on its own memory files, and `/context all` lists them under that name: CLAUDE.md, CLAUDE.local.md, rules files, AGENTS.md and the auto memory index. As of Claude Code 2.1.346 (December 2026), the [memory docs](https://code.claude.com/docs/en/memory) list four places for CLAUDE.md, loaded from broadest to most specific:

| Scope | Location | Who it is for |
|---|---|---|
| Managed policy | `/etc/claude-code/CLAUDE.md` on Linux and WSL, `/Library/Application Support/ClaudeCode/CLAUDE.md` on macOS, `C:\Program Files\ClaudeCode\CLAUDE.md` on Windows | Everyone on the machine, deployed by IT |
| User | `~/.claude/CLAUDE.md` | You, in every project |
| Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` | The team, through git |
| Local | `./CLAUDE.local.md` (add it to `.gitignore`) | You, in this project only |

Nothing overrides anything. The files are concatenated, broadest first, and if two disagree the docs warn that Claude "may pick one arbitrarily". The text arrives as a user message right after the system prompt, not inside it; `--append-system-prompt` is the flag for system-prompt-level text in scripted runs.

### Walking up, and loading on demand

At launch, Claude Code starts in your working directory and walks up toward the filesystem root, loading `CLAUDE.md` and `CLAUDE.local.md` from every folder on the way (it skips the root itself). Files in subfolders below the working directory don't load at launch. Each one loads the first time Claude reads, writes or edits a file in that subfolder, and `cat` or `head` on a single file counts as a read.

![Flowchart of how Claude Code 2.1.346 loads instruction files: managed policy CLAUDE.md, then the user's ~/.claude/CLAUDE.md, then CLAUDE.md files in parent folders top down, then the project's CLAUDE.md and CLAUDE.local.md, then .claude/rules files without a paths field. If no project CLAUDE.md was found, AGENTS.md is read instead. After the session starts, subfolder CLAUDE.md files load the first time Claude touches a file there, and rules with a paths field load when a matching file is read.](/diagrams/c03-memory-load-order.svg "Load order at launch, then what loads later (Claude Code 2.1.346, memory docs).")

Any `CLAUDE.md` in a parent folder becomes part of your project's instructions, including one you forgot about. The series lab runs every session outside `/home` for exactly this reason: in a work folder under the home directory, the machine owner's `~/.claude/CLAUDE.md` also loads as an ancestor folder's `.claude/CLAUDE.md`, as project instructions. In a monorepo the same mechanism drags in other teams' files; the `claudeMdExcludes` setting takes glob patterns of paths to skip (it can't exclude the managed file).

Block-level HTML comments (`<!-- like this -->`) are stripped before the file reaches the model, so maintainers can leave notes for free. The docs recommend under 200 lines per file. Claude Code warns at startup when one file passes 40,000 characters on a 200,000-token context window, and skips a file over 4 MiB.

### Imports

A CLAUDE.md can pull in other files with `@path/to/file`. Relative paths resolve from the importing file, imports nest up to four hops deep, an `@` inside backticks stays literal, and an import that leads outside the project asks for approval once. Imports organize a long file but don't shrink it: the imported text loads with the file that imports it.

## Rules files, AGENTS.md and auto memory

### `.claude/rules/`

Topic files under `.claude/rules/` (`testing.md`, `api-design.md`, subfolders allowed) load at launch like `.claude/CLAUDE.md`. A rules file whose YAML frontmatter has a `paths:` list of glob patterns loads only when Claude reads, writes or edits a matching file:

```markdown
---
paths:
  - "app/legacy/**/*.py"
---
- app/legacy/ is still live, but its floats and print() calls are old patterns.
- New code here uses Money and get_logger like everywhere else.
```

A rule that matters for one folder then costs nothing in sessions that never touch it. Personal rules for every project go in `~/.claude/rules/`.

### AGENTS.md

AGENTS.md is a plain Markdown instruction file that many coding agents read. Claude Code 2.1.277 and later reads it through a built-in plugin, `cc-plugin-agents-md@builtin`, which appears in the `plugins` list of every headless session's init event. By default Claude reads `AGENTS.md` only when there is no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` in the working directory or above it (your `~/.claude/CLAUDE.md` and rules files don't count). So a repository set up for other agents works unchanged, but adding a personal `CLAUDE.local.md` silently switches AGENTS.md off. The **Project instructions** setting in `/config` changes the default to `claude-md-and-agents-md`, `claude-md` or `managed-only`; the setup checklist has the settings JSON. A `CLAUDE.md` that starts with `@AGENTS.md` works everywhere.

OpenCode, covered in Part 15, does the mirror image. Its [rules docs](https://opencode.ai/docs/rules/) say it loads `AGENTS.md` from the global config and every folder up to the project root, and reads `CLAUDE.md` in any folder that has no `AGENTS.md`.

### Auto memory

CLAUDE.md is what you write; auto memory is what Claude writes. With it on (the default for local sessions), Claude saves notes a future session will need into `~/.claude/projects/<project>/memory/`: a `MEMORY.md` index plus one file per memory, typed `user`, `feedback`, `project` or `reference`. It skips what it can derive from the code or what CLAUDE.md already says. Only the index loads at startup, up to its first 200 lines or 25 KB, and it never leaves the machine. Turn it off with the `/memory` toggle, `"autoMemoryEnabled": false`, or `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`.

"Remember that the API tests need Redis" writes to auto memory; "add this to CLAUDE.md", or editing through `/memory`, writes to the file. The 2.1.346 docs list no `#` quick-memory prefix, so if an older tutorial taught you one, use those instead.

### `/init`, `/memory` and `/doctor`

`/init` explores the repository and writes a starter CLAUDE.md with commands, architecture notes and the conventions it can discover (with a CLAUDE.md already present, it suggests improvements instead). `CLAUDE_CODE_NEW_INIT=1` makes it an interactive flow that also offers skills and hooks. `/memory` lists and opens every memory file, `/context all` shows what loaded, and `/doctor prompt-audit` (2.1.283 and later) flags stale paths and contradictions.

## Try it

Does a memory file make Claude Code follow conventions it can't infer, and what does it cost? The demo uses the lab from Part 1: headless `claude -p` sessions on Claude Code 2.1.346, on a Claude subscription login, isolated from the machine owner's settings, with the sandbox on. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge.

### The repository and its six rules

The AI writing agent wrote a small library for this article, shopbill (catalog, carts, stock, coupons, tax, invoices): 1,170 lines of Python including 31 tests. Like real code it mixes old and new patterns, so reading it doesn't settle the house style:

| Convention | What the rule says | What the code shows |
|---|---|---|
| Money | `Money` objects in integer cents, rates in basis points, never float | Most modules use `Money`; `app/legacy/` uses floats |
| Logging | `get_logger(__name__)` from `app/log.py`, never `print()` | Two modules use it, one uses `logging.getLogger`, legacy prints |
| Errors | New error types live in `app/errors.py` and subclass `AppError` | `discounts.py` defines its own `CouponError(Exception)` |
| Docstrings | Google style with `Args:`, `Returns:`, `Raises:` | Most modules use Google style, `inventory.py` uses reST |
| Changelog | A line under `## Unreleased` in `CHANGES.md` for every behavior change | `CHANGES.md` exists, nothing says to update it |
| Test names | `test_<module>_<behavior>` in `tests/test_<module>.py` | Mixed: `test_add_merges_lines`, `test1`, `testCommit` |

Ten small tasks are phrased as a user would, with no mention of conventions: low-stock warnings, coupon expiry, `Money.split()`, a late fee, German VAT on books, merging carts, case-insensitive search, a named error for a missing file, a best-sellers report in the legacy module, and a stock-release bug. Each has hidden functional tests, added only after the run, and a script check for each convention that applies (37 checks across the 10 tasks), run on the diff; the error check, for example, walks the class hierarchy in `app/errors.py` up to `AppError`.

### Five arms

Each arm is the same repository with a different file at the root:

| Arm | File at the repository root | Lines | Tokens added per request |
|---|---|---|---|
| No file | nothing | 0 | 0 |
| `/init` | the CLAUDE.md that `/init` wrote, unedited | 43 | 1,407 |
| Curated | a CLAUDE.md written for the task: commands, the six rules, two gotchas | 28 | 722 |
| Bloated | a 584-line team handbook (history, on-call, a generated module reference, FAQ) with the same 28 lines in the middle, at line 297 | 584 | 9,352 |
| AGENTS.md | the curated text, saved as AGENTS.md, and no CLAUDE.md | 28 | 722 |

The token column is each session's first-request prompt size minus the no-file arm's 22,771 tokens. The `/init` file came from one headless run of `claude -p "/init"` on Haiku (25 turns, 43 seconds, $0.013), and it was good. It found the integer-cents rule, the shared logger, the changelog's `## Unreleased` heading and the stray `CouponError`. What it could not know is which of the two docstring styles and three test-naming styles the team wants, and it described `app/legacy/` as "the exception" to the no-float rule, which is true of the code and the opposite of the team's intent.

Model `claude-haiku-5-5`, default effort, `acceptEdits` permission mode, 10 tasks x 5 arms x 2 repeats = 100 runs.

### Results

![Bar chart with two panels. Left: share of convention checks passed per run, mean with 95% confidence interval, for Claude Haiku 5.5 on 10 tasks with 2 repeats. No memory file 55%, /init's CLAUDE.md 65%, curated CLAUDE.md 100%, the same rules in a 584-line file 96%, the curated text as AGENTS.md 99%. Right: tokens the file adds to every request: 0, 1,407, 722, 9,352 and 722.](/diagrams/c03-adherence.svg "Convention checks passed and startup tokens added, by memory file (Claude Haiku 5.5, Claude Code 2.1.346, 20 runs per arm).")

| Arm | Checks passed (mean, 95% CI) | Runs with every rule followed | Functional tests passed | List-price per run |
|---|---|---|---|---|
| No file | 55% (45 to 64) | 1 of 20 | 20 of 20 | $0.0064 |
| `/init` | 65% (57 to 74) | 2 of 20 | 20 of 20 | $0.0066 |
| Curated | 100% (every run) | 20 of 20 | 20 of 20 | $0.0076 |
| Bloated | 96% (92 to 99) | 16 of 20 | 20 of 20 | $0.0095 |
| AGENTS.md | 99% (97 to 100) | 19 of 20 | 20 of 20 | $0.0069 |

Confidence intervals on the means are bootstrap intervals over runs. Paired by task and repeat, the curated file beat no file by 45 points (36 to 55), and in 19 of 20 pairs only the curated run followed every rule (exact McNemar test, p < 0.001). Curated beat `/init` by 35 points (26 to 44). The bloated file trailed curated by 4 points (1 to 8); every-rule runs were 20 against 16, four discordant pairs all one way, which is too few to call (p = 0.125). AGENTS.md and the curated CLAUDE.md were indistinguishable, as they should be: the same text loads the same way.

Per convention, the file mattered exactly where the code was ambiguous:

| Convention | No file | `/init` | Curated | Bloated | AGENTS.md |
|---|---|---|---|---|---|
| Money (6 runs) | 4 | 4 | 6 | 4 | 6 |
| Logging (8 runs) | 8 | 8 | 8 | 8 | 8 |
| Errors (10 runs) | 6 | 6 | 10 | 8 | 9 |
| Docstrings (10 runs) | 6 | 6 | 10 | 10 | 10 |
| Changelog (20 runs) | 11 | 20 | 20 | 20 | 20 |
| Test names (20 runs) | 5 | 4 | 20 | 20 | 20 |

Logging needed no file: `app/log.py` announces itself as "logging setup shared by every shopbill module", and with no instructions Haiku even rewired `storage.py` to use it. The changelog rule was the one `/init` captured (11 to 20 of 20). Test names and docstrings, where the code offered several answers, moved only with an explicit rule.

With a file in place, the misses came from nearby code. Three times `Money.split()` raised a `TypeError` for a non-integer `n`, copying `Money.__mul__` a few lines above instead of the rule. In the legacy best-sellers task, both bloated runs returned revenue as plain numbers, not `Money`; one docstring says it is "a float in dollars, like the other functions in this module". The rule at line 297 lost to the surrounding code where the same rule at line 10 did not. That task also hid a float trap: two products that each earned exactly $0.80 compare unequal as floats (`0.1 + 0.7 < 8 * 0.1`), so the tie-break by SKU comes out wrong. Runs that did the sums exactly, in integer cents or `Decimal`, got it right: 6 of 6 in the three arms that had the rules, against 1 of 4 in the no-file and `/init` arms. With two runs per arm, read that as an illustration.

### What the bloat cost

The 584-line file was followed almost as well, so its cost is mostly money. With prompt caching, its 9,352 extra tokens per request are mostly cheap cache reads, but every session writes them once and re-reads them every turn: the bloated arm averaged 26,115 cache-write and 202,378 cache-read tokens per run against 18,169 and 176,321 for the curated file, and its list price was $0.0095 per run against $0.0076 (curated) and $0.0064 (no file).

The bloat had a second, unplanned cost. The handbook asks readers to "keep it up to date when you change how something works" and includes a generated module reference. In 16 of 20 bloated runs Haiku did as asked and edited CLAUDE.md, adding the new function to the reference or a log message to a table: 21 lines of churn that no task requested.

### A stronger model

To see whether a stronger model needs the file less, the 10 tasks ran once each on `claude-sonnet-5-5` in three arms. With no file, Sonnet 5.5 passed 70% of the checks (57 to 83), better than Haiku's 55%: it updated the changelog in all 10 runs. It still named tests the team's way in only 3 of 10 and put new errors in the right place in 3 of 5. With the curated file and with the bloated one it passed every check in every run, and every Sonnet run passed its functional tests. The bloat cost the same 48% extra on Sonnet ($0.124 against $0.084 per run with no file, and $0.095 curated), and 2 of 10 bloated runs edited the handbook. Ten runs per arm shows the pattern holds; it can't rank the two files.

### The file that silently didn't load

The first pilot showed no effect at all. The curated run ignored every rule, and its first request was the same size as the no-file run's. Asked to quote its project instructions without using tools, the model answered `NONE`. A run with `--debug-file` showed why:

```text
[CLAUDE.md] not loading .../scratchpad/ccw/runs/c03-probe2-327b126a/CLAUDE.md: it, or what it links to, is in a session's scratchpad, a folder laid out like one (claude/<project>/<session id>/scratchpad or claude/s/<12 digits>/scratchpad), or a folder named .artifact-work. To load it, move it out of that folder.
```

The lab's work folders sat inside a Claude Code session's scratch folder, and Claude Code 2.1.346 won't load instruction files from there, a rule the memory docs page doesn't mention. Moving the folders fixed it. The AGENTS.md pilot had looked fine only because the model happened to `cat AGENTS.md` after spotting it in `git ls-files`.

So before you judge whether Claude follows your CLAUDE.md, check that it loaded: `/context all` lists it under **Memory files**, and headless, the first request grows by the file's size. This prints that size:

```bash
claude -p "Reply OK." --output-format stream-json --verbose --max-turns 1 \
  | jq -s '[.[] | select(.type == "assistant")][0].message.usage
           | .input_tokens + .cache_read_input_tokens + .cache_creation_input_tokens'
```

Run it with the file in place and with it moved aside; the difference is what the file adds to every request.

### What this does and doesn't show

On one small Python repository, a short explicit list of rules took Claude Haiku 5.5 from about half of the house conventions to all of them, `/init` captured what the code already said, and the same rules lost a little inside a long file. It doesn't show the size of the effect on a large codebase, in other languages, or with files far beyond 9,000 tokens. Functional correctness sat at the ceiling in every arm, so it says nothing about whether a memory file makes code more correct. Ten tasks, two repeats (one for Sonnet), one day's model behavior.

Reproduce it with your own login (`claude`, then `/login`) or your own API key, which is then billed. The repository, tasks, hidden tests, the five memory files and the checkers are in [the lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code). All checks were scripts; no person reviewed the runs. The 100 Haiku runs had a combined list-price estimate of $0.74.

## When to use it and when not

Write a short project CLAUDE.md for every repository you use Claude Code in. The demo's 28 lines beat the 43 lines `/init` wrote and slightly beat the same rules inside 584 lines, at a fraction of the cost. Put in it what a new teammate would get wrong after reading the code.

- Use it for decisions with several plausible answers in the code: test naming, docstring style, where errors live. Logging, which the code made obvious, needed nothing.
- Use `/init` as a first draft. It describes what the code is, not what it should be: keep its commands, add the rules only you know, and name the old patterns not to copy.
- Use `.claude/rules/` with `paths:` when a rule matters in one folder, such as the legacy module here. It loads only when Claude touches that folder.
- Use a skill (Part 6) for procedures that run sometimes, such as a release checklist; Claude sees its one-line description in every session and the full text only when it is needed.
- Don't use CLAUDE.md for rules that must never break. The docs are explicit that it is context, not enforcement, and the demo's best arm still relies on a model choosing to comply. A hook (Part 8) or a deny rule (Part 5) runs every time.
- Don't paste in what Claude can derive, such as layouts and module references. The bloated file's module reference added nothing and pulled the agent into editing it.
- Watch for a stray `CLAUDE.md` in a parent folder, or a personal `CLAUDE.local.md` in a repository that relies on AGENTS.md: either one silently changes what loads.

If your team already keeps AGENTS.md for other agents, Claude Code reads it as is; the demo found no difference between the two names.

## Setup checklist

Everything below was checked against the 2.1.346 docs pages cited in Further reading.

1. Generate a starting file, then cut it down. In the project folder run `claude`, then `/init`. Keep the commands; delete anything Claude can read from the code; add the rules it can't infer.

2. Write the rules as checkable lines. A project `CLAUDE.md` in the shape of the one that worked in the demo:

```markdown
# <project name>

## Commands
- Run all tests: `python -m pytest -q`
- Run one file: `python -m pytest -q tests/test_cart.py`

## House conventions (apply to every change)
- Money: amounts are `app.money.Money` (integer cents). Never float.
- Logging: `log = get_logger(__name__)` from `app.log`. Never print().
- Errors: new error types go in `app/errors.py` and subclass `AppError`.
- Changelog: every behavior change adds a line under `## Unreleased` in CHANGES.md.
- Tests: `tests/test_<module>.py`, named `test_<module>_<behavior>`.

## Gotchas
- `app/legacy/` is live but its patterns are old: don't copy them.
```

3. Keep personal notes out of git:

```bash
echo "CLAUDE.local.md" >> .gitignore
```

4. Scope folder-specific rules with a `paths:` rule in `.claude/rules/legacy.md` (the example in the rules section above), so they cost nothing elsewhere.

5. Choose how AGENTS.md is read. To read both files, put this in `~/.claude/settings.json` (project settings files are ignored for this key):

```json
{
  "pluginConfigs": {
    "cc-plugin-agents-md@builtin": {
      "options": { "instructionFiles": "claude-md-and-agents-md" }
    }
  }
}
```

6. Skip other teams' files in a monorepo, and turn auto memory off for a project if you don't want it, in `.claude/settings.local.json` or `.claude/settings.json`:

```json
{
  "claudeMdExcludes": ["**/other-team/CLAUDE.md"],
  "autoMemoryEnabled": false
}
```

7. Check that the file loaded. Interactively: `/context all` and look under **Memory files**, or `/memory`. Headless, ask the model, as the demo's probe did:

```bash
claude -p "Without using any tools: quote the first heading of your project instructions, or answer NONE."
```

For the reason a file was skipped, write a debug log and search it:

```bash
claude --debug-file /tmp/claude-debug.log -p "hi"
grep "\[CLAUDE.md\]" /tmp/claude-debug.log
```

8. Audit now and then: `/doctor prompt-audit` (2.1.283 or later) flags stale paths and contradictions across CLAUDE.md, rules and AGENTS.md.

## In the real world

The guidance from Anthropic is consistent across its docs. The [memory page](https://code.claude.com/docs/en/memory) recommends a target of under 200 lines per CLAUDE.md because "longer files consume more context and reduce adherence", and the [best practices page](https://code.claude.com/docs/en/best-practices) says the work after `/init` "is mostly removing lines". Its example CLAUDE.md is a dozen lines: three commands, two conventions and one gotcha. The [context window page](https://code.claude.com/docs/en/context-window) uses an illustrative 1,800 tokens for a project CLAUDE.md in its example session, next to 680 for auto memory and 320 for a user file. The demo's three files measured 722, 1,407 and 9,352 tokens.

AGENTS.md is the cross-tool version of the same idea. The [agents.md](https://agents.md/) site, which maintains the format, says it is "used by over 60k open-source projects" and lists Codex, Jules, Aider, goose, opencode, Zed and VS Code among the tools that read it; that count is the site's own. Claude Code reads it natively from 2.1.277, and opencode falls back to CLAUDE.md when no AGENTS.md exists, so a repository can serve both with one file and an `@AGENTS.md` import.

For teams, the managed policy file (or the `claudeMd` key in managed settings) puts the same instructions on every machine, paired with managed `permissions.deny` rules for what must be enforced. The memory docs sum up the split: "Settings rules are enforced by the client regardless of what Claude decides to do. CLAUDE.md instructions shape Claude's behavior but are not a hard enforcement layer."

## Common misconceptions

- **"CLAUDE.md is configuration, so Claude Code enforces it."** It is text in the conversation, delivered as a user message after the system prompt. The model follows it most of the time: in the demo the curated text missed one check in 20 runs when saved as AGENTS.md, and the 584-line version missed checks in 4 of 20. Hooks and permission rules are the enforcement layer.
- **"`/init` gives you a finished CLAUDE.md."** It gives you an accurate description of the code. In the demo it lifted adherence from 55% to 65%, almost all of it from one rule it could read off `CHANGES.md`. The rules worth writing down are the ones it can't see.
- **"More detail is safer."** The 584-line file followed slightly worse than 28 lines of the same rules, cost 48% more per run than no file, and drew the agent into maintaining it. Imports don't help either: an `@`-imported file loads in full with the file that imports it.
- **"Claude Code ignores AGENTS.md."** Since 2.1.277 it reads AGENTS.md whenever there is no CLAUDE.md in the working folder or above, and the demo measured the same adherence either way. The catch is that any CLAUDE.md or CLAUDE.local.md on the path switches AGENTS.md off by default.
- **"If my file is there, it's loaded."** A parent folder, an exclusion pattern, a deny rule, or (as the demo found) a scratch folder can change what loads. Check `/context all` or the first request's size before you debug the rules themselves.

## Key takeaways

- A memory file earns its place by saying what the code can't: in this demo, a 28-line CLAUDE.md took Claude Haiku 5.5 from following 55% of the house rules to 100%, for 722 tokens per request.
- `/init` writes down what the code already shows. Use its output as a draft, then add the decisions only your team knows and the old patterns not to copy.
- Length costs twice: the same rules in 584 lines followed slightly less often, cost 48% more per run, and the agent kept editing the handbook.
- AGENTS.md works in Claude Code as long as no CLAUDE.md sits on the path; the same text scored the same either way.
- Always check that the file loaded. A one-line probe, `/context all` or the first request's token count catches the silent failures.

## What's next

Every line of CLAUDE.md lives in the context window next to your conversation, tool results and the files Claude reads. Part 4 opens that window up: what fills it, how `/context`, `/clear` and `/compact` work, how sessions resume, and how prompt caching keeps long sessions affordable, measured on a chain of real bug fixes in one repository.

## Further reading

- [How Claude remembers your project (Claude Code docs)](https://code.claude.com/docs/en/memory): the reference for CLAUDE.md locations, load order, imports, `.claude/rules/`, AGENTS.md and auto memory.
- [Best practices for Claude Code (Claude Code docs)](https://code.claude.com/docs/en/best-practices): what belongs in CLAUDE.md, and when a rule should be a hook instead.
- [Explore the context window (Claude Code docs)](https://code.claude.com/docs/en/context-window): what loads before you type and what survives compaction.
- [Extend Claude Code (Claude Code docs)](https://code.claude.com/docs/en/features-overview): when to use CLAUDE.md, rules, skills, hooks or MCP.
- [Commands (Claude Code docs)](https://code.claude.com/docs/en/commands): `/init`, `/memory`, `/context` and `/doctor`.
- [Claude Code 101 (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-101): includes a lesson on the CLAUDE.md file.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): its module "A CLAUDE.md That Follows" covers writing a lean file that Claude follows.
- [AGENTS.md](https://agents.md/): the open format and the list of agents that read it.
- [Rules (opencode docs)](https://opencode.ai/docs/rules/): how opencode loads AGENTS.md and falls back to CLAUDE.md.
