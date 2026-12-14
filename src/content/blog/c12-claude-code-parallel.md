---
title: "Claude Code in Parallel: Worktrees, Background Sessions and Teams"
description: "How worktrees, background sessions, subagents and agent teams run Claude Code on several tasks at once, and what four parallel fixes saved and cost."
slug: "claude-code-parallel"
category: "coding-agents"
tags: ["claude-code", "agents", "cost", "latency", "architecture"]
series: "claude-code"
seriesOrder: 12
pubDate: 2026-12-23
---

## TL;DR

- Claude Code runs several tasks at once through sessions in separate git worktrees (`claude -w`), background sessions watched from agent view (`claude --bg`, a research preview), subagents with their own worktrees, and agent teams (experimental, interactive only).
- On four real sqlglot bug fixes with Haiku 5.5, four headless `claude -p --worktree` sessions finished a batch in 3.9 minutes instead of 12.8 one after another (30% of the time, 95% CI 24-39%), at the same list-price: $0.118 against $0.117. The tasks were independent, from one library, and among [Part 2](/blog/claude-code-workflow/)'s hardest (real fixes with short, user-style reports): both arms fixed only 5 and 4 of 20.
- All 32 merges were clean and none lost a fix. The shared `.git` still caused 16 transient sandbox failures across 20 parallel sessions.
- One session given all four issues took as long as four sequential sessions and cost 4.4 times as much, because half its requests crossed Haiku 5.5's 100,000-token price line. Worktree subagents, run headless, took 4.7 minutes at 1.2 times the cost.

## Why it matters

Four bug fixes in one repository took Claude Code with Haiku 5.5 an average of 12.8 minutes when it did them one after another. Started side by side in four git worktrees, the same four took 3.9 minutes, and the list-price estimate didn't move.

That is the appeal of parallel work: the bill stays the same and the wait shrinks to the longest task. Getting it takes plumbing. Each session needs its own copy of the files, the things the copies still share (the git database, the Python environment, ports, a test database) must not trip anyone, and the branches have to come back together into something that passes the tests. Every session also draws on the same plan, so four at once spend your five-hour or weekly window four times as fast.

This part covers the parallel features in Claude Code 2.1.346 (December 2026), then measures four ways to run the same four tasks.

## The intuition

Picture a kitchen with four orders. One cook plates them one after another; four cooks at four stations finish sooner. A worktree is a station: its own copy of the files, so nobody chops on someone else's board.

The stations still share a pantry and a pass. The pantry is everything outside the checkout: the git database, the Python environment, the test database, the ports. The pass, where plates come together before they leave, is the merge: each cook tastes their own dish, but only the pass sees the whole order.

The analogy breaks in two places. Four Claude sessions do the same work one would, each paying its own startup, so the bill stays where it was and only the wait shrinks. And a kitchen has a fixed number of stations, while a worktree costs almost nothing; the limits are plan usage and how many results you can review.

## Step 1: one checkout per session

Two sessions in one folder share every file: one tests the other's half-finished edit, and `git add -A` in one sweeps up the other's work.

A git worktree fixes that. It is a second working directory of the same repository, with its own files and branch, while history, objects and configuration stay in one shared `.git` directory.

Claude Code builds this in. As of 2.1.346, `claude --worktree <name>` (short form `-w`) creates `.claude/worktrees/<name>/` at the repository root, on a new branch called `worktree-<name>`, and starts the session inside it ([worktrees docs](https://code.claude.com/docs/en/worktrees)). Leave out the name and Claude Code invents one, such as `bright-running-fox`:

```bash
claude -w fix-clickhouse           # terminal 1
claude -w fix-tsql                 # terminal 2
claude -p -w fix-dollar "Fix ..."  # headless works too; -p skips the workspace-trust check
```

Details that matter in daily use:

- New worktrees branch from the remote's default branch (`origin/HEAD`), not from what you have checked out. Set `worktree.baseRef` to `"head"` to branch from your local `HEAD`. With no remote, Claude Code falls back to local `HEAD`, which is what the demo below did.
- When an interactive worktree session exits, Claude Code removes a clean worktree on its own and asks about one that holds work. A `-p` run has no exit prompt, so its worktree stays until you run `git worktree remove` (after `git worktree unlock` if git refuses).
- While a session is isolated, Claude Code blocks `Edit` and `Write` calls aimed at the main checkout, Bash commands whose working directory resolves there, and git commands that visibly redirect into it (`git -C`, `--git-dir`, `GIT_DIR`). The docs say plainly that a script, or a `cp` into the main checkout, can still get through.
- A worktree holds tracked files only. A `.worktreeinclude` file (gitignore syntax) lists gitignored files to copy in, such as `.env`; `worktree.symlinkDirectories` links big directories like `node_modules` instead of copying them; `worktree.sparsePaths` checks out only the folders you list.
- `claude -w name --tmux` opens the session in its own tmux session, or iTerm2 panes where available.

### What a worktree does not separate

The worktrees page lists what is shared: the `.git` directory, plugins installed at project scope, "don't ask again" permission approvals (saved to the main checkout's `.claude/settings.local.json`), and untracked skills, agents and commands. Everything outside git is shared too, because a worktree is only a folder: the database your tests write to, the port a dev server binds, Docker containers, caches in your home directory, and the Python or Node environment.

The environment causes the failures that are hardest to spot. An editable install (`pip install -e .`) points the environment at one folder, so every worktree using that environment imports the main checkout's code. This script shows it:

```bash
set -e
mkdir shop && cd shop && git init -q
mkdir -p src/shop && echo 'PRICE = 10' > src/shop/__init__.py
printf '[project]\nname = "shop"\nversion = "0.1"\n' > pyproject.toml
git add -A && git -c user.name=me -c user.email=me@example.invalid commit -qm base
python3 -m venv .venv && .venv/bin/pip install -q -e .
git worktree add -q .claude/worktrees/t1 -b worktree-t1
cd .claude/worktrees/t1
sed -i 's/10/99/' src/shop/__init__.py           # the worktree's edit
../../../.venv/bin/python -c 'import shop; print(shop.PRICE)'
PYTHONPATH=src ../../../.venv/bin/python -c 'import shop; print(shop.PRICE)'
```

It prints `10`, then `99`. The first import ran inside the worktree and still loaded the main checkout's file, so a session there would edit one copy and test another. The demo below sets `PYTHONPATH=.`, a relative path that each Python process resolves against the folder it starts in, so every session imports its own checkout.

## Step 2: who starts the parallel work

Worktrees settle where each session edits. Who launches and watches the sessions is a ladder, from you in four terminals to Claude running a script of agents ([run agents in parallel](https://code.claude.com/docs/en/agents)):

| Approach | Where it runs | Who coordinates | Status in 2.1.346 | Works with `-p` |
|---|---|---|---|---|
| Sessions you start with `claude -w` | Your machine | You | Generally available | Yes |
| Background sessions: `claude --bg`, agent view | Your machine, under a supervisor process | You, from one screen | Research preview | No, `--bg` refuses `-p` |
| Subagents with `isolation: worktree` | Inside one session | Claude, turn by turn | Generally available | Yes |
| Dynamic workflows | Inside one session | A script Claude writes | All paid plans (on Pro, turn on in `/config`) | Yes, with a `Workflow` allow rule |
| Agent teams | Your machine, one session per teammate | A lead session and a shared task list | Experimental, off by default | No, teammates need an interactive session |
| Cloud sessions and projects | Anthropic's cloud or your own runners | You, or Claude in a project | Cloud sessions on Pro, Max, Ultra, Team, Enterprise; projects in public beta | Not tested here |

Background sessions are four terminals without the terminals. `claude --bg "investigate the flaky test"` starts a session that runs with nothing attached and prints a short ID; `claude agents` opens agent view, one screen grouping every background session by state; `claude attach`, `logs`, `stop`, `respawn` and `rm` manage them from the shell ([agent view docs](https://code.claude.com/docs/en/agent-view)). A background session moves itself into a worktree under `.claude/worktrees/` before its first edit and commits without asking; it pushes its branch when there is a remote, but never pushes to `main`, force-pushes or merges. `/background` detaches a running session, and `/fork` copies it into a new background one.

Subagents, covered in [Part 7](/blog/claude-code-subagents/), become a parallel tool once each gets its own checkout: `isolation: worktree` in a custom agent's frontmatter, or on the `Agent` call itself. The bundled `/batch` skill packages the idea: it splits one large change into 5 to 30 units, shows the plan, then runs one background subagent per unit in its own worktree. Dynamic workflows move the plan into a JavaScript script that a runtime executes, for jobs with dozens to hundreds of agents.

Agent teams differ in kind. A lead session spawns teammates that are separate Claude Code instances, share a task list and message each other. They need `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`, form only in interactive sessions, and don't put teammates in worktrees, so the docs say to give each teammate its own files and to start with 3 to 5 teammates ([agent teams docs](https://code.claude.com/docs/en/agent-teams)).

Four more features sit around these:

- Cross-session messaging lets a session list your other sessions on the machine and send them plain text with the `ListAgents` and `SendMessage` tools. It is on by default from v2.1.224, and `-p` sessions get an inbox too ([cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging)).
- Cloud sessions run on Anthropic's infrastructure and count toward your plan's usage limits. `claude --cloud "task"` starts one for the current repository, and `claude --teleport` pulls one back into your terminal ([cloud docs](https://code.claude.com/docs/en/claude-code-on-the-web)).
- Remote Control keeps the session on your machine and lets you steer it from claude.ai/code or the Claude app (`/remote-control`); subscription plans only ([Remote Control](https://code.claude.com/docs/en/remote-control)).
- `/goal` keeps one session working until a condition holds: after each turn a small fast model reads the conversation, and if the condition isn't met, Claude takes another turn ([goal docs](https://code.claude.com/docs/en/goal)). It runs a single session, which suits an unattended run through a queue.

All of it draws on one plan. Agent view's limitations section says background sessions use your subscription "the same as interactive sessions, so running ten agents in parallel uses quota roughly ten times as fast as running one."

## Step 3: bringing the work back

Parallel sessions end with several branches, and the job isn't done until they are one branch that passes the tests. `git merge` does most of this on its own. It stops with a merge conflict only when two branches changed the same or adjacent lines of a file; two branches that edit different functions in `parser.py` merge cleanly.

A clean merge can still be wrong. Git compares lines of text: one branch can rename a helper that another starts calling, and the two merge without a conflict and then fail on import. The check that matters runs on the merged result. The demo graded every branch alone before merging and the merged branch after, to see whether merging ever lost a fix.

When a conflict happens, the usual options are to resolve it yourself, hand it to a fresh Claude session along with the files and the tests to run (the demo's plan, never needed), or prevent it by assigning files so no two sessions share one.

![Flowchart. The main checkout on branch master starts four sessions at once with claude -p -w t1 to t4, each in .claude/worktrees/tN. All of them commit into one shared .git with its objects, refs and config. The sessions produce four branches, worktree-t1 to worktree-t4, which are merged into master one at a time. A clean merge goes straight to the hidden tests on the merged master; a conflict goes first to a follow-up Claude session that resolves and commits.](/diagrams/c12-parallel-worktrees.svg "The parallel arm of the demo: four headless worktree sessions, one shared git database, and a merge step before grading.")

## Try it

### The setup

Every run used the lab from [Part 1](/blog/how-claude-code-works/) with Claude Code 2.1.346 headless (`claude -p --output-format stream-json`) on a claude.ai subscription login, `claude-haiku-5-5` at default effort, with the sandbox on (no network, no access to the hidden tests). An allow rule for all Bash commands kept `-p` from refusing them, while every command still ran inside the sandbox. Each run denied `SendMessage` and `ListAgents`, so no session could reach another. The AI writing agent wrote the task-set builder, runner, prompts and analysis for this article, and no person reviewed the runs. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge.

Two repositories, each holding four independent bugs at once:

- Long tasks: four real sqlglot fixes from Part 2's harder task set (sqlglot is a SQL parser of about 93,000 lines). They are real fixes with shorter, user-style reports. That set is hard mainly because the reports are less detailed (Haiku resolved 40 of 41 runs on the first, detailed versions), and both the report style and the set's 12 tasks were chosen after seeing calibration runs. These four are 4 of that set's 5 hardest tasks, and 4 of those 5 are sqlglot. Two of the upstream fixes touch `sqlglot/parser.py`. Haiku spends 2 to 7 minutes on each.
- Short tasks: four sqlparse fixes from the mini-benchmark in [Coding Agents: How They Fix Real Bugs](/blog/coding-agents/) (Agentic AI Part 8), with detailed reports. Two touch `sqlparse/engine/grouping.py`. Haiku spends about 20 seconds on each.

For each library, a script took the upstream commit and undid all four fixes at once, then checked that each task's hidden tests fail there and pass once only its own fix is back. Four sqlparse tests needed a sibling task's fix, so they were left out of the other task's checks. The arms:

| Arm | What runs |
|---|---|
| Sequential | One `claude -p` per task in one checkout, one after another; each commits its fix |
| Parallel worktrees | Four `claude -p --worktree tN` at once; then `git merge` of each branch, with any conflict sent to a follow-up Claude session |
| One session | One `claude -p` with all four issues, one commit per fix |
| Worktree subagents | The one-session prompt plus: start one subagent per issue with `isolation: "worktree"`, merge their branches, run the named test files |
| `/goal` | Issues in `ISSUES.md`; the prompt is `/goal` and a condition (all fixed and committed, named test files passing, or stop after 80 turns) |

Wall time runs from the first session's start to the last merge, grading excluded; tokens and cost add up every session in the arm. The long set ran 5 batches of each main arm and 3 of `/goal`, the short set 3 per arm. Intervals are 95% t intervals for means, bootstrap intervals for ratios and Wilson intervals for rates.

### Results: wall time, cost and fixes per arm

![Two bar charts in two groups. Left, end-to-end wall time per batch of four fixes, with 95% whiskers. Long sqlglot tasks: sequential 12.8 minutes, one session 12.9 minutes, four worktree subagents 4.7 minutes, parallel worktrees 3.9 minutes. Short sqlparse tasks: sequential 75 seconds, one session 58 seconds, subagents 57 seconds, parallel worktrees 31 seconds. Right, list-price estimate per batch. Long: sequential $0.117, one session $0.511, subagents $0.140, parallel $0.118. Short: sequential $0.022, one session $0.015, subagents $0.039, parallel $0.023. Fixes passing the hidden tests, long set: 4, 8, 4 and 5 of 20; short set: 12 of 12 in every arm.](/diagrams/c12-parallel-arms.svg "Wall time and list-price per batch of four fixes, Claude Code 2.1.346 with Haiku 5.5. Long set: 5 batches per arm; short set: 3.")

Parallel worktrees were the fastest arm on both sets and cost within 6% of running the tasks one after another.

| Long set, 4 sqlglot tasks, 5 batches each | Sequential | Parallel worktrees | One session | Worktree subagents |
|---|---|---|---|---|
| Wall time per batch (95% CI) | 767 s (621-913) | 234 s (147-320) | 771 s (532-1,011) | 285 s (225-345) |
| Time as a share of sequential | 100% | 30% (24-39%) | 101% (79-125%) | 37% (31-45%) |
| List-price per batch | $0.117 | $0.118 | $0.511 | $0.140 |
| Cost vs sequential | 1 | 1.01 (0.90-1.12) | 4.36 (3.44-5.18) | 1.20 (1.11-1.28) |
| Tokens per batch | 3.87M | 4.12M | 7.13M | 5.18M |
| Of which cache reads | 3.58M | 3.85M | 6.87M | 4.76M |
| Largest single request | 76,720 | 84,805 | 193,663 | 67,871 |
| Requests over 100,000 tokens | 0% | 0% | 48% | 0% |
| Fixes passing (95% CI) | 4/20 (8-42%) | 5/20 (11-47%) | 8/20 (22-61%) | 4/20 (8-42%) |

| Short set, 4 sqlparse tasks, 3 batches each | Sequential | Parallel worktrees | One session | Worktree subagents |
|---|---|---|---|---|
| Wall time per batch | 75 s (61-88) | 31 s (30-33) | 58 s (47-69) | 57 s (49-66) |
| List-price per batch | $0.022 | $0.023 | $0.015 | $0.039 |
| Fixes passing | 12/12 | 12/12 | 12/12 | 12/12 |

On the long tasks, four worktree sessions finished a batch in 30% of the sequential time, 3.9 minutes instead of 12.8, for a list-price within 1% of sequential. A parallel session took about as long as a sequential one (180 s against 192 s on average), so a batch lasted as long as its slowest task; the merges added less than a second. On the short tasks the same move saved 44 seconds a batch, less time than reading four diffs takes.

### What merging did

All 32 merges (20 long, 12 short) went through without a conflict, so the follow-up resolver never ran. In every short batch two branches edited `sqlparse/engine/grouping.py`, in different functions, and git combined them. Every fix that passed on its own branch still passed after the merge. The sets were built from independent upstream fixes; tasks that touch the same function would conflict, and how well Claude resolves that is not measured here.

The shared `.git` showed up elsewhere. In 20 long parallel sessions, 16 shell commands failed with `bwrap: Can't get type of source .../.git/config.lock: No such file or directory` or a close variant: the sandbox, setting up one session's command, tried to mount a lock file another session's git had just created and removed. Claude reran each command and lost nothing; none of the 20 sequential sessions hit the error. Part 2 saw the same error from concurrent sandboxed runs.

### One session with all four tasks

The one-session arm took as long as four sequential sessions and cost 4.4 times as much, up to $0.61 a batch. Its conversation carried every earlier fix into every later request: the largest reached 193,663 tokens, and 48% of its requests were over 100,000. On Haiku 5.5, a prompt over 100,000 tokens pays five times the per-token price, cache reads included ([pricing](https://platform.claude.com/docs/en/about-claude/pricing)), the line [Part 4](/blog/claude-code-context/) also ran into. No request in the separate sessions passed 85,000. On the short tasks, where its largest request was 42,527 tokens, the single session was the cheapest arm, a third below sequential, because it reused its cache across tasks.

It also passed the most fixes, 8 of 20 against 4 of 20, winning on 3 of the 4 tasks and tying on the fourth. The intervals overlap: no clear difference, a trend at most, on four tasks from one library.

### Subagents in worktrees, headless

Told to fan out, Haiku did so in all 8 runs: four `Agent` calls with `isolation: "worktree"` in one message, four branches named `worktree-agent-<id>`, then merges it ran itself and the named test files on the result. A batch took 4.7 minutes, about 50 seconds more than four separate sessions, and cost 20% more, mostly in the subagents' briefs and reports. Three of the 8 runs emitted up to five result events, one per background report; the cost comes from the last event's `total_cost_usd`. Fixes passing: 4 of 20, the same as sequential (1 task better, 1 worse, 2 tied).

### `/goal`, headless

`claude -p "/goal ..."` works on 2.1.346: the stream opens with a synthetic `Goal set: <condition>` message, and each run ended with a success result after Claude's report. The stream-json output did not carry the evaluator's verdicts, so this demo can't say whether the goal forced any extra turns. Three runs fixed 4 of 12 in 744 s on average at $0.372 a batch, a cost between the sequential and one-session arms; one run spent nine minutes waiting on a shell command that Claude Code had moved to the background after its two-minute timeout.

### What this does and does not show

On independent, minutes-long tasks, worktree sessions turn a sum of task times into roughly the longest one at the same token bill, and both `claude -p --worktree` and worktree subagents work headless. The demo does not show that parallel work fixes bugs better or worse: no merge conflicted, and the resolve rates are small samples of hard tasks from one library. It covers one model (Haiku 5.5 at default effort), Python only, and eight tasks from two libraries picked to be independent, on a machine where three other experiments ran at the same time, adding noise to every wall time. The part used 93 Haiku runs, 10 of them pilots, with a list-price estimate of $6.05; no Sonnet runs.

## When to use it and when not

Use parallel worktree sessions when:

- The tasks are independent and each takes minutes. You save roughly the sum of the task times minus the longest one, so tasks of similar length save the most.
- The repository's tests run from any checkout: relative paths, a per-checkout environment or `PYTHONPATH=.`, no fixed ports, no shared test database. Fix that before the first parallel run.
- You can review the results as they land. Parallel sessions make results arrive together; reading them is still serial.

Prefer one session per task, one after another, when:

- The tasks build on each other. A session that starts from the previous commit never has to merge.
- You are close to a usage limit. Four sessions at once spend the same tokens four times as fast.
- Each task takes seconds. On sqlparse, parallel saved under a minute a batch.

Avoid one long session for several unrelated tasks on Haiku 5.5: its history pushed half its requests past the 100,000-token price line. On tiny tasks it was the cheapest arm, so the history's size is what to watch.

Use worktree subagents when you want Claude to split and merge in one command, at about 20% more than separate sessions. Use agent teams only when workers must talk to each other, and interactively. Use `/goal` to keep one unattended session going through a queue, with a condition Claude can prove in its own output.

## Setup checklist

Every flag and key below is on the [worktrees page](https://code.claude.com/docs/en/worktrees), the [agent view page](https://code.claude.com/docs/en/agent-view), the [settings reference](https://code.claude.com/docs/en/settings-reference), the [goal page](https://code.claude.com/docs/en/goal) or `claude --help` for 2.1.346.

1. Keep worktrees out of `git status` and copy in the gitignored files a fresh checkout needs:

   ```bash
   echo '.claude/worktrees/' >> .gitignore
   printf '.env\n.env.local\n' > .worktreeinclude
   ```

2. In `.claude/settings.json`, choose the base for new worktrees and share big directories instead of copying them (leave `baseRef` at its default, `"fresh"`, to start from the remote's default branch):

   ```json
   {
     "worktree": {
       "baseRef": "head",
       "symlinkDirectories": ["node_modules", ".cache"]
     }
   }
   ```

3. Tell every session how to work in any checkout, in `CLAUDE.md`:

   ```markdown
   ## Environment
   - Run tests from the root of the checkout you are in: `PYTHONPATH=. pytest tests/<file>`.
   - Never `pip install -e` from a worktree; the shared .venv must not point at one checkout.
   - The dev server port is 8000 plus the last digit of your worktree name; never 8000 itself.
   ```

4. Start parallel sessions, and clean up after headless ones:

   ```bash
   claude -w fix-auth                                 # interactive, in .claude/worktrees/fix-auth
   claude -p -w fix-cache "Fix issue 412 ..."         # headless; the worktree stays afterwards
   git worktree list
   git worktree remove .claude/worktrees/fix-cache    # git worktree unlock it first if git refuses
   ```

5. Dispatch and watch background sessions (research preview):

   ```bash
   claude --bg --name flaky-test "investigate the flaky SettingsChangeDetector test"
   claude agents                 # one screen for all of them
   claude logs flaky-test        # recent output; attach, stop, respawn and rm take the ID
   claude agents --json --all    # state for scripts
   ```

6. Give a custom subagent its own checkout, in `.claude/agents/fixer.md`:

   ```markdown
   ---
   name: fixer
   description: Fixes one reported bug in its own worktree and commits the fix on its branch
   isolation: worktree
   ---

   Reproduce the bug, fix it with the smallest change, run the named test files,
   and commit on your worktree branch. Report the branch name and the test result.
   ```

7. Keep one headless session going through a queue until a checkable condition holds:

   ```bash
   claude -p "/goal every issue in ISSUES.md has its own commit and pytest tests/ shows no failures; or stop after 60 turns" \
     --permission-mode auto --output-format stream-json --verbose
   ```

8. If the sessions you run should not message each other or anything else on the machine, deny the two messaging tools:

   ```json
   { "permissions": { "deny": ["SendMessage", "ListAgents"] } }
   ```

To reproduce the demo, sign in with your own account (`claude`, then `/login`) or set your own API key, which is then billed. The lab code for this series, including this part's task-set builder, runner and analysis, is at [github.com/vidyalai-in/vidyalai/tree/main/code/claude-code](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code).

## In the real world

- The largest public example is Anthropic's. In [Building a C compiler with a team of parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler) (February 5, 2026), Nicholas Carlini of Anthropic ran 16 agents on one Rust codebase. Over nearly 2,000 Claude Code sessions in two weeks, Opus 4.6 consumed 2 billion input tokens and generated 140 million output tokens, a total just under $20,000, and the team produced a 100,000-line C compiler that builds Linux 6.9 on x86, ARM and RISC-V. Each agent had its own container and clone, pushed to a shared bare repository, and claimed tasks with lock files. The post reports that "merge conflicts are frequent, but Claude is smart enough to figure that out."
- This site's AI Frontiers series tested a related idea in [Hundreds of Agents, One Git Repo: What GitSwarm Shows](/blog/gitswarm-agent-swarms/): Haiku 5.5 teams building five-module packages against a shared remote. Self-organized teams barely beat one agent because nearly every agent wrote the whole package. Assigning the modules made the main branch final 26% sooner at twice the cost.
- Claude Code's defaults show the sizes Anthropic expects: at least 20 concurrent subagents per session (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` changes it), `/batch` units of 5 to 30, up to 16 concurrent agents in a dynamic workflow, and 3 to 5 teammates to start an agent team ([subagents](https://code.claude.com/docs/en/sub-agents), [commands](https://code.claude.com/docs/en/commands), [workflows](https://code.claude.com/docs/en/workflows), [agent teams](https://code.claude.com/docs/en/agent-teams)).
- The [best practices page](https://code.claude.com/docs/en/best-practices#run-sessions-in-parallel) gives the everyday version: a worktree per piece of work, `.worktreeinclude` for gitignored files, the install command in `CLAUDE.md`, and a second session as a cold reviewer.

## Common misconceptions

- **"Four sessions do the work four times faster."** Each session works at the usual speed, and a batch ends when its slowest session ends, so four tasks of very different lengths save less than four similar ones; in the demo the parallel batch took 30% of the sequential time, not 25%.
- **"Parallel costs more."** Per task it cost the same, $0.0295 against $0.0293, because each session pays for its own context either way. What changes is the rate: four sessions at once draw down a usage window four times as fast.
- **"A worktree is a sandbox."** It separates files in git and nothing else. The `.git` directory, the Python environment, ports, databases and your home directory stay shared, and an editable install points every worktree at one checkout.
- **"If git merges cleanly, the work is done."** Git only checks whether two branches changed the same lines. Run the tests on the merged branch.
- **"Agent teams are how you run parallel sessions."** They are an experimental, interactive-only mode for workers that must talk to each other. Independent tasks need only worktree sessions or worktree subagents.
- **"One session with all the tasks is the thrifty option."** It reuses its cache, which helped on tiny tasks, but on Haiku 5.5 a long history crossed the 100,000-token price line and made the batch 4.4 times as expensive.

## Key takeaways

- Give every parallel session its own checkout. `claude -w name` makes a worktree and a branch in one step, and works with `-p`.
- On independent tasks that take minutes, parallel sessions cut the wait to about the longest task, here from 12.8 to 3.9 minutes, for the same bill.
- Worktrees share the git database, the environment and everything outside the repository. Check imports, ports and test databases before you trust a parallel test run.
- Merge, then test the merged branch. In this demo nothing conflicted and nothing was lost, because the tasks were independent by construction.
- Parallel work spends plan usage faster, and one long session can cost more than four short ones once its history crosses a price line.

## What's next

This part's harness drove Claude Code by parsing its command-line output. Part 13 opens the box: the Claude Agent SDK, the same agent loop as a Python or TypeScript library, so your own code can start sessions, approve tools and track cost directly.

## Further reading

- [Run parallel sessions with worktrees (Claude Code docs)](https://code.claude.com/docs/en/worktrees): `--worktree`, cleanup, isolation checks, `.worktreeinclude`, what worktrees share, and troubleshooting.
- [Run agents in parallel (Claude Code docs)](https://code.claude.com/docs/en/agents): subagents, agent view, agent teams, dynamic workflows and projects side by side.
- [Manage multiple agents with agent view (Claude Code docs)](https://code.claude.com/docs/en/agent-view): `claude --bg`, `claude agents`, attach, logs, stop, respawn, and how background sessions isolate their edits.
- [Orchestrate teams of Claude Code sessions (Claude Code docs)](https://code.claude.com/docs/en/agent-teams): the experimental lead-and-teammates mode, its task list, mailboxes and limitations.
- [Orchestrate subagents at scale with dynamic workflows (Claude Code docs)](https://code.claude.com/docs/en/workflows): scripts that run dozens of agents, and how they differ from subagents and teams.
- [Keep Claude working toward a goal (Claude Code docs)](https://code.claude.com/docs/en/goal): `/goal`, its evaluator, and running it with `-p`.
- [Message your other Claude Code sessions (Claude Code docs)](https://code.claude.com/docs/en/cross-session-messaging) and [Use Claude Code in the cloud](https://code.claude.com/docs/en/claude-code-on-the-web): coordination between sessions, and moving work to and from the cloud.
- [Best practices: run sessions in parallel (Claude Code docs)](https://code.claude.com/docs/en/best-practices#run-sessions-in-parallel): the short version of the daily routine.
- [Building a C compiler with a team of parallel Claudes (Carlini, Anthropic, 2026)](https://www.anthropic.com/engineering/building-c-compiler): 16 agents, one repository, lock files and frequent merges.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): its lesson notes cover parallel work with worktrees and `.worktreeinclude`.
- [Introduction to subagents (Anthropic Academy)](https://anthropic.skilljar.com/introduction-to-subagents): the subagent basics this part builds on.
- [git-worktree documentation (Git)](https://git-scm.com/docs/git-worktree): the underlying command, including `lock`, `prune` and `repair`.
