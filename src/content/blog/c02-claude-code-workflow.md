---
title: "The Claude Code Workflow: Explore, Plan, Code, Verify"
description: "Plan mode, specific prompts, a check to run, Esc and /rewind, measured: 23 real bugs, five ways to ask, 138 headless Claude Code runs on Haiku 5.5."
slug: "claude-code-workflow"
category: "coding-agents"
tags: ["claude-code", "agents", "evals", "cost"]
series: "claude-code"
seriesOrder: 2
pubDate: 2026-12-03
updatedDate: 2026-12-13
---

## TL;DR

The workflow Anthropic's docs have taught for Claude Code is explore, plan, code, verify, commit. This part explains the controls for each step as of Claude Code 2.1.346 (plan mode, specific prompts, checks, `Esc`, `/rewind` and checkpoints, commits) and measures three of them on 23 real Python bugs with Haiku 5.5, one run per task in five arms. Every arm resolved 91% to 100%, so the differences in resolved rate are within noise; the ceiling, one model and a small task set are the main caveats. Cost and behavior did move: the full bug report was 16% cheaper than its one-line title, asking for a failing test first added 18% to 26%, plan mode added 62%, and Claude ran the tests in all 115 runs, asked or not. The bugs it missed were ones where the title left a question open that neither a plan nor a self-written test answered. On a harder follow-up set of 11 real fixes with shorter reports, two runs each, the plain full-issue prompt resolved 77%, a failing test first 73% and plan mode 64%, again within noise, at 2.9 and 1.7 times the plain prompt's cost.

## Why it matters

Claude Code wrote a failing test, fixed the code, watched the test pass and reported 522 tests passing. The hidden tests still failed: with only the bug's title to go on, Claude had fixed a different bug from the one the report described.

That run is one of 138 in this article's demo, all on Claude Code 2.1.346 with Haiku 5.5. Telling Claude to run the tests changed little, because it ran them in all 115 sessions compared. Asking for a plan first cost 62% more per task. Giving it the full bug report instead of the title saved 16% and fixed both bugs the title-only runs missed.

The [best practices page](https://code.claude.com/docs/en/best-practices) now says that in most cases "your first plain prompt in a fresh session already does the right thing". The question is which parts of the classic workflow still pay, and what each costs. [Agentic AI Part 8](/blog/coding-agents/) built the benchmark used here and [Agentic AI Part 4](/blog/agent-self-correction/) measured test feedback in a hand-built agent; this part drives the real tool.

## The intuition

Think of a contractor fixing a leak in a house they have never seen. A useful request says where the water shows up and how you will know it is fixed ("the stain on the kitchen ceiling stops growing after a shower"). A good contractor looks around before opening a wall, explains the plan for a big job, runs the water before calling it done, and leaves a note of what changed. If they start on the wrong wall, you say so at once.

Claude Code's workflow maps onto that: explore, plan, code, verify, commit. Your controls are the contractor's: how much you say up front, whether you ask for a plan, what check must pass, and when you interrupt.

The analogy breaks in two places. Given a one-line request, Claude fixes the leak it finds and stops, even if you meant a different one; only a check that encodes your leak catches that. And a code change is cheap to undo: Claude Code keeps checkpoints of its own edits, so undoing a wrong turn takes one `/rewind`.

## Step 1: explore and plan with plan mode

A permission mode is the setting that decides which actions Claude Code may take without asking you first. Plan mode is the one built for the first two phases. In the words of the [permission modes page](https://code.claude.com/docs/en/permission-modes), "Claude reads files, runs shell commands to explore, and writes a plan. Edits through Claude's file tools are usually blocked until you approve the edit or the plan, but a shell command that runs during planning can change your files."

As of Claude Code 2.1.346 (December 2026) there are four ways in:

| How | What you type | When it fits |
|---|---|---|
| Cycle the mode | `Shift+Tab` until the status bar shows `⏸ plan mode on` | mid-session, before a bigger change |
| One prompt | `/plan fix the auth bug` | plan this task, then carry on as before |
| Start in it | `claude --permission-mode plan` | a session you know starts with research |
| Make it the default | `"permissions": {"defaultMode": "plan"}` in `.claude/settings.json` | a repo where every change gets a plan |

Interactive terminal sessions start in auto mode (since 2.1.283), so the first `Shift+Tab` goes to Manual, then `acceptEdits`, then plan. When the plan is ready you get three choices: **Yes, and use auto mode** (**Yes, auto-accept edits** where auto mode isn't available), **Yes, manually approve edits**, or **No, keep planning**. `Ctrl+G` opens the plan in your editor first. The plan is saved as a Markdown file in `~/.claude/plans` unless `plansDirectory` says otherwise, and `showClearContextOnPlanAccept` adds a choice that approves the plan and clears the conversation, so coding starts from the plan alone. During planning, a classifier model reviews shell commands if auto mode is available and `useAutoModeDuringPlan` is on (the default); otherwise anything outside the built-in read-only commands asks first.

Headless runs differ. In this article's `claude -p` runs, Claude reported that `ExitPlanMode` (the tool that presents a plan for approval) "isn't available in this session", saved the plan file and returned the plan as text. The [sessions page](https://code.claude.com/docs/en/sessions) says a `-p` run can present a plan for approval only with `--permission-prompt-tool`. In a script, approving a plan means resuming the session in another mode, which is what the demo does.

When is a plan worth it? The March 2026 [best practices page](https://web.archive.org/web/20260301135553/https://code.claude.com/docs/en/best-practices) said planning helps "when you're uncertain about the approach, when the change modifies multiple files, or when you're unfamiliar with the code being modified. If you could describe the diff in one sentence, skip the plan." The current page dropped that section. [Agentic AI Part 3](/blog/react-planning/) found an up-front plan bought nothing measurable for a hand-built agent on short tasks.

## Step 2: write a prompt Claude can act on

The current [best practices page](https://code.claude.com/docs/en/best-practices) frames prompting as handing over what Claude can't see: "If you name the file, describe the symptom, and say what 'fixed' looks like up front, you usually save yourself a round of corrections later." For a bug, that is four things:

| Part | Question it answers | Example |
|---|---|---|
| Symptom | What goes wrong, with an input and the output you got | `fractional(0.9996)` returns `'1/1'` |
| Expected result | What "fixed" looks like | it should return `'1'` |
| Where | The file or module, if you know it | `src/humanize/number.py` |
| Check and constraints | How to verify, and what not to touch | add a failing test first; don't change the public API |

The docs' own example turns "fix the login bug" into "users report login fails after the session times out. look at token refresh in src/auth/, write a failing test that reproduces it, then fix it". If you already have the evidence, hand it over instead of describing it: type `@` and a path to include a file, paste a screenshot, or pipe output in with `cat error.log | claude -p "what's going on here"`.

Phrases such as `think step by step` are, per the docs, "ordinary prompt text rather than keywords"; the effort level (`/effort`, `--effort`) controls how hard Claude thinks. The phrase the page does recommend is about scope: `be ambitious`, because "Claude tends to read a request conservatively and build the smallest thing that satisfies it". If you don't know yet what you want, ask Claude to interview you and write a `SPEC.md`, then build from it in a fresh session.

A vague prompt is fine "when you're exploring rather than fixing something specific", the page adds; you pay in corrections later. For a hand-built agent on the tasks used below, cutting each bug report to its title dropped the resolved rate from 98.8% to 85.7% ([Agentic AI Part 8](/blog/coding-agents/)).

## Step 3: give Claude a check to run

"Claude stops when the work looks done", the [best practices page](https://code.claude.com/docs/en/best-practices) says. "If it has nothing to run that tells it whether the work actually *is* done, 'looks done' is all it has to go on." The March 2026 version called a way to verify "the single highest-leverage thing you can do". A check is anything that comes back pass or fail and that Claude can read: a test file, a build's exit code, a linter, a script that diffs output against a fixture, or a browser screenshot next to the mockup.

The docs list four strengths of check, from Claude's judgment to the harness's:

| Where the check lives | Example | Who decides it's done |
|---|---|---|
| In the prompt | "run the auth tests after, and keep going until they pass" | Claude |
| A goal | `/goal all tests in tests/auth pass and lint is clean` | a separate model checks after every turn |
| A `Stop` hook | a script that exits with code 2 to send Claude back to work | Claude Code, every time |
| A fresh reviewer | `/code-review` on the diff, in a subagent that hasn't seen the conversation | a second model |

A hook is a script Claude Code itself runs at a fixed point in the loop, so the `Stop` hook doesn't depend on Claude remembering a rule; Part 8 measures that difference. Whichever you use, ask for evidence ("the command it ran and its output"), because "'All tests pass' on its own tells you very little".

For a bug, the strongest form is the docs' own example: reproduce it with a failing test, fix it, run the suite. A test that fails before and passes after shows the fix addresses the symptom as the test states it. [Agentic AI Part 4](/blog/agent-self-correction/) showed the limit: test feedback fixed every error its tests caught and nothing else.

## Step 4: steer, rewind and commit

The current page's advice for a live session is one line: "Watch the first minute, press `Esc` the moment Claude drifts, and after two failed corrections run `/clear` and write a better prompt instead of a third." Three controls carry it:

- `Esc` stops Claude mid-action and keeps the work so far, so you can redirect it in one message. On a permission prompt, `Esc` declines the action ([interactive mode](https://code.claude.com/docs/en/interactive-mode)).
- `/rewind` (aliases `/checkpoint` and `/undo`), or `Esc` twice on an empty prompt, opens the rewind menu. You pick an earlier prompt, then restore the code and the conversation, only the conversation, only the code, or summarize part of the conversation.
- `/clear` starts a new conversation with empty context. Part 4 covers it and `/compact` in depth.

![Flowchart of the workflow. Explore the code in plan mode, then approve or edit the plan, then code in acceptEdits or auto mode, then verify. If the check fails, Claude reads the failure and goes back to coding; if it passes, commit and open a PR. Dotted side paths: if Claude drifts, press Esc and redirect it in one message; if the approach is wrong, rewind to a checkpoint and plan again; after two failed corrections, clear the conversation and start again from exploration with a better prompt.](/diagrams/c02-workflow.svg "The loop and its three escape hatches: Esc to steer, /rewind to undo, /clear to start over.")

The solid path is the normal case, and each dotted path costs more than the one before it.

### What a checkpoint covers

A checkpoint is Claude Code's restore point for files. Per the [checkpointing page](https://code.claude.com/docs/en/checkpointing), every prompt that starts a turn creates one, file snapshots are kept for the 100 most recent checkpoints, and checkpoints are saved with the conversation, so `/rewind` works after `--resume`. The limits are where people get caught:

- "A file that only Bash commands changed isn't tracked." A file touched only by `sed -i`, a formatter or a code generator is not restored.
- A subagent (a helper agent Claude starts with its own context) usually edits outside the checkpoints; its edits to files Claude hadn't touched stay.
- Restoring code can discard changes you made to a file Claude had edited.
- Nothing rewinds a migration, a `git push` or a sent message.

Checkpoints are for "quick, session-level recovery"; for history, use git. [Agentic AI Part 12](/blog/agent-reliability/) showed what a checkpoint that misses one effect costs: resuming from one a step stale refunded 80 orders twice.

### Commit and open a PR

The last phase is a sentence: "commit with a descriptive message and open a PR", or just "create a pr" ([common workflows](https://code.claude.com/docs/en/common-workflows)). With `gh` signed in, Claude opens the pull request and Claude Code links the session to it, so `claude --from-pr 1234` finds the session later. Review the PR first; the page suggests asking Claude "to highlight potential risks or considerations".

### Five ways sessions go wrong

The March 2026 page listed five failure patterns; the current page dropped the list but kept each fix:

| Pattern | What happens | Fix in the current docs |
|---|---|---|
| The kitchen-sink session | unrelated tasks pile up in one context | `/clear` between unrelated tasks |
| Correcting over and over | failed attempts stay in the context Claude rereads | after two failed corrections, `/clear` and a better prompt |
| The over-specified CLAUDE.md | important rules get lost in a long file | keep CLAUDE.md to what Claude can't infer (Part 3) |
| The trust-then-verify gap | plausible code that misses edge cases | give Claude a check to run and ask for evidence |
| The infinite exploration | an unscoped "investigate" reads hundreds of files | scope the question, or hand it to a subagent (Part 7) |

## Try it

### Setup

The tasks are the benchmark from [Agentic AI Part 8](/blog/coding-agents/): real fixes from 9 small Python libraries, undone in today's code. A task is resolved only if every fail-to-pass test (the tests the real fix added) and every pass-to-pass test (the existing tests in those files) passes. Five of the 28 tasks, drawn at random with a fixed seed before any run, were held out for pilots. The draw happened to hold out two of Part 8's hardest (`toolz-accumulate`, `humanize-fractional`), which makes the 23-task main set easier.

Runs used the lab from Part 1: Claude Code 2.1.346 headless (`claude -p --output-format stream-json`) on a claude.ai subscription login, isolated from the machine owner's settings, in a fresh git checkout, with the sandbox on (no network, no access to the hidden tests). The model was `claude-haiku-5-5` at its default effort (`medium`) in `acceptEdits` mode, plus an allow rule for all Bash commands: the sandbox's auto-allow still asks about commands such as `PYTHONPATH=src pytest`, and in `-p` a question means a denial. Every command still ran inside the sandbox. Each task ran once per arm, 138 runs:

| Arm | Prompt | Mode |
|---|---|---|
| Title only | "Fix this issue in the repository." plus the issue's title | `acceptEdits` |
| Title + verify | the same, plus: "Before you change the code, reproduce the bug with a failing test. After the fix, run the test suite and make sure it passes before you finish." | `acceptEdits` |
| Full issue | "Fix this issue in the repository." plus the full issue (title, a reproduction in a Python session, the expected behavior) | `acceptEdits` |
| Full issue + verify | the full issue plus the verify sentences | `acceptEdits` |
| Title + plan mode | run 1: the title-only prompt in plan mode; run 2: "Your plan is approved. Implement it now." resuming the same session | `plan`, then `acceptEdits` |

The prompts, arms and analysis scripts were written for this article by the AI writing agent; the hidden tests did the grading. Intervals are 95% Wilson intervals for rates and bootstrap intervals for means; comparisons are paired by task with an exact McNemar test, which counts only tasks one arm resolved and the other didn't.

### Results

![Two bar charts side by side for the five arms. Left, share of 23 tasks resolved: title only 21 of 23, title plus verify 21, title plus plan mode 22, full issue 22, full issue plus verify 23, all with 95% intervals reaching from the 70s or 80s to near 100%. Right, mean list-price estimate per task: full issue $0.0086, full issue plus verify $0.0101, title only $0.0102, title plus verify $0.0128, title plus plan mode $0.0165.](/diagrams/c02-arms.svg "Resolved rate (left) and list-price estimate per task (right) for each arm, Claude Code 2.1.346 with Haiku 5.5, 23 tasks, one run each.")

| Arm | Resolved (95% CI) | Turns | Tokens per task | List-price per task | Wall time | Tests run before the first edit |
|---|---|---|---|---|---|---|
| Title only | 21/23, 91.3% (73.2-97.6) | 12.6 | 344,525 | $0.0102 | 48 s | 8/23 |
| Title + verify | 21/23, 91.3% (73.2-97.6) | 15.1 | 473,077 | $0.0128 | 65 s | 23/23 |
| Title + plan mode | 22/23, 95.7% (79.0-99.2) | 16.8 | 550,361 | $0.0165 | 59 s | 3/23 |
| Full issue | 22/23, 95.7% (79.0-99.2) | 11.1 | 284,001 | $0.0086 | 38 s | 3/23 |
| Full issue + verify | 23/23, 100% (85.7-100) | 12.7 | 365,657 | $0.0101 | 51 s | 23/23 |

Turns are model requests (both runs for the plan arm). Tokens count everything sent and received; 92% to 93% are cache reads in every arm, because each request resends the conversation. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge, since this machine runs on a subscription. On a `--resume` run that field is the whole session's running total, as the [headless docs](https://code.claude.com/docs/en/headless) say, so the execute run's cost comes from the result's `model_usage_since_last_result`. All 143 runs, pilots included, came to $1.46 at list price.

### What changed and what didn't

Resolved rates sit near the ceiling and no difference is statistically meaningful. The full issue beat the title on 2 tasks and lost 1 (p = 1.0); the verify sentence changed no outcome on the title prompts and one on the full issue.

Cost and behavior did separate. The full issue was 16% cheaper per task than the title alone ($0.0086 against $0.0102; paired difference -$0.0016, 95% interval -$0.0030 to -$0.0003), with fewer turns and 18% fewer tokens: told less, Claude explored more, and ran Python (a snippet or the tests) before its first edit in 20 of 23 title-only runs against 8 of 23 full-issue runs. The verify sentence cost 26% more on the title prompt and 18% more on the full issue, and bought one behavior reliably: a test run before the first source edit in 46 of 46 runs, against 11 of 46 without it.

Running the tests needed no instruction. Claude ran the suite in all 115 sessions, including the 46 whose prompt never mentioned tests, and wrote or extended a test file in 88. On a repo with an obvious test suite, "run the tests" is mostly redundant.

Plan mode cost the most: $0.0165 per task, 62% more than the same title prompt run directly (paired difference $0.0063, interval $0.0040 to $0.0095). The planning run averaged 8.2 turns and $0.0095; the execute run, resuming the same session with the exploration already in context, averaged 8.7 turns and $0.0069. It resolved `tomlkit-comma-first`, which the direct title prompts missed, and failed `parse-tz-minutes` like them. No planning run changed a tracked file, and every one saved its plan file.

### The failures were questions only the issue answered

The three tasks that failed anywhere show what a vague prompt costs. `parse-tz-minutes` has the title "Out-of-range timezone minutes are silently accepted"; the full issue adds that parsing should raise `ValueError`. All three title-based arms rejected the bad offsets by making `parse()` return `None` instead, and the title + verify run said so in its summary:

> **Rejection, not an error.** Out-of-range offsets make `parse()` return `None`, the same as any other text that doesn't match the format. I did not make it raise `ValueError`.

The plan arm wrote the same choice into its plan ("`parse()`/`search()` return `None`, the same way any other non-matching input behaves") and implemented it. A plan can't recover information the prompt lacked; it writes the guess down where you can catch it, which is the case for reading it before you approve.

On `tomlkit-comma-first`, both direct title-only arms fixed a neighboring bug instead: appending to an array that ends with a comment. The verify run did all the prompt asked: it wrote a test, "ran it against the unmodified code first and it failed", fixed the code, and the suite passed. The hidden tests failed anyway; Part 8's hand-built agent made the same substitution. A self-written failing test proves the code now does what Claude believed the bug was. The one full-issue failure (`mistune-deflist-indent`) was different: Claude read the issue correctly and passed 28 of its 30 fail-to-pass tests.

### What this does and doesn't show

On 23 small Python bugs, Claude Code with Haiku 5.5 resolved 91% to 100% in every arm and tested without being asked; specificity and extra instructions moved cost and behavior more than results. It says nothing about other models or about features designed from scratch, where the docs say planning pays off; the next section covers larger fixes in larger codebases. A transient sandbox error ("bwrap: Can't get type of source", from concurrent sandboxed runs sharing a parent folder) failed one shell command in 36 of the 143 runs; Claude reran the command each time.

### On a harder task set

Because the main set sat at the ceiling, the three full-issue arms were run again on a harder set: 12 real fixes from 7 libraries, undone in today's code the same way. Five come from sqlglot, a SQL parser and transpiler, and two from SymPy; tomlkit, click, dateutil, toolz and astroid have one each. The real fixes changed 21 to 205 lines in 1 to 4 source files, and the tomlkit task merges three related fixes into one report. An AI agent built the set and calibrated it on 131 Haiku runs. Its first reports listed every case the hidden tests check, and Haiku resolved 40 of 41 runs on them. Rewritten as the shorter reports users file (a symptom, a reproduction, the expected rule, and every name or message the tests pin), they got harder. The missing detail is what makes the set hard, and both the report style and the 12 tasks were chosen after seeing those calibration runs. The numbers below come from fresh runs only.

Each task ran twice per arm with the prompts from the table above: 72 sessions, 96 runs. One task turned out to be unfair: the hidden test for `sqlglot-doris-modify-comment` looks for `exp.CommentColumnConstraint`, a class its report never names, and both verify runs stored the comment another way. The table leaves it out; with it, the arms resolved 19, 14 and 16 of 24.

| Arm (11 tasks, 2 runs each) | Resolved (95% CI) | 5 hardest tasks | Other 6 tasks | Turns | List-price per task | Median wall time | Hit the 20-minute limit |
|---|---|---|---|---|---|---|---|
| Full issue | 17/22, 77.3% (56.6-89.9) | 6/10 | 11/12 | 22.0 | $0.0447 | 253 s | 2 |
| Full issue + verify | 16/22, 72.7% (51.8-86.8) | 5/10 | 11/12 | 34.2 | $0.1313 | 297 s | 4 |
| Full issue + plan mode | 14/22, 63.6% (43.0-80.3) | 4/10 | 10/12 | 35.4 | $0.0840 | 211 s | 0 |

The 5 hardest are the tasks Haiku failed most in calibration: four from sqlglot and the tomlkit composite.

Neither extra step raised the resolved rate. The plain prompt came out ahead, but the intervals overlap almost completely: plan mode resolved fewer runs than it on 3 tasks and more on 1. Cost separated further than on the main set. The verify sentence cost 2.9 times the plain prompt here, against 1.18 times on the small bugs, and plan mode 1.9 times. Timed-out runs report no cost or turns, so the verify figures are lower bounds.

The verify sentence caused its arm's time-outs. On SymPy, "run the test suite" means a suite that outlasts the runner's 20-minute limit. All four verify time-outs were SymPy runs waiting on long test runs they had started in the background, three of them the full suite, one with `sleep 600`. Three had already left a correct fix in place when the run was stopped. On a large repo, name the tests to run.

As on the main set, the misses were partial fixes that read one detail of the report differently. One `tsql-extract-dow-doy` run reported the time-zone warning for a value the query had already converted with `AT TIME ZONE`. A `clickhouse-array-join-exprs` run dropped `INNER` from `INNER ARRAY JOIN`, though the report says statements must round-trip unchanged. A `dollar-param-vs-heredoc` run still failed to tokenize `SELECT $1, ''`, which the report's tag rule reads as a parameter and an empty string. The two plan runs on the tomlkit composite each missed one of its 22 checks: one swapped two comments when re-emitting an array, the other couldn't parse a badly formatted one. Sonnet 5.5, run once per task with Part 1's prompt during calibration, resolved all 12. All 98 runs, the pilot included, came to $6.46 at list price.

## When to use it and when not

Use plan mode when you can't describe the diff in one sentence: several files, unfamiliar code, or two reasonable designs where you care which you get. In `parse-tz-minutes` the wrong choice (return `None`, not raise) sat in the plan before any code changed, where one sentence from you would have fixed it. Skip it for a bug with a clear reproduction; here it added 62% and changed one outcome in 23.

Write the full report whenever you have it. Symptom, expected result and a reproduction take a minute, made runs cheaper here, and answer questions Claude would otherwise guess at. A one-line prompt is fine for exploring.

Ask for a failing test first when the bug's behavior is the hard part, and read that test before the fix: it is Claude's statement of the bug. Don't expect it to make Claude test more on a repo with an obvious suite. On a large repo, name the test files: "run the test suite" sent SymPy runs past a 20-minute limit. For unattended jobs, move the check into a `Stop` hook (Part 8) or `/goal`.

Press `Esc` early rather than correcting late, use `/rewind` to undo Claude's edits, and commit before formatters, generators or migrations run, because checkpoints won't restore their changes.

## Setup checklist

Every key and flag below is on the Claude Code 2.1.346 docs pages cited above.

1. Put the check command where Claude will find it. The [best practices page](https://code.claude.com/docs/en/best-practices) calls the test command "the single most useful line" in `CLAUDE.md`:

```markdown
# Commands
- Run one test file: python -m pytest tests/test_number.py -q
- Run the full suite: python -m pytest -q
- The package is installed in the active virtualenv; don't prefix commands with variables.
```

Plain commands matter in the sandbox: auto-allow still asks about a command that sets a variable first, such as `PYTHONPATH=src pytest` ([Part 1](/blog/how-claude-code-works/)).

2. Keep plans with the repo and offer a clean start after approval, in `.claude/settings.json`:

```json
{
  "plansDirectory": "./.claude/plans",
  "showClearContextOnPlanAccept": true
}
```

Add `"permissions": {"defaultMode": "plan"}` to the same file only if every session in the repo should start by planning.

3. Use a bug-report prompt with the four parts:

```text
fractional(0.9996) returns '1/1'; it should return '1'. Same for 1.9996, which gives '1 1/1'.
Look at fractional() in src/humanize/number.py.
First write a failing test that reproduces it, then fix it, then run the test suite and show me the output.
Don't change the function's signature.
```

4. Learn the session controls: `Shift+Tab` (cycle modes), `/plan <task>`, `Ctrl+G` (edit the plan), `Esc` (stop and redirect), `Esc Esc` or `/rewind` (checkpoints), `/clear` (new conversation), and "commit with a descriptive message and open a PR" at the end.

5. To run plan-then-execute from a script, the way the demo did, sign in with your own account (`claude`, then `/login`) or set your own API key, then:

```bash
sid=$(claude -p "Fix this issue in the repository. Lowercase month names crash date parsing" \
  --permission-mode plan --output-format json | jq -r '.session_id')
claude -p "Your plan is approved. Implement it now." --resume "$sid" \
  --permission-mode acceptEdits --allowedTools "Bash(python -m pytest *)"
```

The plan run writes no source files through Claude's file tools, but its shell commands can still change files, so run both in a throwaway checkout or with the [sandbox](https://code.claude.com/docs/en/sandboxing) on. The lab code for this series, including this part's runner and analysis, will be at [github.com/vidyalai-in/vidyalai/tree/main/code/claude-code](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code).

## In the real world

- Anthropic's docs changed their advice during 2026. The March 2026 [best practices page](https://web.archive.org/web/20260301135553/https://code.claude.com/docs/en/best-practices) called the context window "the most important resource to manage" and taught four phases: explore, plan, implement, commit. The December page drops the phases and lists "The context window is your main constraint" and "Tell Claude to keep going" under advice you can stop following. Both keep two habits: say what Claude can't see, and give it a check.
- Real issue reports are often vague. Screening SWE-bench tasks for [SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/) (August 2024), OpenAI's annotators flagged 38.3% for underspecified problem statements and filtered out 68.3% overall.
- On these bugs, a hand-built Haiku agent in [Agentic AI Part 8](/blog/coding-agents/) dropped from 98.8% to 85.7% when given only titles. Claude Code dropped less (95.7% to 91.3%, on 23 of the tasks), spending more tokens: its default loop reproduces and tests on its own.
- Anthropic Academy's [Claude Code in Action](https://anthropic.skilljar.com/claude-code-in-action) opens with a "Steer the Work" module on these controls: plan mode, compaction, the rewind menu, and goal and loop runs.

## Common misconceptions

- **"Plan mode makes Claude smarter."** It changes what Claude may do, not how well it reasons; effort controls that. Its value is a plan you can read and correct. In the demo it cost 62% more and kept the prompt's ambiguity intact; on the harder set it cost 74% more and resolved 14 of 22 runs, against 17 for the plain prompt.
- **"Plan mode is read-only."** File-tool edits are blocked, but "a shell command that runs during planning can change your files". None of the 23 planning runs here changed a tracked file; nothing in the mode guarantees that.
- **"If Claude wrote a failing test and made it pass, the bug is fixed."** The test encodes Claude's reading of the bug. On `tomlkit-comma-first` that reading was wrong, the test passed, and the real bug stayed.
- **"You have to tell Claude to run the tests."** On Claude Code 2.1.346 it ran them in 115 of 115 sessions here, prompted or not. Tell it which command to run and what passing means; enforce it with a hook if it must always happen.
- **"/rewind undoes everything Claude did."** It restores edits made with Claude's file tools, not files only shell commands changed, most subagent edits, or a push. Keep committing.
- **"More words in the prompt cost more."** The full issue was the cheapest prompt here. Missing information is paid for in exploration turns, and every turn resends the whole conversation.

## Key takeaways

- The workflow is explore, plan, code, verify, commit. Plan mode, a specific prompt, a check to run, and `Esc` or `/rewind` are the controls for each step.
- On 23 small real bugs, every arm resolved 91% to 100%. At that ceiling, prompts and modes changed cost and behavior more than results.
- The full bug report was the cheapest prompt, 16% below its title alone. Missing details cost exploration, and sometimes a fix for the wrong bug.
- Claude ran the tests in every run without being asked. Asking for a failing test first made it reproduce before editing every time, for 18% to 26% more on small bugs and 2.9 times on larger ones.
- Plan mode added 62% and changed one outcome in 23; on harder tasks neither it nor a failing test first resolved more. It pays when you read the plan, on changes too big to describe in one sentence.
- Checkpoints undo Claude's file edits, not shell side effects. Commit often, and `/clear` after two failed corrections.

## What's next

Part 3 moves from the prompt you type to the instructions Claude reads in every session: CLAUDE.md and memory. It covers where those files live, how Claude Code loads them and what belongs in them, and measures whether a short, specific file makes Claude follow a repo's conventions better than no file or a bloated one.

## Further reading

- [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices): the current guidance on specific prompts, checks, enforcement and steering. The Anthropic engineering post "Claude Code: Best practices for agentic coding" now redirects here; the page supersedes it.
- [Best practices, March 2026 snapshot (Internet Archive)](https://web.archive.org/web/20260301135553/https://code.claude.com/docs/en/best-practices): the earlier version with "Explore first, then plan, then code" and the five failure patterns.
- [Choose a permission mode](https://code.claude.com/docs/en/permission-modes): plan mode, how to enter it, plan approval and what runs during planning.
- [Checkpointing](https://code.claude.com/docs/en/checkpointing): the rewind menu and what checkpoints don't restore.
- [Common workflows](https://code.claude.com/docs/en/common-workflows): prompt recipes for bugs, tests, refactors and pull requests.
- [Manage sessions](https://code.claude.com/docs/en/sessions) and [Run Claude Code programmatically](https://code.claude.com/docs/en/headless): resuming sessions, including in `-p` runs.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): the "Steer the Work" module covers plan mode, compaction, the rewind menu, and goal and loop runs.
- [Claude Code 101 (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-101): the introductory course.
- [Introducing SWE-bench Verified (OpenAI, 2024)](https://openai.com/index/introducing-swe-bench-verified/): how often real issue reports were too vague to grade a fix against.
