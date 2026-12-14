---
title: "Skills and Slash Commands: Teaching Claude Code a Procedure"
description: "How Claude Code skills load and trigger, the slash commands it ships, and a release-checklist skill measured in 168 runs: triggers, steps followed, tokens."
slug: "claude-code-skills"
category: "coding-agents"
tags: ["claude-code", "agents", "tool-use", "evals", "cost"]
series: "claude-code"
seriesOrder: 6
pubDate: 2026-12-11
updatedDate: 2026-12-13
---

## TL;DR

A skill is a folder with a `SKILL.md` file: a short description Claude Code shows the model in every session, and instructions it loads only when the description matches the task. This part covers the built-in slash commands, how skills are written and where they live, how custom commands were merged into them, and the open standard behind them. The demo gave Claude Haiku 5.5 a seven-step release checklist for a small Python library as a skill, as the same skill with a vague description, as CLAUDE.md text, and not at all. With the skill or the CLAUDE.md text it passed all 8 checks in 20 of 20 runs; with nothing it passed 69% and never all 8. The skill added about 90 tokens to every request until it was used, the CLAUDE.md text about 595. A vague description still triggered 20 of 20 times because the name said "release"; with a vague name as well, Haiku triggered it 8 times in 10. One small repository, one procedure and 10 prompts of each kind put these trigger rates near a ceiling.

## Why it matters

Given no instructions, Claude Haiku 5.5 bumped the version and ran the tests in all 20 release runs, but never did the release the team's way. In 18 of 20 runs it renamed the `## Unreleased` heading instead of leaving an empty one, and it never put the release notes in the tag. With the same seven steps saved as a skill, it did all of them in 20 of 20 runs, and the steps cost 90 tokens per request until the moment they were needed.

[Part 3](/blog/claude-md-memory/) measured that a short CLAUDE.md gets house rules followed, at the price of sending the file with every request. A procedure you run once a week doesn't need to ride along on every request of every session. Anthropic's [skills docs](https://code.claude.com/docs/en/skills) put it this way: "Unlike CLAUDE.md content, a skill's body loads only when it's used, so long reference material costs almost nothing until you need it."

The catch is that the model decides when the skill is needed, and a description that doesn't make the match obvious leaves the procedure unused. [Agentic AI Part 5](/blog/context-engineering/) built just-in-time context into a hand-made agent; this part measures Claude Code's own version and how often it fires.

## The intuition

Think of a binder of procedures on a workshop shelf, with labels on the spines: "Release checklist", "Database migration", "Incident report". Nobody reads the binders every morning. When a job matches a label, someone takes that binder down and follows it. A skill is one binder, and its `description` is the spine label. CLAUDE.md is a note taped to the monitor and read in full before every task.

The analogy breaks in two places. Claude picks the binder from the label alone, so a vague label can leave a good procedure unused. And once a binder is open it stays open: the docs say the skill's text "enters the conversation as a single message and stays there across later turns", so it costs tokens on every later request in that session.

## Slash commands: built-in, bundled and your own

A slash command is anything you type at the start of a message after a `/`. As of Claude Code 2.1.346 (December 2026), the [commands reference](https://code.claude.com/docs/en/commands) lists 127 entries, of two kinds. Most are built-in commands with behavior coded into the CLI, such as `/clear` and `/model`. Twenty-six are marked **Skill**: bundled skills, prompts handed to Claude and written the way you would write your own. One, `/deep-research`, is a bundled workflow.

The commands page groups them by the moment you need them:

| Job | Commands |
|---|---|
| First session in a repo | `/init`, `/memory`, `/mcp`, `/permissions`, `/agents` |
| During a task | `/plan`, `/model`, `/effort`, `/context`, `/compact`, `/btw` |
| Running work in parallel | `/tasks`, `/background`, `/batch` (a skill) |
| Before you ship | `/diff`, `/code-review` (a skill, alias `/review`), `/security-review` |
| Between sessions | `/clear`, `/resume`, `/branch`, `/fork`, `/teleport`, `/remote-control` |
| When something is wrong | `/rewind`, `/doctor` (a skill), `/debug` (a skill), `/feedback` |
| Managing skills | `/skills`, `/skill-doctor`, `/reload-skills` |

[Part 2](/blog/claude-code-workflow/), Part 3 and [Part 4](/blog/claude-code-context/) covered `/plan`, `/rewind`, `/init`, `/memory`, `/context`, `/clear` and `/compact`; this part is about the prompt-based kind you can write yourself. A command counts only at the start of a message, and the text after it becomes its arguments. At the terminal you can stack up to six skills in one message; through `claude -p` (headless mode) or the Agent SDK, Claude Code loads only the first.

## What a skill is made of

A `SKILL.md` file holds YAML frontmatter (settings between two `---` lines) and then Markdown instructions. The folder name becomes the command, so `.claude/skills/release-checklist/SKILL.md` runs as `/release-checklist`, and Claude can start it on its own through a tool named `Skill` when your request matches the description. The skills docs list where Claude Code looks:

| Location | Path | Loads in |
|---|---|---|
| Enterprise | `.claude/skills/<name>/SKILL.md` in the managed settings directory | Every user on machines your organization manages |
| Personal | `~/.claude/skills/<name>/SKILL.md` | All your projects on this machine |
| Project | `.claude/skills/<name>/SKILL.md` | This repository, for everyone who clones it |
| Nested | `<subdir>/.claude/skills/<name>/SKILL.md` | Sessions started there, or once Claude works on files there |
| Plugin | `<plugin>/skills/<name>/SKILL.md` | Wherever the plugin is on, as `/plugin-name:skill-name` |

When two share a name, enterprise beats personal and personal beats project; plugin skills are prefixed, so they never clash. Project skills load from the starting folder and every parent up to the repository root. With the sandbox from Part 5 on, nested skills don't load when Claude works in their folder, so start Claude Code there instead.

### The frontmatter

Every field is optional, and the docs recommend only `description`, "so Claude knows when to use the skill". The ones you will reach for:

| Field | What it does |
|---|---|
| `name` | The command name; defaults to the folder name |
| `description` | What the skill does and when to use it. With `when_to_use`, cut at 1,536 characters in the listing |
| `when_to_use` | Extra trigger phrases, appended to the description |
| `disable-model-invocation` | `true`: only you can start it, and its description leaves the model's context |
| `user-invocable` | `false`: only Claude can start it; hidden from the `/` menu |
| `allowed-tools` | Tools usable without asking while the skill runs, such as `Bash(git commit *)` |
| `model`, `effort` | Model when you type `/name`, and effort for the rest of the turn |
| `context`, `agent` | `context: fork` runs the skill as a separate subagent of type `agent` |
| `arguments`, `argument-hint` | Named arguments and an autocomplete hint |
| `paths` | Glob patterns that limit when the skill activates |

Spelling matters: Claude Code "ignores a field it doesn't recognize without reporting an error", and frontmatter that fails to parse leaves a skill that `/name` can run but Claude can't match. `claude plugin validate .claude/skills` finds the broken ones.

The body can use `$ARGUMENTS` (or `$0`, `$1`, or named arguments) for what follows the command, `${CLAUDE_SKILL_DIR}` for files bundled with the skill, and a line such as `` !`git diff HEAD` ``, which runs before Claude sees the text and is replaced by its output. Your permission rules apply to that command: a deny match aborts the whole skill, and `disableSkillShellExecution` turns the feature off.

### Commands merged into skills

Commands used to be Markdown files in `.claude/commands/`, and the docs now say "custom commands have been merged into skills". A file at `.claude/commands/deploy.md` still works as `/deploy`, takes the same frontmatter except `name` and `paths`, and Claude can start it on its own unless you set `disable-model-invocation: true`. A subfolder becomes a prefix (`.claude/commands/frontend/component.md` is `/frontend:component`), and a skill with the same name wins. Move a command into a skill folder when it needs supporting files such as scripts, templates and reference documents.

## How a skill loads: progressive disclosure

Progressive disclosure means loading information in layers, each only when it is needed. Anthropic's [engineering post on Agent Skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) (October 2025) describes three levels: the name and description of every installed skill, at startup; the body of `SKILL.md`, when Claude judges the skill relevant; and other files in the skill folder, read only if the task needs them. The post calls this "the core design principle that makes Agent Skills flexible and scalable."

![Flowchart of how a Claude Code skill loads. When a session starts, a skill listing with the name and description of each skill is sent. After your prompt, if a description matches the task, Claude calls the Skill tool; if not, Claude works without it. Typing /name also loads the skill directly. Either way the skill body joins the conversation, bundled files are read only if needed, and Claude follows the steps.](/diagrams/c06-skill-loading.svg "How a skill loads in Claude Code 2.1.346: the listing at startup, the body on a match or a typed command, extra files on demand.")

The listing is capped at 1% of the context window by default (`skillListingBudgetFraction`). Past that, Claude Code keeps every name but drops the descriptions of the least-used skills first, so a crowded setup can lose the keywords Claude matches on.

The body arrives through the `Skill` tool. In the demo's transcripts, Claude calls `Skill` with `{"skill": "release-checklist"}`, the tool returns `Launching skill: release-checklist`, and a new message follows with the skill's folder path and its full body. Invoking the same skill again with identical content adds a short note instead of a second copy. After auto-compaction (Part 4), Claude Code re-attaches the most recent invocation of each skill, keeping the first 5,000 tokens of each within a combined 25,000-token budget, so the steps that matter most belong at the top.

### Who starts a skill, and where it runs

`disable-model-invocation: true` is for procedures with side effects; in the docs' words, "You don't want Claude deciding to deploy because your code looks ready." `user-invocable: false` is for background knowledge that makes no sense as a command. The `skillOverrides` setting does either without editing the file, and permission rules (Part 5) work too: `Skill(deploy *)` in `deny` blocks one skill, and denying `Skill` blocks all of them.

`allowed-tools` pre-approves tools for the turn in which the skill was invoked. Claude Code applies a project skill's `allowed-tools` "even in a `-p` run in a folder you've never trusted", so read the skills in a repository you clone before running Claude Code there.

`context: fork` runs the skill as a subagent (Part 7) whose prompt is the skill's body; it doesn't see your conversation. By default a forked skill runs in the background and reports back when done. With `-p` or the Agent SDK, Claude Code waits for it.

### Bundled skills and the open standard

Claude Code ships its own skills, among them `/code-review`, `/simplify`, `/batch`, `/debug`, `/loop`, `/doctor`, `/verify` and `/run`. The init event of every headless session in the demo listed 21 bundled entries, and `disableBundledSkills` removes them. `/skill-doctor` reports each of your skills' context cost and use. On 2.1.286 or later, Claude's built-in commit instructions tell it to run a project skill named `verify` or `simplify` before each commit.

Anthropic published the format as an open standard on December 18, 2025; the [specification](https://agentskills.io/specification) lives at agentskills.io. It requires `name` (up to 64 lowercase letters, digits and hyphens, matching the folder) and `description` (up to 1,024 characters), and allows `license`, `compatibility`, `metadata` and an experimental `allowed-tools`. Claude Code accepts those plus its own extensions. A skill you upload to claude.ai or the Skills API must stick to the standard's six fields, or the upload fails.

## Try it

Does a skill trigger when it should, stay quiet when it shouldn't, and get followed, compared with the same text in CLAUDE.md? The demo used the series lab from [Part 1](/blog/how-claude-code-works/): headless `claude -p` sessions on Claude Code 2.1.346, on a Claude subscription login, isolated from the machine owner's settings, with the sandbox on in all 168 runs. Each run allowed Bash with a `permissions.allow` rule, as Parts 2 and 4 did, and commands still ran inside the sandbox. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge.

### The repository and the checklist

The repository is Part 3's shopbill library (31 tests), plus a `docs/` folder, a `scripts/check_docs.py` link-and-version check that the README mentions, and three real entries under `## Unreleased` in `CHANGES.md`. The AI writing agent wrote the library, the additions and the checklist. The checklist has seven steps: pick the version (patch if none is named); set it in `pyproject.toml`, `app/__init__.py` and `docs/install.md`; move the changelog entries under a dated heading, leaving an empty `## Unreleased` above; run the tests; run the docs check; commit as `Release X.Y.Z` and create an annotated tag whose message lists the new entries; report. A script checks 8 things after each run from the files, the git history and the transcript's commands. The tag-notes step was added after the pilot runs, because the first list held nothing the model couldn't guess.

The arms put the same text in different places:

| Arm | Where the seven steps live | Description Claude sees at startup |
|---|---|---|
| Precise skill | `.claude/skills/release-checklist/SKILL.md` | "Release checklist for shopbill. Bumps the version everywhere, ... Use when the user asks to cut, prepare, ship, tag or publish a release, or to bump the version for one." |
| Vague description | Same folder and name | "Helper for shopbill maintenance tasks." |
| Vague name too | `.claude/skills/shopbill-maint/SKILL.md` | "Helper for shopbill maintenance tasks." |
| CLAUDE.md | The project `CLAUDE.md`, under "When the user asks to cut, prepare, ship or tag a release" | (the whole text, every request) |
| No instructions | Nowhere | Nothing |

Ten prompts should trigger the skill, phrased the way people ask ("Cut a release.", "Let's get shopbill 0.4.1 out the door.", "Finalize the changelog and version number for the 0.5.0 release."). Ten near-misses shouldn't: they share words with it ("What version is this, and what's waiting to be released?", "Rename `Inventory.release()` to `release_units()`", "Run the docs check and fix anything it reports"). The [agentskills.io guide to descriptions](https://agentskills.io/skill-creation/optimizing-descriptions) recommends this mix, "8-10 that should trigger and 8-10 that shouldn't", and calls near-misses "the most valuable negative test cases". A run counted as triggered when its transcript held a `Skill` tool call for this skill.

Model `claude-haiku-5-5`, default effort, `acceptEdits` permission mode, 2 repeats: 80 should-trigger runs across four arms, 40 near-miss runs on the two `release-checklist` arms, and 10 runs (one repeat) for the vague-name arm.

### Results

![Bar chart with two panels for Claude Haiku 5.5 on 10 release prompts. Left: share of the 8 checklist checks passed per run, mean with 95% confidence interval. Skill with a precise description 100% (triggered 20 of 20), skill with a vague description 100% (20 of 20), vague name and description 95% (triggered 8 of 10), the same steps in CLAUDE.md 100%, no instructions 69%. Right: tokens each arm adds to every request: 90, 24, 34, 595 and 0.](/diagrams/c06-skill-results.svg "Checklist steps followed and startup tokens, by where the checklist lives (Claude Haiku 5.5, Claude Code 2.1.346).")

| Arm | Triggered on release prompts | Near-miss triggers | Checks passed (95% CI) | All 8 checks | Turns | List price per run |
|---|---|---|---|---|---|---|
| Precise skill | 20 of 20 | 0 of 20 | 100% | 20 of 20 | 10.2 | $0.0051 |
| Vague description | 20 of 20 | 0 of 20 | 100% | 20 of 20 | 11.1 | $0.0053 |
| Vague name too | 8 of 10 | not run | 95% (85 to 100) | 9 of 10 | 11.4 | $0.0060 |
| CLAUDE.md | (always loaded) | not run | 100% | 20 of 20 | 9.3 | $0.0055 |
| No instructions | (nothing to trigger) | not run | 69% (64 to 74) | 0 of 20 | 10.7 | $0.0066 |

The 95% interval on 20 of 20 is 84% to 100% (Wilson), and on 0 of 20 it is 0% to 16%; intervals on the mean check share are bootstrap intervals over runs. Paired by prompt and repeat, the precise skill beat no instructions by 31 points (26 to 36), and in all 20 pairs only the skill run passed every check (exact McNemar test, p < 0.001). The skill and CLAUDE.md arms scored the same, so the demo can't rank the two placements on adherence.

Without instructions, Haiku got the inferable parts right. It updated all three version strings in 19 of 20 runs (the README pointed at the docs check, which fails on a stale version) and ran the tests and docs check every time. It missed what only the team knows: it left an empty `## Unreleased` heading in only 2 of 20 runs and never wrote release notes into a tag. In 5 runs it read "prepare" or "finalize" as "don't commit" and stopped before the commit and tag, a fair reading of those prompts.

### Triggering

The vague description did not hurt, because the listing shows the name `release-checklist` next to it: Haiku called the skill on all 20 release prompts. Renamed `shopbill-maint`, with the same description, it triggered on 8 of 10 (49% to 94%). Of the two misses, "We're ready to tag the next minor version" found the skill file while exploring the repository, read it with `cat` and followed it all, and "Finalize the changelog and version number for the 0.5.0 release" never looked, passing 4 of 8 checks. Claude Sonnet 5.5 triggered the vague-name skill on all 10 prompts, at about $0.075 a run against Haiku's $0.006.

No near-miss prompt triggered either skill: 0 of 20 for each on Haiku and 0 of 10 for the precise skill on Sonnet, and none bumped a version, rolled the changelog or created a tag. Six near-miss runs (five on Haiku, one on Sonnet) did read `SKILL.md` with a shell command, to answer "what's waiting to be released?" or to see how the docs check is meant to run: the skill worked as reference text without being invoked.

### What it costs in tokens

Each figure is a session's first-request size minus the no-instructions session's for the same prompt:

| What | Tokens |
|---|---|
| Precise skill, listed but unused | +90 per request (68 to 111) |
| Vague description | +24 per request |
| Skill with `disable-model-invocation: true` | +21 in a one-prompt probe, within run-to-run noise of about 20 |
| Same skill with a 200-line appendix added to its body | +116 in a one-prompt probe, against +97 for the plain skill in the same probe |
| Same steps in CLAUDE.md | +595 per request (577 to 621) |
| Loading the skill (the `Skill` call, once) | about 620 (577 to 654), then carried on later requests |
| Loading the skill with the 200-line appendix | 3,680 |

The body's size showed up only when the skill was used. In a session that releases, the skill ends up carrying about what CLAUDE.md carries, since the loaded body stays in the conversation; the saving is in every other session, 90 tokens instead of 595 per request. The release runs also cost less with instructions than without ($0.0051 against $0.0066 per run), because Haiku explored less when told what to do.

### Three probes

A typed `/release-checklist 0.4.1` works headless: the body went into the first request (+591 tokens) and the run passed 8 of 8. The same file saved as `.claude/commands/release-checklist.md` appeared among the init event's slash commands, though not in its skills list, and Haiku still invoked it through the `Skill` tool on "Cut a release." (8 of 8). With `disable-model-invocation: true`, "Cut a release." didn't invoke it, and the run passed 6 of 8, like the no-instructions arm. One run each: they confirm documented behavior, nothing more.

### What this does and doesn't show

On one small repository with one seven-step procedure, a skill was followed as well as the same text in CLAUDE.md at a sixth of the standing token cost, and it triggered on every release prompt while its name or description said what it was for. The trigger results sit near the ceiling: 10 prompts of each kind, most of them mentioning a release, in one repository. They don't show how triggering holds up with dozens of skills competing for the listing, with descriptions cut by the budget, or with requests that need the procedure without naming it. The AI writing agent that ran the test chose the checklist, and its last step, after pilots.

Reproduce it with your own login (`claude`, then `/login`) or your own API key, which is then billed. The repository, the arm files, the prompts and the checker are in [the lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code). All grading was by script, with no human review. The 148 Haiku runs (including 6 pilots and 11 probes) had a combined list-price estimate of $0.74, and the 20 Sonnet runs $1.39.

## When to use it and when not

The [features overview](https://code.claude.com/docs/en/features-overview) separates the extensions by when each loads and who decides that it runs. With Parts 3 and 4 and this demo:

| You have | Put it in | Why |
|---|---|---|
| A rule every task needs ("money in integer cents") | CLAUDE.md | Loads every session; Part 3's 28-line file was followed in 20 of 20 runs |
| A procedure you run sometimes (release, migration, incident write-up) | A skill | Only about 90 tokens of description load until it is needed |
| Long reference material (an API guide, a schema) | A skill with supporting files | Body and files load on demand; the startup cost stays the same |
| A side effect only you should start (deploy, publish) | A skill with `disable-model-invocation: true` | Claude can't start it, and its description leaves the context |
| Something that must happen every time (format, block a command) | A hook (Part 8) | Runs on its event whether or not Claude agrees |
| Work that reads a lot and returns a little | A subagent (Part 7) or a skill with `context: fork` | Runs in its own context window; only the result comes back |

- Name the skill after the job. In this demo the name alone carried the trigger when the description said nothing.
- Write the description as a trigger: what it does, then "Use when..." with the words people type. It matters most when the name is generic or the listing is crowded.
- Don't make a skill for a rule that applies to every task; it belongs in CLAUDE.md, where the model can't skip loading it.
- Don't rely on a skill, or CLAUDE.md, for something that must never be skipped: the features overview calls an instruction in either "a request, not a guarantee", and the vague-name arm's misses show the model deciding.
- Keep the body short and the critical steps first. Once loaded it is re-sent on every later request, and compaction keeps only its first 5,000 tokens.

## Setup checklist

Everything below was checked against the 2.1.346 docs pages in Further reading and `claude --help`.

1. Create a project skill and commit it so the team gets it:

```bash
mkdir -p .claude/skills/release-checklist
# write .claude/skills/release-checklist/SKILL.md (step 2), then:
git add .claude/skills && git commit -m "Add release-checklist skill"
```

2. Write the description as a trigger, not a title: what it does, then "Use when..." with the words people actually type. The demo's precise version:

```markdown
---
name: release-checklist
description: Release checklist for shopbill. Bumps the version everywhere, rolls the changelog, runs the tests and the docs check, then commits and tags. Use when the user asks to cut, prepare, ship, tag or publish a release, or to bump the version for one.
---

# Release checklist

Follow every step, in order. Stop and report if a step fails.

1. Choose the new version. ...
```

3. For a procedure with side effects that only you should start, take it out of Claude's hands and pre-approve exactly the commands it runs, for the turn it runs in:

```markdown
---
name: release-checklist
description: Cut a shopbill release.
disable-model-invocation: true
allowed-tools: Bash(python -m pytest *) Bash(python scripts/check_docs.py) Bash(git add *) Bash(git commit *) Bash(git tag *)
---
```

4. Turn an old command into a skill when it needs supporting files; the command name stays the same:

```bash
mkdir -p .claude/skills/deploy
git mv .claude/commands/deploy.md .claude/skills/deploy/SKILL.md
```

5. Hide or collapse skills you didn't write, in `.claude/settings.local.json` (the `/skills` menu writes this for you), and give the listing more room if you have many skills:

```json
{
  "skillOverrides": { "legacy-context": "name-only", "deploy": "off" },
  "skillListingBudgetFraction": 0.02
}
```

6. Check what loaded and what it costs: `/skills` lists skills (press `t` to sort by tokens), `/context` shows the Skills row, `/skill-doctor` reports per-skill cost and use, and `claude plugin validate .claude/skills` finds frontmatter that doesn't parse. Headless, the init event names every skill:

```bash
claude -p "Reply OK." --output-format stream-json --verbose --max-turns 1 \
  | jq -c 'select(.type == "system" and .subtype == "init") | .skills'
```

7. Test triggering as the demo did: prompts that should run the skill and near-misses that shouldn't, each in a fresh session, counting `Skill` tool calls in the stream-json output. For a no-skill baseline, set it to `"off"` in `skillOverrides`.

## In the real world

The [skills docs](https://code.claude.com/docs/en/skills) suggest keeping `SKILL.md` under 500 lines and moving reference material to separate files, and the [agentskills.io specification](https://agentskills.io/specification) budgets "~100 tokens" for a skill's name and description and recommends under 5,000 tokens for the body. The demo's description measured 90 tokens and its body about 620.

The engineering post that introduced skills used a PDF skill as its example: `SKILL.md` points to `forms.md` and `reference.md`, and a bundled Python script extracts form fields, which Claude "can run ... without loading either the script or the PDF into context." The post says skills work across Claude.ai, Claude Code, the Agent SDK and the Developer Platform, and that "the amount of context that can be bundled into a skill is effectively unbounded." Its security warning applies to any skill you install: "malicious skills may introduce vulnerabilities ... or direct Claude to exfiltrate data and take unintended actions. We recommend installing skills only from trusted sources."

To check your own skills, the docs describe the loop this demo ran with its own scripts: realistic prompts in fresh sessions, with and without the skill, measuring "whether Claude invokes it on the prompts it should, and whether the output matches what you expect when it does". The `skill-creator` plugin and `claude plugin eval` automate it, including generated should-trigger and near-miss prompts. Anthropic's June 2026 post [Steering Claude Code](https://claude.com/blog/steering-claude-code-skills-hooks-rules-subagents-and-more) compares the places an instruction can live.

## Common misconceptions

- **"Skills are just slash commands with a new name."** A command file in `.claude/commands/` still works, but a skill can also carry scripts and reference files and run as a forked subagent, and Claude starts it from its description: 20 of 20 times in the demo, with no one typing the command.
- **"A big skill makes every session slower and pricier."** Only the description loads at startup. A 200-line appendix left the startup cost at about 100 tokens and cost 3,680 tokens only in the session that used the skill.
- **"The description is everything."** It is what the model matches on, but the name is listed too. A vague description under the name `release-checklist` triggered 20 of 20 times; the same description under `shopbill-maint` triggered 8 of 10.
- **"If a skill triggered, it worked."** Triggering only means it loaded. The docs say "seeing a skill trigger tells you Claude found it, not that it did what you intended", so check the output, as the demo's eight checks did.
- **"Putting the procedure in CLAUDE.md is the safe choice."** It was followed equally well here, and it cost about 595 tokens on every request of every session, including every session that never cuts a release.

## Key takeaways

- A skill is a `SKILL.md` with a description that loads every session and a body that loads only when used; in the demo that was about 90 tokens per request against 595 for the same steps in CLAUDE.md.
- Written down either way, a seven-step release checklist took Claude Haiku 5.5 from 69% of the steps, and never the full list, to all 8 checks in 20 of 20 runs.
- Claude matched on the name as well as the description: a vague description still triggered every time under a clear name, and a vague name and description together missed 2 of 10.
- No near-miss prompt triggered the skill in 50 runs, so a precise description didn't make it fire on everything that mentioned a release.
- Use skills for procedures and reference material, CLAUDE.md for rules every task needs, `disable-model-invocation` for side effects, and hooks for anything that must never be skipped.

## What's next

A skill with `context: fork` already hands its work to a separate agent with its own context window. Part 7 goes all the way: the built-in Explore and Plan subagents, custom agents in `.claude/agents/`, and what delegating a codebase question to a subagent saves in main-context tokens, and what it costs in total.

## Further reading

- [Extend Claude with skills (Claude Code docs)](https://code.claude.com/docs/en/skills): the reference for `SKILL.md`, locations, frontmatter, progressive loading, forked skills and evaluation.
- [Commands (Claude Code docs)](https://code.claude.com/docs/en/commands): every built-in command and bundled skill.
- [Extend Claude Code (Claude Code docs)](https://code.claude.com/docs/en/features-overview): when to use CLAUDE.md, skills, subagents, hooks or MCP, and what each costs in context.
- [Settings reference (Claude Code docs)](https://code.claude.com/docs/en/settings-reference): `skillOverrides`, `skillListingBudgetFraction`, `disableBundledSkills` and `disableSkillShellExecution`.
- [Equipping agents for the real world with Agent Skills (Anthropic Engineering, 2025)](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills): the design and the three levels of progressive disclosure.
- [Introduction to agent skills (Anthropic Academy)](https://anthropic.skilljar.com/introduction-to-agent-skills): Anthropic's free course on writing, configuring, sharing and troubleshooting skills in Claude Code.
- [Steering Claude Code: when to use CLAUDE.md, skills, hooks, and subagents (Anthropic, 2026)](https://claude.com/blog/steering-claude-code-skills-hooks-rules-subagents-and-more): a comparison of where instructions can live.
- [Agent Skills specification (agentskills.io)](https://agentskills.io/specification) and [Optimizing skill descriptions](https://agentskills.io/skill-creation/optimizing-descriptions): the open format, and a method for testing triggers with should-trigger and near-miss prompts.
