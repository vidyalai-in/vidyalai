# fixbot: frozen spec (Parts 13 and 14)

Frozen 2026-12-14 by the Part 13 writer after 2 pilot runs of the Python agent (see "Pilots" below).
The Python reference implementation is `fixbot.py` in this folder; the lab glue (logging, grading, baseline)
is `~/.cache/vidyalai-scratch/cc/lab/c13_sdk.py`. Port exactly what is below. Where this file and the code
disagree, the code is what ran; tell the Part 13 writer.

## Versions

- Claude Code CLI: the installed `claude` 2.1.346 (`shutil.which("claude")` = ~/.local/bin/claude). Pass its
  path explicitly (Python `cli_path`, TS `pathToClaudeCodeExecutable`); do not use a bundled CLI.
- Python SDK: `claude-agent-sdk==0.2.193` (venv: ~/.cache/vidyalai-scratch/c13/venv; bundled CLI 2.1.346).
- TypeScript SDK: `@anthropic-ai/claude-agent-sdk@0.3.346` (c13/ts; bundled CLI 2.1.346).

## Files (read these, do not copy text by hand)

- `append_prompt.md`: appended to the preset system prompt (exact file contents, no trailing edits).
- `schema.json`: the structured-output JSON schema (status enum fixed/not_fixed/gave_up, files_changed,
  tests_run, summary; all required; additionalProperties false).

## Task and prompt

- Tasks: `hard_tasks.load_tasks()` (the original 12 hard tasks), 2 repeats each (rep 0 and 1).
- Work dir: `hard_tasks.task_workdir(task_id)`, then `git config user.name lab` and
  `git config user.email lab@example.invalid` in it.
- User prompt: `hard_tasks.prompt_for(task)` exactly (the issue template). Sent as ONE user message.
  Python uses streaming input (an async generator yielding one user message), which the Python SDK needs for
  `can_use_tool`; TS passes the string.

## Options (all three SDKs)

| Option | Value |
|---|---|
| model | `claude-haiku-5-5` |
| effort | not set (default) |
| permission mode | `acceptEdits` |
| system prompt | preset `claude_code` + append = contents of append_prompt.md |
| setting sources | `["project"]` |
| strict MCP config | true |
| session persistence | off (Python: `extra_args={"no-session-persistence": None}`; TS: `persistSession: false`) |
| max turns | 40 |
| MCP servers | `{"lab": <in-process server named "lab" with the one tool run_tests>}` |
| allowed tools | none set (run_tests is NOT pre-approved, so its calls reach the permission callback) |
| output format | `{"type": "json_schema", "schema": <schema.json>}` |
| settings (inline JSON) | cc_run's sandbox settings (`cc/lab/sandbox-settings.json` with `{HOME}` replaced) merged with `{"permissions": {"allow": ["Bash"]}, "env": {"C13_RUN_ID": <12 random hex chars>}}`; `permissions` merged key-wise so the sandbox file's `deny` list stays. Use your own env key name (e.g. C14_RUN_ID) |
| tool search | default (ENABLE_TOOL_SEARCH unset): run_tests is deferred; Haiku loads it with ToolSearch |
| env | `cc_run.clean_env(hard_tasks.dev_env(wd))`; and the SDK host process itself must have no CLAUDE*/ANTHROPIC* vars (Python merges `env` over os.environ, so c13 deletes them from os.environ at import; TS replaces the env, so pass the clean env). Observed child env CLAUDE* names: CLAUDE_AGENT_SDK_VERSION, CLAUDE_CODE_DISABLE_AUTO_MEMORY, CLAUDE_CODE_ENTRYPOINT, CLAUDE_CODE_SDK_READS_SESSION_STATE, CLAUDE_CONFIG_DIR, CLAUDE_SECURESTORAGE_CONFIG_DIR; no ANTHROPIC_* |
| cwd | the work dir |
| overall timeout | 1200 s wall per run (as cc_run.run) |

Bash approval: by the settings allow rule `Bash` (plus the sandbox's autoAllowBashIfSandboxed); every Bash
command still runs inside Claude Code's sandbox (allowUnsandboxedCommands false). PYTHONPATH comes from env.

## The run_tests tool (in-process MCP, server "lab", tool name "run_tests" -> `mcp__lab__run_tests`)

Description (exact):

> Run pytest on 1 to 5 named test files or pytest node ids, given relative to the repository root (for example tests/test_x.py or tests/test_x.py::TestY::test_z). No globs and no directories. Runs offline with a 300-second limit; returns the exit code and the last 60 lines of output.

Input schema: `{"type": "object", "required": ["paths"], "properties": {"paths": {"type": "array", "items": {"type": "string"}, "minItems": 1, "maxItems": 5}}}`

Validation (return an error result `is_error: true` with the message, do not run anything):
- not a list of 1-5 -> `paths must be a list of 1 to 5 test files or node ids`
- empty string or contains any of `* ? [ ]` -> `not allowed (no globs): '<path>'`
- `wd / path.split("::")[0]` resolved is not inside the resolved work dir, or is not a regular file ->
  `not a test file inside the repository: '<path>'`

Execution: the tool runs in the SDK host process, OUTSIDE Claude Code's sandbox, so it sandboxes pytest itself:

```
bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /home --tmpfs /tmp
      --ro-bind $VENV $VENV --bind $WD $WD
      --unshare-net --unshare-pid --die-with-parent --new-session --clearenv --chdir $WD
      --setenv PATH $PATH --setenv VIRTUAL_ENV $VENV --setenv PYTHONPATH $PYTHONPATH
      --setenv HOME $WD --setenv LANG C.UTF-8
      -- $VENV/bin/python -m pytest -q -p no:cacheprovider <paths...>
```
(PATH, VIRTUAL_ENV, PYTHONPATH from `hard_tasks.dev_env(wd)`; VENV = /tmp/cc-lab-<uid>/venv-hard.)
Timeout 300 s (kill, return `timed out after 300 s`, is_error). Result text: `exit code <n>\n<last 60 lines of
combined stdout+stderr>`.

Probe (c13/probe.json): a test file doing a socket connect to 1.1.1.1:53, a listing of ~ and an
existence check of the hidden-test folder: all 3 fail under bwrap (Network is unreachable; ~
missing); the same file run by a plain subprocess passes all 3. Run the same probe for your port.

## PreToolUse hook (matcher: none = every tool)

- Regex on Bash `tool_input.command` (Python `re.search` semantics):
  `\bpip3?\s+install\b|\bcurl\b|\bwget\b|\bgit\s+push\b`
- On match return `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
  "permissionDecisionReason": "fixbot policy: no package installs, downloads or pushes (there is no network). Work with what is installed."}}`
- Otherwise return `{}`.
- Log every call (both cases) as one JSON line to `<wd.parent>/<wd.name>.audit.jsonl` (outside the repo):
  `{"ts": <unix s>, "event": "PreToolUse", "tool": <name>, "input": <tool_input>, "decision": "deny"|"pass"}`

## Permission callback (can_use_tool / canUseTool)

Allow everything that reaches it, with the input unchanged (`updated_input` = input), and log
`{"ts", "event": "can_use_tool", "tool", "input", "decision": "allow"}` to the same audit file.
In the pilots only `mcp__lab__run_tests` reached it: acceptEdits approves edits, the Bash allow rule approves
shell commands, and read-only tools need no approval.

## Per-run record

To cc_run.USAGE (cc_run's schema: ts, part, arm, task, rep, model, effort, cc_version, api_key_source,
sandbox_enabled, permission_mode, session_id, is_error, subtype, timed_out, num_turns, duration_ms, wall_s,
total_cost_usd, run_cost_usd, input/output tokens, cache_read, cache_write, model_usage, n_tool_calls,
tool_calls, permission_denials, subagents, note, transcript, sandbox_warning), plus a results row with:
resolved + grade (hard_tasks.grade, after saving the diff), structured_output, t_init_s (start of query to
the init system message), t_first_assistant_s, sdk_wall_s, wall time including SDK/process start-up,
terminal_reason, errors, run_tests calls, Bash commands containing "pytest", hook denials, can_use_tool calls,
StructuredOutput calls, sdk_error (exception text if the SDK raised, e.g. after error_max_turns).
Stop if apiKeySource is not "none" or sandbox_enabled is not true. Save the message stream redacted with
cc_run.redact_jsonl (and the git user name) under cc/runs/<part>/<arm>/.

Python records: results in ~/.cache/vidyalai-scratch/c13/results.jsonl (arm "fixbot"; ignore rows whose
note starts with "pilot" and rep 9 rows).

## Pilots

1. toolz-dissoc-factory: resolved, 16 turns, $0.0156, 55 s; ran pytest through Bash (prompt then said "If a
   run_tests tool is available, use it for this"; reworded to the current text).
2. sqlglot-dollar-param-vs-heredoc: not resolved (f2p 1/3) although the structured output said "fixed";
   26 turns, $0.0417, 173 s. Haiku loaded run_tests with ToolSearch (`select:mcp__lab__run_tests`) and ran it
   once on 5 dialect test files (exit 0); the callback saw that one call; no hook denials.
Both pilots: apiKeySource "none", sandbox_enabled true, Claude Code 2.1.346, no session transcript written
under the config dir's projects/.
