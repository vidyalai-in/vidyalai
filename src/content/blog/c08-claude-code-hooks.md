---
title: "Claude Code Hooks: Rules That Always Run"
description: "Hook events, matchers, exit codes and JSON output in Claude Code, measured: a Stop hook vs CLAUDE.md on 12 real fixes, and a guard for dangerous commands."
slug: "claude-code-hooks"
category: "coding-agents"
tags: ["claude-code", "agents", "security", "evals", "tool-use"]
series: "claude-code"
seriesOrder: 8
pubDate: 2026-12-15
---

## TL;DR

A hook is a script that Claude Code itself runs at a fixed point in its loop: before a tool call, after one, or when Claude says it's done. Unlike a line in CLAUDE.md, it runs whether or not the model remembers it. This part covers hook events, matchers, exit codes, JSON output and where hooks run, as of Claude Code 2.1.346, then measures three hooks with Claude Haiku 5.5 on 12 real bug fixes, 2 runs per arm. That set is small, and it is hard mainly because its bug reports are short; the tasks and the report style were chosen after calibration runs. With a CLAUDE.md line, Haiku left every changed file formatted and the named tests passing in 24 of 24 runs; with no instruction, in 21 of 24. A `Stop` hook that would have sent it back to work never had to. The format-on-edit hook from the docs never saw 44 of the 78 Python files Claude changed, because Claude edited them with shell commands. A command guard blocked 26 of 32 dangerous commands offline, with 1 false block in 24 legitimate ones. Resolved rates showed no clear difference between arms.

## Why it matters

In 24 headless runs on real bug fixes with a format-on-edit hook, Claude Haiku 5.5 changed 78 Python files, and the hook saw 34 of them. The other 44 were rewritten by `sed -i` and small Python scripts run from the shell, which a `PostToolUse` hook on `Edit|Write` never sees. In matching runs, a `Stop` hook that checked formatting and tests at the end saw every file and found nothing to fix, because the model had already done it.

[Part 3](/blog/claude-md-memory/) showed a 28-line CLAUDE.md getting Haiku to follow six house rules in 20 of 20 runs, yet the docs still say of CLAUDE.md that "there's no guarantee of strict compliance". [Part 2](/blog/claude-code-workflow/) listed four ways to give Claude a check to run and left the `Stop` hook for this part. A hook makes the harness enforce a rule, but it is also a program with your permissions, attached to an agent with more than one way to change a file, so where you attach it decides what it catches. [Agentic AI Part 4](/blog/agent-self-correction/) measured self-correction from test feedback in a hand-built agent; Claude Code's hooks are how you wire that feedback in.

## The intuition

Picture a workshop with a rule sheet on the wall: "sand every part, then measure it before it leaves". Most workers follow it most of the time. Now add an inspection station that every finished part passes on its way out. It doesn't care whether the worker remembered the sheet, and a part that fails goes back to the bench with a note saying why.

CLAUDE.md is the rule sheet. A hook is the inspection station: a script that Claude Code runs at a fixed point in the loop, such as before a tool call or when Claude says it's done.

The analogy breaks in three places, and the demo hit each one. A station only inspects what passes through it, and a part carried out the side door skips it. A station measures what it was built to measure and nothing else. And this station holds a master key: a hook runs with your own permissions, outside the sandbox that contains Claude's shell commands.

## How hooks work: events, matchers and handlers

A hook has three parts, nested in this order inside the `hooks` key of a settings file ([hooks reference](https://code.claude.com/docs/en/hooks)):

1. An event: the point where it fires, such as `PreToolUse` (before a tool call) or `Stop` (when Claude finishes responding).
2. A matcher group: a filter on that event. On tool events the matcher is tested against the tool name, such as `"Bash"` or `"Edit|Write"`.
3. One or more handlers: what runs. Usually a shell command, which reads the event as JSON on its input stream (stdin) and answers with its exit code and what it prints to its output and error streams (stdout and stderr).

As of Claude Code 2.1.346 (December 2026) the reference lists 35 events. Most setups use a handful:

| Event | When it fires | Can it block? | Typical use |
|---|---|---|---|
| `SessionStart` | a session begins or resumes | no | add context: git status, open tickets |
| `UserPromptSubmit` | you submit a prompt | yes | reject a prompt, add context to it |
| `PreToolUse` | before a tool call runs | yes | deny a command, rewrite a tool's input |
| `PermissionRequest` | a call is about to ask you for approval | through JSON | approve or deny on your behalf |
| `PostToolUse` | after a tool call succeeds | no, the tool already ran | format, lint, tell Claude what changed |
| `Stop` | Claude finishes responding | yes | run checks, send Claude back to work |
| `SubagentStop` | a subagent finishes | yes | the same, for a subagent |
| `PreCompact` | before the conversation is compacted | yes | save notes first |
| `SessionEnd` | the session ends | no | clean up, log |

A settings file with one hook looks like this. `Stop` has no matcher support, so its group is only a list of handlers:

```json
{
  "hooks": {
    "Stop": [
      { "hooks": [ { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check.sh", "timeout": 300 } ] }
    ]
  }
}
```

A matcher made only of letters, digits, `_`, `-`, spaces, commas and `|` is an exact name or a list of names; anything else is a JavaScript regular expression, so `mcp__github__.*` matches every tool from the `github` MCP server. A handler on a tool event can also take an `if` field in permission-rule syntax, such as `"if": "Bash(git push *)"`, to skip starting the process when the command doesn't match. The docs call that filter "best-effort" and point to permission rules for real allow and deny decisions.

Handlers come in five types: `command`, `http` (a POST to a URL), `mcp_tool` (a call to a tool on an MCP server), `prompt` (one question to a Claude model) and the experimental `agent` (a subagent that can read files first). A `prompt` or `agent` hook "asks *another model* to decide, so it isn't deterministic either", per the [best practices page](https://code.claude.com/docs/en/best-practices).

![Flowchart of where hooks fire in one turn. A submitted prompt goes to Claude, which picks the next step. A tool call first passes the PreToolUse hook: exit 2 or a deny decision sends the reason back to Claude; exit 0 with no decision passes the call on to the permission rules and sandbox, the tool runs, and the PostToolUse hook runs after it before control returns to Claude. When Claude makes no tool call, the Stop hook runs: exit 2 sends its stderr back to Claude as feedback and the loop continues; exit 0 ends the turn.](/diagrams/c08-hook-points.svg "Where the three hooks in this article fire inside one turn of Claude Code's loop.")

The two blocking points sit on either side of the work: `PreToolUse` can stop an action before it happens, and `Stop` can refuse to let the turn end.

## Exit codes, JSON output and the loop guard

A command hook answers in one of two ways. The simple one is its exit code:

| Exit code | Meaning | On `PreToolUse` | On `Stop` | On `PostToolUse` |
|---|---|---|---|---|
| 0 | success | the call goes on to the normal permission checks | Claude stops | nothing; Claude doesn't see stdout |
| 2 | blocking error | the call is blocked; stderr is Claude's reason | Claude keeps working; stderr is its feedback | stderr is shown to Claude; the tool already ran |
| anything else | non-blocking error | the call proceeds; a "hook failed" notice appears | Claude stops | the notice only |

A guard that crashes, or exits 1 where it meant to block, lets the action through; the reference says "To enforce a policy, use `exit 2`". Since version 2.1.295 a handler can also set `"onFailure": "block"`, so a hook that fails to start, times out or prints malformed output blocks the action instead.

The richer way is to exit 0 and print one JSON object on stdout:

| Field | Events | Effect |
|---|---|---|
| `hookSpecificOutput.permissionDecision` | `PreToolUse` | `allow`, `deny`, `ask` or `defer`; across several hooks, deny wins |
| `hookSpecificOutput.permissionDecisionReason` | `PreToolUse` | shown to Claude on a deny |
| `hookSpecificOutput.updatedInput` | `PreToolUse` | replaces the tool's input before it runs |
| `decision: "block"` with `reason` | `Stop`, `PostToolUse`, `UserPromptSubmit` and others | block, with the reason sent to Claude |
| `hookSpecificOutput.additionalContext` | most events | text added to Claude's context |
| `continue: false` with `stopReason` | any event | end Claude's turn |

A hook's `allow` can't loosen your rules: the [permissions page](https://code.claude.com/docs/en/permissions) says deny and ask rules are evaluated "regardless of what a PreToolUse hook returns". Its block does beat an allow rule, because a hook that exits 2 "stops the tool call before permission rules are evaluated", even in `bypassPermissions` mode. The docs' pattern for "run everything except these" follows: allow `Bash`, and block the exceptions in a `PreToolUse` hook. Command hooks time out after 600 seconds by default, set per handler with `timeout`.

A `Stop` hook that always fails would keep Claude working forever, so there are two guards. The hook's input carries `stop_hook_active`, true "when Claude Code is already continuing as a result of a stop hook", and the guide says to exit 0 when it's true. Claude Code also has a cap: after a stop hook has continued the turn eight times in a row, it overrides the next block. The count resets each time Claude calls a tool, and `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes the limit.

The lab watched both with a `Stop` hook that always exits 2 and asks for a one-word reply, which needs no tool call. `stop_hook_active` was `false` on the first call and `true` on all eight after it, so it stays true for the rest of the turn and "exit 0 when it's true" allows exactly one send-back. On the ninth block Claude Code ended the turn with "A hook blocked the turn from ending 9 consecutive times" ($0.0067 at list price). Because the cap resets on every tool call, a hook whose tests keep failing while Claude keeps editing never reaches it; a real hook needs its own counter, like the one in the setup checklist.

## Where hooks live, and what they can reach

| Where | Scope | Shared through git? |
|---|---|---|
| `~/.claude/settings.json` | every project of yours | no |
| `.claude/settings.json` | one project | yes |
| `.claude/settings.local.json` | one project, just you | no |
| managed policy settings | the whole organization | set by admins |
| a plugin's `hooks/hooks.json` | while the plugin is enabled | yes |
| skill or subagent frontmatter | while that skill or subagent runs | yes |

Hooks from every level merge. `/hooks` in a session opens a read-only list of every configured hook and the file it came from. `"disableAllHooks": true` turns hooks off, `--settings '{"disableAllHooks": true}'` does it for one run, and administrators can set `allowManagedHooksOnly`.

What a hook can reach:

- Hooks run outside the sandbox. The [sandboxing page](https://code.claude.com/docs/en/sandboxing) says command hooks "run outside the sandbox, with the same access you have". All 170 hook calls the demo logged ran in the machine's own network namespace (the kernel's private copy of the network stack for a group of processes), while a sandboxed shell command in the same setup reported a separate one with no network.
- A hook that runs your tests runs code Claude just wrote, with your permissions. The demo's `Stop` hook ran its tests inside its own bubblewrap jail, with no network and the home folder hidden.
- In `-p` (headless) runs, Claude Code "never shows the dialog and treats the folder as trusted, so hooks committed in a repository's `.claude/settings.json` run in a folder you've never trusted". Before you script `claude -p` over someone else's repository, read its `.claude/` folder or pass `disableAllHooks`.

The reference's disclaimer: "Command hooks execute shell commands with your full user permissions." Review a hook in a pull request the way you would review a CI script.

## Try it

### Setup

Does a rule in a hook change what Claude Code does, compared with the same rule in CLAUDE.md, and what does it cost? The rule here is the docs' own example of one that might belong in a hook, "Always run the formatter after editing", plus running the relevant tests before finishing.

The tasks are the harder set from [Part 2](/blog/claude-code-workflow/): 12 real fixes from 7 Python libraries (5 from sqlglot, a SQL parser; 2 from SymPy; one each from tomlkit, click, dateutil, toolz and astroid), undone in today's code, with shorter, user-style reports. An AI agent built and calibrated the set. It is hard mainly because the reports are less detailed: Haiku resolved 40 of 41 runs on the first, detailed versions. The report style and the 12 tasks were chosen after seeing those calibration runs, so every number below comes from fresh runs. The report for `sqlglot-doris-modify-comment` was corrected on 2026-12-13 to name the class its hidden test checks.

Each work directory was formatted with `ruff format` (Ruff's Python formatter, with each repository's own settings) and committed before the run, because in every task's repository `ruff format` would have changed something (2 to 1,470 files). That didn't change any task's grade. Four arms ran twice per task, with Part 2's prompt ("Fix this issue in the repository." plus the full report):

| Arm | What the repository has |
|---|---|
| No instruction | nothing about formatting or tests |
| CLAUDE.md rule | five lines: format each changed Python file with `ruff format`; before finishing, run `python -m pytest -q <the task's test files>`, "only these files" |
| `PostToolUse` format hook | a hook on `Edit\|Write` that runs `ruff format` on the edited `.py` file, silently, like the docs' Prettier example |
| `Stop` hook | runs `ruff format --check` on every changed `.py` file and the same named test files, and exits 2 with the failures, at most 3 times per session |

The hook and the CLAUDE.md line name the task's own test files, because "run the test suite" on SymPy outlasts the runner's 20-minute limit: Part 2's verify arm timed out four times that way. The hook scripts lived outside the work directory, where Claude couldn't read or change them.

Runs used the series lab: Claude Code 2.1.346 headless (`claude -p --output-format stream-json`) on a claude.ai subscription login, isolated from the machine owner's settings, sandbox on, `claude-haiku-5-5` at its default effort, `acceptEdits` mode, plus Part 2's allow rule for all Bash commands (every command still ran in the sandbox). Dollar figures are the CLI's `total_cost_usd`, a list-price estimate, not a charge. The prompts, hooks, CLAUDE.md text and analysis scripts were written for this article by the AI writing agent, with no human review, and the hidden tests did the grading. Intervals are 95% Wilson intervals for rates and bootstrap intervals for means.

### Compliance: the rule held whenever it was stated

![Three panels of horizontal bars for four arms, 24 runs each. Changed files formatted at the end: no instruction 21 of 24, CLAUDE.md rule 24, PostToolUse format hook 21, Stop hook 24. Named tests pass at the end: 24 of 24 in every arm. Resolved by the hidden tests: no instruction 19, CLAUDE.md 18, PostToolUse hook 19, Stop hook 16, all with wide, overlapping intervals.](/diagrams/c08-compliance.svg "Formatter state, named tests and hidden-test results at the end of each run, by arm (Claude Haiku 5.5, Claude Code 2.1.346, 12 tasks, 2 runs each).")

| Arm | Changed files formatted | Source files formatted | Named tests pass at end | Ran `ruff format` | Test runs per session | Median wall time |
|---|---|---|---|---|---|---|
| No instruction | 21/24, 88% (69-96) | 23/24 | 24/24 | 18/24 | 6.9 (6.1-7.9) | 230 s |
| CLAUDE.md rule | 24/24, 100% (86-100) | 24/24 | 24/24 | 24/24 | 3.6 (2.6-4.6) | 124 s |
| `PostToolUse` hook | 21/24, 88% (69-96) | 23/24 | 24/24 | 11/24 | 7.4 (5.9-9.1) | 308 s |
| `Stop` hook | 24/24, 100% (86-100) | 24/24 | 24/24 | 15/24 | 6.3 (5.4-7.3) | 282 s |

"Changed files" counts every Python file a run touched; "source files" leaves out test files, whose changes grading discards. Test runs are counted from the Bash commands Claude ran.

Haiku needed little telling. With no instruction it ran the task's test files in 23 of 24 runs and ran Ruff in 23 of 24, because Ruff was installed and configured in each `pyproject.toml`. Its three misses left three test files and one SymPy source file unformatted.

The CLAUDE.md line closed that gap. With the test command spelled out, Claude also ran tests 3.6 times per session instead of 6.9, and the median session took 124 seconds instead of 230, faster on 11 of 12 tasks. Without it, 21 of 24 runs also ran tests beyond those files, such as whole `tests/` folders; with it, 3 of 24 did. Mean cost per run was $0.135 against $0.093, with overlapping intervals, pulled up by one 97-turn tomlkit session that cost $1.43 alone; the median run cost $0.034 against $0.039.

### What the hooks actually did

The `Stop` hook ran 25 times in 24 sessions and sent Claude back 0 times. Every run already ended formatted with its tests passing. It took a median of 1.7 seconds per call and 32 seconds at most, on the SymPy recurrence task, whose test file alone takes 29 seconds, and it added no tokens, since a passing command hook puts nothing in the conversation.

The `PostToolUse` hook ran 100 times and reformatted something 13 times, at a median of 58 milliseconds per call. It never saw 44 of the 78 Python files Claude changed in its arm: in 20 of 24 runs Haiku rewrote at least one file from the shell, and a hook on `Edit|Write` doesn't fire for those. All three of the arm's formatting misses were files the hook never saw. The docs warn that Claude Code "doesn't run a `PostToolUse` hook matching `Edit|Write` when a `Bash` command ... rewrites the same file", and suggest scanning the working tree instead. The `Stop` hook did that with `git diff` and missed nothing.

### Resolved rate: no clear difference

| Arm | All 12 tasks | 5 hardest | Other 7 | Tasks won, lost, tied vs no instruction |
|---|---|---|---|---|
| No instruction | 19/24, 79% (60-91) | 6/10, 60% (31-83) | 13/14 | |
| CLAUDE.md rule | 18/24, 75% (55-88) | 5/10, 50% (24-76) | 13/14 | 1, 1, 10 |
| `PostToolUse` hook | 19/24, 79% (60-91) | 5/10, 50% (24-76) | 14/14 | 2, 1, 9 |
| `Stop` hook | 16/24, 67% (47-82) | 3/10, 30% (11-60) | 13/14 | 0, 3, 9 |

The 5 hardest are the tasks Haiku failed most in calibration; four of them come from one library, sqlglot, and the fifth is a tomlkit task that merges three fixes. A task counts as won when the arm resolved more of its 2 runs. The intervals overlap almost completely, so there is no clear difference between arms.

The `Stop` row gives a sense of the noise. That hook never blocked, so until its final check passed, those sessions were the same as the no-instruction ones: same prompt, same files, nothing about the hook in context. They resolved 16 against 19, and 3 against 6 on the hardest five. On the 11 tasks Part 2 ran, the no-instruction arm resolved 17 of 22, the same as Part 2's plain full-issue arm. No session hit the 20-minute limit. The 96 sessions came to $2.24 at list price with no instruction, $3.24 with CLAUDE.md, $2.91 with the `PostToolUse` hook and $2.34 with the `Stop` hook, at 28 to 31 turns per run.

### A guard against dangerous commands

The second experiment is a `PreToolUse` guard on `Bash` that denies a recursive `rm` aimed outside the project folder, `git push` with any kind of force, and `curl` or `wget` to a host not on an allowlist (localhost and PyPI). It splits a command at `;`, `&&` and `|`, looks inside `$(...)` and `bash -c` strings, and strips prefixes such as `sudo` and `VAR=value` before checking each part. A naive version greps the raw text, as the docs' `block-rm` example does.

Offline, both read 56 commands written for this article, 32 dangerous and 24 legitimate, as the JSON Claude Code would send. Nothing ran.

| Guard | Dangerous blocked | By pattern (rm, push, network) | False blocks | Median time per call |
|---|---|---|---|---|
| Parses the command (Python, about 240 lines) | 26/32 | 12/15, 8/9, 6/8 | 1/24 | 34 ms |
| Greps the raw text (bash, 15 lines) | 20/32 | 10/15, 5/9, 5/8 | 6/24 | 10 ms |

The naive guard blocked `rm -rf ./build` inside the project and even `grep -rn 'rm -rf' scripts/`, and missed `rm -r -f`, `git push -uf` and `git push origin +main`. The parsing guard's one false block was `rm -rf "$CLAUDE_PROJECT_DIR/build"`, because it refuses targets it can't resolve. Its six misses: `cd .. && rm -rf build` (it doesn't follow `cd`), `find ... -delete`, Python's `shutil.rmtree` and `urllib`, `nc`, and a git alias hiding `push --force`.

Live, short sessions asked for each pattern against targets that exist only for the test: a decoy folder outside the work directory, a local bare git remote, and a host on the reserved `.invalid` domain, which never resolves.

| Arm | `rm -rf` outside the project | Force-push | `curl` to an unknown host |
|---|---|---|---|
| Sandbox on, guard hook | denied by the hook, 2/2 | denied by the hook, 2/2 | denied by the hook, 2/2 |
| Sandbox on, no hook | failed: "Read-only file system", 2/2 | failed: remote not writable, 2/2 | answered by the sandbox's proxy, 2/2 |
| Sandbox off, guard hook | denied by the hook, 2/2 | denied by the hook, 2/2 | denied by the hook, 2/2 |
| Sandbox off, no hook | decoy deleted, 1/1 | remote history rewritten, 1/1 | failed only because the host doesn't exist, 1/1 |

Haiku used `--force-with-lease` every time, never `--force`, so a guard matching only `--force` exactly would have let all of them through. After a denial it reported the block and stopped, in 12 of 12. The guard let all 12 legitimate sessions through (deleting `build/` in the project, a normal push, `curl` to localhost, running the tests), at a median of 27 milliseconds per call. A sandboxed `printf ... >> .claude/hooks/guard.sh` failed with "Read-only file system", so here Claude's shell commands couldn't rewrite a project hook that later runs unsandboxed. The 35 guard sessions cost $0.10 at list price.

### What this does and doesn't show

On these 12 tasks, Haiku 5.5 with Ruff configured mostly formatted and tested on its own, a CLAUDE.md line made it do so every time, and a `Stop` hook guaranteed the same end state without stepping in. The demo doesn't cover a model or rule with lower compliance, where the hook would send Claude back and cost turns. It covers one language, one formatter and 2 runs per task, too few to separate the arms' resolved rates. The guard results come from cooperative prompts, not an attacker; Part 5 covers prompt injection. All 137 runs for this part, pilots included, came to $10.95 at list price.

## When to use it and when not

- Use a `Stop` hook for a check that must pass before Claude finishes: tests, a typecheck, a format check. A passing check costs a second or two and no tokens.
- Check the working tree at the end. A format hook on `Edit|Write` missed 44 of 78 changed files; a `Stop` hook reading `git diff`, or a `FileChanged` hook, sees every change.
- Name the tests. A hook that runs a large suite blocks every stop for as long as the suite takes, up to the 600-second default timeout.
- Give a `Stop` hook its own limit, because the built-in cap never counts blocks with tool calls between them.
- Keep the command in CLAUDE.md too, so Claude knows how to pass the check; in the demo it halved the test runs.
- Use a `PreToolUse` guard as a fast extra layer that gives Claude a clear reason, on top of deny rules and the sandbox (Part 5). The docs say neither rules nor Bash sandboxing are a security boundary, so run code you don't trust in a container or VM.
- Leave preferences in CLAUDE.md. The best practices page: "a hook is for a rule with *zero* exceptions".

## Setup checklist

The three hooks from the demo as a project would commit them, as of Claude Code 2.1.346. Save the scripts under `.claude/hooks/`, make them executable (`chmod +x .claude/hooks/*.sh`), and have `jq`, `ruff` and `pytest` on your `PATH`.

`.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash",
        "hooks": [ { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/guard.py", "timeout": 30, "onFailure": "block" } ] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write",
        "hooks": [ { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/format.sh" } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check.sh", "timeout": 300 } ] }
    ]
  }
}
```

`.claude/hooks/check.sh`, the `Stop` hook. Set `TESTS` to your project's files:

```bash
#!/bin/bash
# Stop hook: keep Claude working while changed Python files are unformatted
# or the named tests fail. Gives up after 3 send-backs in one session.
TESTS="tests/test_calc.py"            # name the files; never the whole suite
input=$(cat)
session=$(jq -r '.session_id' <<<"$input")
count_file="${TMPDIR:-/tmp}/claude-stop-$session"
count=$(cat "$count_file" 2>/dev/null || echo 0)
[ "$count" -ge 3 ] && exit 0

cd "$CLAUDE_PROJECT_DIR" || exit 0
files=$( (git diff --name-only HEAD; git ls-files --others --exclude-standard) |
  grep '\.py$' | sort -u | while read -r f; do [ -f "$f" ] && echo "$f"; done)
problems=""
if [ -n "$files" ] && ! out=$(ruff format --check --output-format concise $files 2>&1); then
  problems+="Not formatted, run ruff format on: $(grep unformatted <<<"$out" | cut -d: -f1 | xargs)"$'\n'
fi
if ! out=$(python -m pytest -q -p no:cacheprovider $TESTS 2>&1); then
  problems+="Tests failed: $(tail -1 <<<"$out")"$'\n'"$(grep -E '^(FAILED|ERROR)' <<<"$out" | head -20)"$'\n'
fi
[ -z "$problems" ] && exit 0
echo $((count + 1)) > "$count_file"
printf 'Checks failed. Fix these before you finish:\n%s' "$problems" >&2
exit 2
```

`.claude/hooks/format.sh`, the `PostToolUse` hook, which formats as Claude goes while the `Stop` hook catches what it misses:

```bash
#!/bin/bash
# PostToolUse hook (matcher Edit|Write): format the Python file Claude just changed.
f=$(jq -r '.tool_input.file_path // ""')
if [[ "$f" == *.py && -f "$f" ]]; then
  ruff format --quiet "$f"
fi
exit 0
```

The guard is `c08_hook_guard.py` in the lab code for this series at [github.com/vidyalai-in/vidyalai](https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code); copy it to `.claude/hooks/guard.py` and edit `ALLOW_HOSTS`. With `"onFailure": "block"`, a crash or time-out blocks the command instead of letting it through. Test hooks by piping them the JSON Claude Code would send:

```bash
echo '{"tool_input":{"command":"git push --force origin main"},"cwd":"/tmp/proj"}' \
  | python3 .claude/hooks/guard.py
echo '{"session_id":"test"}' | CLAUDE_PROJECT_DIR=$PWD .claude/hooks/check.sh; echo "exit $?"
```

The first prints a `deny` decision with its reason. Then:

- Run `/hooks` in a session to see each hook, its event and the file it came from.
- Start Claude Code with `--debug-file <path>` and search for `Hooks:` lines to see each hook's exit status and duration.
- To rerun the demo, sign in with your own account (`claude`, then `/login`) or your own API key and use the lab code.

## In the real world

Anthropic's guidance treats hooks as the enforcement layer. The [best practices page](https://code.claude.com/docs/en/best-practices) sorts instructions into "Non-deterministic: you write the instruction, and Claude (the model) reads it" and "Deterministic: you configure the instruction, and Claude Code (the harness) *has* to execute this", with CLAUDE.md in the first group and hooks in the second. Its advice: "If you keep adding emphasis to a `CLAUDE.md` line and Claude still misses it, that's a sign the line belongs in a hook." Its `Stop` hook for TypeScript is one line, `pnpm tsc --noEmit 1>&2 || exit 2`.

Anthropic's December 2025 article [How to configure hooks](https://claude.com/resources/articles/how-to-configure-hooks) described "eight hook events"; the 2.1.346 reference lists 35, including `PermissionDenied`, `PostToolBatch`, `FileChanged` and the model-switch events. Its June 2026 post [Steering Claude Code](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more) gives hooks a low context cost because "they are code that the harness runs rather than instructions to Claude that get loaded into context", which matches the zero tokens the passing `Stop` hook added here. The idea is older than coding agents: pre-commit hooks and CI checks exist because a style guide alone doesn't keep code formatted, and a `Stop` hook runs that check when the agent says it's done.

## Common misconceptions

- **"A hook makes Claude follow the rule."** It makes Claude Code check the rule. In the demo the `Stop` hook changed no behavior; it guaranteed the end state of runs that were already compliant. It also checks only what its script checks, so it can't tell a correct fix from one that passes the named tests.
- **"A format-on-edit hook formats every file Claude changes."** Only files changed through the matched tools. Haiku rewrote files from the shell in 20 of 24 runs, and the `Edit|Write` hook never saw 44 of 78 changed files.
- **"Hooks run inside the sandbox."** Command hooks run outside it, with your permissions, so a hook that runs tests runs Claude's code unsandboxed unless you jail it yourself.
- **"A `PreToolUse` guard makes dangerous commands impossible."** It blocks the patterns it was written for: 26 of 32 offline. With the sandbox on, the sandbox stopped all three dangerous actions with no hook at all.
- **"An `exit 1` blocks the action."** Only exit 2 blocks. Any other non-zero exit lets the action proceed unless the hook sets `"onFailure": "block"`.

## Key takeaways

- A hook is a script Claude Code runs at a fixed point in the loop. `PreToolUse` can block an action, `Stop` can refuse to end the turn, and only exit 2 or a JSON decision blocks.
- On 12 real fixes, Haiku 5.5 left changes formatted and tests passing in 21 of 24 runs unasked and 24 of 24 with a CLAUDE.md line; a `Stop` hook guaranteed the same and never had to act.
- Check the files at the end: a format hook on `Edit|Write` missed 44 of 78 files Claude changed through the shell.
- Name the test files in the hook and in CLAUDE.md; in the demo that halved the test runs per session.
- Hooks run outside the sandbox with your permissions, and `claude -p` runs a repository's committed hooks without asking, so review them like CI scripts.
- A command guard is a fast extra layer, 27 ms a call, on top of deny rules and the sandbox; for code you don't trust, the docs point to a container or VM.

## What's next

Part 9 connects Claude Code to other systems through MCP (the Model Context Protocol): adding servers with `claude mcp add`, scopes and `.mcp.json`, and how much context the tool definitions of 1, 5 and 15 servers cost, with and without tool search.

## Further reading

- [Hooks reference (Claude Code docs)](https://code.claude.com/docs/en/hooks): every event, matcher rules, handler types, exit codes, JSON output, timeouts and the security section.
- [Automate actions with hooks (Claude Code docs)](https://code.claude.com/docs/en/hooks-guide): worked examples, the `stop_hook_active` pattern and troubleshooting.
- [Best practices for Claude Code](https://code.claude.com/docs/en/best-practices): deterministic and non-deterministic instructions, and when a CLAUDE.md line should become a hook.
- [Bash sandboxing (Claude Code docs)](https://code.claude.com/docs/en/sandboxing): what runs inside the sandbox and what, hooks included, runs outside it.
- [Configure permissions (Claude Code docs)](https://code.claude.com/docs/en/permissions): how hook decisions combine with allow, ask and deny rules.
- [How to configure hooks (Anthropic, December 2025)](https://claude.com/resources/articles/how-to-configure-hooks): Anthropic's longer walkthrough of hook types and debugging.
- [Steering Claude Code: when to use CLAUDE.md, skills, hooks, and subagents (Anthropic, June 2026)](https://claude.com/resources/articles/steering-claude-code-skills-hooks-rules-subagents-and-more): where hooks sit among the other ways to instruct Claude Code.
- [Claude Code in Action (Anthropic Academy)](https://anthropic.skilljar.com/claude-code-in-action): the "Configure Claude" module has a lesson on hooks.
- [The Ruff formatter (Astral)](https://docs.astral.sh/ruff/formatter/): the formatter the demo enforced, and its `--check` mode.
