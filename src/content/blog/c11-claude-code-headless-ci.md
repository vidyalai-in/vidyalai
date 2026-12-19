---
title: "Headless Claude Code: Scripts, CI and Code Review"
description: "claude -p flags, CI sign-in and Anthropic's review options, measured: a headless reviewer on 20 real pull requests with planted bugs, $0.003 to $0.11 a review."
slug: "claude-code-headless-ci"
category: "coding-agents"
tags: ["claude-code", "agents", "evals", "structured-output", "cost"]
series: "claude-code"
seriesOrder: 11
pubDate: 2026-12-21
---

## TL;DR

`claude -p` runs Claude Code with nobody at the keyboard: one prompt in, one answer out, then exit. This part covers the flags that make such a run safe to leave alone, how a CI job signs in, the GitHub Actions and GitLab integrations, and Anthropic's several review products, as of Claude Code 2.1.346. Then it measures a headless reviewer on 20 pull requests built from real merged fixes in 11 Python projects, 13 of them with one planted bug and 7 clean. Claude Haiku 5.5 with three read-only tools found the planted bug in 24 of 26 runs (95% CI 76 to 98%), at a list-price estimate of $0.007 a review. Claude Sonnet 5.5 found 13 of 13 at about 16 times the cost. The bundled `/code-review` skill found 20 of 26 at its `low` level, the cheapest arm, and 12 of 13 at `medium`. The set is small and all Python, and it sits near its ceiling: the plants are single-line bugs, and most arms catch nearly all of them. Of 144 findings that weren't the planted bug, the AI writing agent that ran the test reproduced 48 as real problems introduced by the upstream changes themselves (16 distinct problems in 8 of the 20 fixes), and judged 38 wrong. A GitHub Actions version of the same reviewer, run once on a private throwaway repository, found its planted bug and failed the check.

## Why it matters

Claude Haiku 5.5, run headless with only `Read`, `Grep` and `Glob`, found a planted bug in 24 of 26 reviews of real pull requests, for less than a cent each. At that price a review on every push is cheap; the hard part is making the run safe to leave unattended and making its output something a script can trust.

Everything earlier in this series happened in a terminal you were watching, where a permission prompt meant you made a choice. In CI there is nobody to ask. A run that is refused every edit, as [Part 5](/blog/claude-code-permissions/) showed when `claude -p` with no mode fixed 0 of 10 bugs, fails quietly. A run that returns nothing can look like a clean review.

## The intuition

Think of a night-shift inspector who works alone. Before you go home you leave written instructions, a form to fill in, a locked cabinet of tools they may use, a clock and a petty-cash limit. Nobody is there to answer questions, so anything they would have asked becomes a "no". In the morning you read the form.

`claude -p` is that shift. The prompt is the instructions, `--json-schema` is the form, `--tools` and the permission mode are the cabinet, and `--max-turns` and `--max-budget-usd` are the clock and the cash. CI is the morning: a script reads the form and decides whether the build passes.

The analogy breaks in two places. A human inspector who finds nothing writes "nothing found"; a headless run can also hand back an empty form because it never got going, and a script that doesn't check for that reads it as a clean bill. And the same inspector on the same part on two nights can reach different verdicts, so one review of one change tells you little. Agentic AI [Part 11](/blog/agent-evals/) measured that run-to-run noise for coding agents; here every Haiku arm ran each pull request twice.

## Headless mode: `claude -p` in a script

Headless mode means running Claude Code with `-p` (or `--print`): one task, no interactive session, exit when done. The [headless page](https://code.claude.com/docs/en/headless) describes it as running Claude Code programmatically. It uses the same agent loop, tools and context handling as an interactive session. What changes is who answers questions: in a `-p` run nobody does.

Three output formats, set with `--output-format`:

| Format | What you get | Use it for |
|---|---|---|
| `text` (default) | the final answer as plain text | piping into another command |
| `json` | one JSON object: `result`, `session_id`, `total_cost_usd`, usage, and `structured_output` if you asked for it | scripts that branch on the outcome |
| `stream-json` | one JSON event per line as the run goes (needs `--verbose`) | logging every tool call, live progress |

[Part 1](/blog/how-claude-code-works/) traced a run through `stream-json`. For CI, `json` is usually enough. Add `--json-schema '<schema>'` and the response carries a `structured_output` field that matches a [JSON Schema](https://json-schema.org/) you supply. The docs add the warning a CI script needs: "If a run ends without valid structured output, for example because Claude declined the request, the response has no `structured_output` field." The [structured outputs page](https://code.claude.com/docs/en/agent-sdk/structured-outputs) goes further: a `success` result subtype "doesn't by itself mean the run produced an answer", so check `is_error` and the field itself.

The flags that keep an unattended run inside a fence, from the [CLI reference](https://code.claude.com/docs/en/cli-reference):

| Flag | What it does |
|---|---|
| `--tools "Read,Grep,Glob"` | the only built-in tools Claude can see; leave out `Edit`, `Write` and `Bash` for a read-only reviewer |
| `--allowedTools "Bash(git diff *)"` | tools or commands that run without a prompt; others stay visible but need approval |
| `--disallowedTools "Edit"` | deny rules; a bare tool name removes the tool |
| `--permission-mode dontAsk` | refuse anything that would prompt; "useful for locked-down CI runs" |
| `--max-turns 10` | stop after that many agentic turns; no limit by default |
| `--max-budget-usd 0.25` | stop once the client-side cost estimate reaches this; "Spend can pass the cap" |
| `--resume <id>`, `--no-session-persistence` | continue an earlier run by its session ID, or keep nothing on disk |

Since version 2.1.302 a `-p` run with no mode set starts in Manual mode, where any call that needs approval is denied. Choose the mode on purpose. Exit codes are simple: 0 on success, nonzero when the run fails, so a script can branch on `$?`. A bad flag is reported on stderr before the run starts; a failure inside the run is printed "as the result on stdout".

Two warnings from the docs matter for CI. Without `--bare`, "`claude -p` runs the hooks in a project's `.claude/settings.json` and connects the MCP servers in its `.mcp.json`, even in a folder you've never trusted" ([Part 8](/blog/claude-code-hooks/) covered hooks). A pull request can change those files. The `--bare` flag skips discovery of hooks, skills, plugins, MCP servers, auto memory and CLAUDE.md, and the docs say it "will become the default for `-p` in a future release". It also ignores your claude.ai login and needs `ANTHROPIC_API_KEY` or an `apiKeyHelper`. This series runs its demos on a subscription login, so it can't use `--bare`; the lab gets similar isolation from a clean config directory and `--setting-sources project`.

## Signing in when nobody is at the keyboard

A CI job can't open a browser to log in. The [authentication](https://code.claude.com/docs/en/authentication) and [GitHub Actions](https://code.claude.com/docs/en/github-actions) pages offer three routes:

| Route | How | Billed to | Fits |
|---|---|---|---|
| API key | `ANTHROPIC_API_KEY` from the Claude Console, stored as a CI secret | the key's organization, per token | shared team pipelines |
| Subscription token | `claude setup-token` prints a one-year OAuth token; store it as `CLAUDE_CODE_OAUTH_TOKEN` | your Pro, Max, Ultra, Team or Enterprise plan | your own repositories |
| Cloud provider | Bedrock, Google Cloud or Microsoft Foundry, through OIDC | your cloud account | companies already on one |

The docs steer shared pipelines to an API key, "since an OAuth token is tied to the subscription of the person who ran `claude setup-token`." The [legal and compliance page](https://code.claude.com/docs/en/legal-and-compliance) is firmer: OAuth authentication "is designed to support ordinary use of Claude Code", and developers building products or services "should use API key authentication". A token in your own repository's CI is ordinary use; a pipeline that serves other people belongs on a key.

## Claude Code in CI: GitHub Actions and GitLab

[anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) wraps Claude Code for GitHub Actions. Its major version is `v1` (the newest tag on 14 December 2026 was `v1.0.298`). It installs Claude Code on the runner and works in one of two modes: with no `prompt` input it waits for `@claude` in a comment and replies; with a `prompt` it runs on whatever event triggered the workflow. The main inputs are `prompt`, `claude_args` (any CLI flag), the credential (`anthropic_api_key` or `claude_code_oauth_token`) and `github_token`. With `--json-schema` in `claude_args`, the validated JSON comes back as the step output `structured_output`, and the action's [usage guide](https://github.com/anthropics/claude-code-action/blob/main/docs/usage.md) says to pass it to scripts through `env:`, because a `${{ }}` expression is pasted into the script before the shell reads it, "so a quote or other shell syntax in Claude's answer can break the script or run as a command".

Three defaults are worth knowing before you copy a workflow:

- By default the action uses auto mode, "where a safety review decides tool calls that your allow rules don't cover" ([security guide](https://github.com/anthropics/claude-code-action/blob/main/docs/security.md)). The guide calls it "a review, not a boundary". If you want `--allowedTools` to be the whole list, set a permission mode in `claude_args`: the guide suggests `acceptEdits` or `default`, and `dontAsk`, used here, refuses everything else outright.
- The user who triggers it needs write access, bots are rejected unless listed in `allowed_bots`, and pull requests from forks are skipped unless `allow_fork_prs` is `true`.
- It doesn't trust the branch it reviews. The run's log showed it "Restoring .claude, .mcp.json, .claude.json, .gitmodules, .ripgreprc, CLAUDE.md, CLAUDE.local.md, AGENTS.md, .husky from origin/main (PR head is untrusted)", so a pull request can't rewrite the reviewer's own instructions.

The [GitLab CI/CD integration](https://code.claude.com/docs/en/gitlab-ci-cd) is in beta and "maintained by GitLab". There is no wrapper: the documented job installs Claude Code in a container and calls `claude -p` with a permission mode, an `--allowedTools` list and a masked API key variable, much like the script in the setup checklist below.

## Code review: what Anthropic ships

Anthropic offers several review products with overlapping names. Everything in this table comes from the linked docs; only `/code-review` was run for this article.

| Option | Where it runs | Who can use it | What it does |
|---|---|---|---|
| [`/code-review`](https://code.claude.com/docs/en/code-review-local) (alias `/review`) | your own session, including `claude -p` | any plan | reviews your branch, a PR or a commit range at a level from `low` to `max`; `--fix` applies findings, `--comment` posts them |
| [Code Review](https://code.claude.com/docs/en/code-review) (managed) | Anthropic's infrastructure, through the Claude GitHub App | Team and Enterprise | reviews every PR or on `@claude review`, at Quick, Standard or Deep; inline comments and a check run; billed as usage credits |
| [Ultrareview](https://code.claude.com/docs/en/ultrareview) (`/code-review ultra`) | a cloud sandbox | claude.ai sign-in; research preview | a fleet of agents that reproduce each finding, in 5 to 15 minutes; 3 free runs on Pro, Max and Ultra, then usage credits |
| [Claude Approvals](https://code.claude.com/docs/en/approvals) | a GitHub check | Team and Enterprise; public beta | `.claude/approvals.yml` sets how many people must approve each path, and where Claude may approve |
| [PR Steward](https://code.claude.com/docs/en/pr-steward) | cloud sessions on your PRs | Team and Enterprise; public beta | pushes fixes for failing checks, conflicts and review comments; "designed not to approve or merge" |
| [`/ship` and `/steward`](https://code.claude.com/docs/en/ship-command) | your terminal session | v2.1.330 or later; the GitHub CLI for GitHub repositories | `/ship` commits, pushes, opens the PR, runs `/code-review` and watches the PR; `/steward` only watches |

`/code-review` is the one to script. It is a bundled skill, and it follows your CLAUDE.md "including in a non-interactive `-p` run". At `low` it "reports the findings it's most confident in, so you see fewer false positives"; from `medium` up it broadens coverage. In `-p`, Claude Code waits for the review and puts the findings in the response.

Ultrareview is Anthropic's cloud review, started by `/code-review ultra`, and the one you don't want in a script by accident: after the free runs it costs "typically $5 to $25 in usage credits depending on the size of the change". A `claude -p '/code-review ultra'` run exits before the findings arrive; the `claude ultrareview` subcommand waits for them and is the documented way to call it from CI. It wasn't run for this article.

Scheduled work has three homes in the [scheduling docs](https://code.claude.com/docs/en/scheduled-tasks): cloud scheduled tasks (formerly routines; Pro and up; research preview, with hourly run limits), Desktop scheduled tasks on your own machine, and `/loop` inside an open session. A plain cron job that calls `claude -p` is a fourth, and the only one you fully control.

## Try it: a headless reviewer on 20 pull requests

Given a pull request, does a headless review find a bug that the change introduced, and what else does it report?

### The pull requests

Each is a real merged fix from one of 11 open-source Python projects (sqlglot, sympy, toolz, tomlkit, cachetools, mistune, click, dateutil, astroid, sqlparse and humanize), taken from task sets used earlier in this series. The base branch is the commit before the fix; the PR branch adds the fix's source change and its own tests, as one commit with the upstream title. In 13 PRs one small bug was planted in the fix: five wrong conditions, three off-by-ones, two missing checks or calls, two logic slips and one swallowed error. The other 7 PRs are clean. The PR's own tests catch 8 of the 13 plants; the other 5 pass the tests, and for each a short repro passes on the real fix and fails on the planted one. (One dateutil time-zone test fails on the real fix too in this environment; it is unrelated.)

### How the reviewers ran

All runs used `claude -p` with Claude Code 2.1.346, `--permission-mode dontAsk`, the same `--json-schema` (a list of findings with file, line, severity and description), and the PR diff in the prompt. The `/code-review` arm instead got the command as its prompt and read the diff itself.

| Arm | Model | Tools | Runs |
|---|---|---|---|
| Read-only | Haiku 5.5 | `--tools Read,Grep,Glob` | 20 PRs × 2 |
| May run tests | Haiku 5.5 | adds Bash in a sandbox with no network; "you may run" the PR's test files | 20 × 2 |
| `/code-review low` | Haiku 5.5 | the skill; Bash in the sandbox, `Edit` and `Write` disallowed | 20 × 2 |
| `/code-review medium` | Haiku 5.5 | same | 20 × 1 |
| Read-only | Sonnet 5.5 | `--tools Read,Grep,Glob` | 20 × 1 |

Bash calls were pre-approved with a settings rule, and every one ran inside Claude Code's sandbox. Runs used a subscription login, so dollar figures are list-price estimates, not charges.

A finding counted as a detection if a script placed it within 3 lines of the plant or in the same function, and it described the planted bug, judged against a written description of each plant. Every other finding was then re-checked, mostly by running a short snippet on the code before and after the PR. Both judgments were made by the AI writing agent that ran this test, with no human review. Counting findings that described the bug from somewhere else, such as a failing test, would add one run each to the test-running arm and to `medium`.

| Arm | Planted bug found | 95% CI | Wrong findings per run | List-price estimate per review | Median wall time |
|---|---|---|---|---|---|
| Haiku, read-only | 24/26 (92%) | 76 to 98% | 0.23 | $0.0066 | 18 s |
| Haiku, may run tests | 25/26 (96%) | 81 to 99% | 0.13 | $0.0089 | 24 s |
| Haiku, `/code-review low` | 20/26 (77%) | 58 to 89% | 0.38 | $0.0033 | 15 s |
| Haiku, `/code-review medium` | 12/13 (92%) | 67 to 99% | 0.40 | $0.0123 | 45 s |
| Sonnet, read-only | 13/13 (100%) | 77 to 100% | 0.05 | $0.108 | 16 s |

![Two-panel bar chart for five reviewer arms with 95% Wilson intervals. Planted bug found: Haiku read-only 24 of 26, Haiku with tests 25 of 26, /code-review low 20 of 26, /code-review medium 12 of 13, Sonnet 13 of 13. Runs with a wrong finding: 7 of 40, 5 of 40, 9 of 40, 7 of 20 and 1 of 20.](/diagrams/c11-review.svg)

### Results

The intervals overlap almost everywhere. With 13 planted bugs, this set can't rank Haiku read-only against Haiku with tests or against Sonnet. It can say that every arm catches most single-line bugs in a focused diff, and that the misses cluster. One plant caught out every Haiku arm: a sqlglot parser change where `not show or self._curr` became `not show and self._curr`, so a statement with trailing tokens was returned with the rest silently dropped. Read-only Haiku missed it in both runs, the test-running arm in one of two; Sonnet found it, and so did `/code-review medium`, though it pointed at the failing test rather than the changed line. The `low` skill also missed a removed `functools.update_wrapper` call in cachetools in both runs; its output said it had done a "diff-only, no verification pass".

The 5 plants that pass the PR's own tests matter most, because no test in CI would have caught them. Read-only Haiku, the test-running arm, `medium` and Sonnet found all of them in every run; `low` found 8 of 10.

Letting Haiku run tests didn't change detection much, but it changed what else it said. It ran tests in all 40 runs, about 1.25 test commands each, and its extra findings were the most often right: 17 of 36 reproduced as real problems, against 10 of 36 for read-only Haiku. Read-only Haiku tried to call Bash in 12 of 40 runs and got "No such tool available" each time, so `--tools` held.

### The other findings

Of 144 findings across all arms that weren't the planted bug, the re-check found:

| Verdict | Count | Example |
|---|---|---|
| Real problem the upstream change introduced | 48 | a merged sqlglot change that turns `'owner''s note'` into `'owner''''s note'` when transpiled to MySQL |
| Real, but already there before the PR | 31 | an empty mistune block quote that vanishes on round-trip, on both branches |
| Plausible, not reproduced | 27 | an order-dependence claim in sympy with no failing input |
| Wrong | 38 | a "missing import" that was imported at line 7 |

The 48 cover 16 distinct problems in 8 of the 20 upstream fixes as merged: behaviour changes and regressions that the projects' own review and tests let through. That makes "no findings on a clean PR" a poor target. Read-only Haiku said something in 9 of 14 runs on clean PRs, and much of what it said held up. Rep-to-rep agreement on detection was 13 of 13 PRs for read-only Haiku, 12 of 13 with tests and 11 of 13 for `low`.

None of the 60 `/code-review` runs returned `structured_output`, though they were given the same `--json-schema`. The findings came back as text in the `result` field, in a different layout at each level, twice as a JSON list pasted into the text (once not valid JSON), and the lab parsed file and line from it. Their `num_turns` was 0 and the result's usage block was empty, while `modelUsage` held the tokens. A CI script that reads only the schema field would get nothing from this skill on every run.

### Guardrails

Three short Haiku runs checked the caps. With `--max-budget-usd 0.002` the run stopped after one turn with subtype `error_max_budget_usd`, `is_error` true and an empty result, and its cost estimate ended at $0.0030, 50% over the cap. With `--max-turns 2` it stopped with `error_max_turns`, reporting 3 turns. Neither returned `structured_output`, so `review.sh` below would exit 2 instead of passing. `/code-review low` with no schema at all found the bug and returned it as text.

### The same review in GitHub Actions

The same reviewer ran once as a workflow on a private throwaway repository, since deleted, with a toy PR that removes a membership check from a `dissoc` helper so a missing key raises `KeyError`. It was signed in with a `claude setup-token` OAuth token stored as a repository secret. The action installed Claude Code 2.1.345, ran Haiku for 5 turns (27 seconds for the step, 45 seconds for the job) and returned one finding at the right line, severity `high`, with the failing input. Its attempt to run a Python repro was refused, since only `git diff` was allowed; it said so in the finding. The next step posted the comment and failed the check on the high-severity finding. The action reported a list-price estimate of $0.007.

## When to use it and when not

The [support-bot eval suite](/blog/support-bot-eval-suite/) post gated releases on a test suite in CI. A headless reviewer adds a model's judgment to that. Use it when a second reader on every PR is worth a cent to a few cents, and when you can act on findings that are right most of the time but not always. It is good at a focused diff where the bug is visible in the change and its neighbours. Give it the diff, read-only tools and a schema, and gate only on high severity.

Use the test-running variant, inside a sandbox, when you want fewer wrong findings and can afford a few seconds more. Use a bigger model, or managed Code Review if you are on Team or Enterprise, when misses are costly and the changes are large; the misses here were subtle logic changes.

Don't block merges on any finding: most runs on clean PRs said something, and even real findings were often about code the PR didn't touch. Don't give it write tools in CI, don't run it on fork PRs with secrets, don't let it load a branch's own `.claude` settings, and keep ultrareview out of loops.

## Setup checklist

The scripts use flags and keys from the Claude Code 2.1.346 docs. Sign in first (`claude`, then `/login`), or export your own `ANTHROPIC_API_KEY`. You need `git` and `jq`. The lab code for this series is at https://github.com/vidyalai-in/vidyalai/tree/main/code/claude-code; run it with your own login or API key.

`review.sh` reviews the current branch against `main`. It puts the diff in the prompt, gives Claude read-only tools, caps turns and spend, and tells "no findings" apart from "no review":

```bash
#!/bin/bash
# review.sh: headless review of this branch against main. Prints findings as JSON.
# Exit 0: no high-severity finding. Exit 1: at least one. Exit 2: the review failed.
set -uo pipefail
schema='{"type":"object","properties":{"findings":{"type":"array","items":{"type":"object",
"properties":{"file":{"type":"string"},"line":{"type":"integer"},"severity":{"type":"string",
"enum":["high","medium","low"]},"description":{"type":"string"}},
"required":["file","line","severity","description"]}}},"required":["findings"]}'
prompt="Review the pull request whose diff is below. Report only correctness bugs it
introduces, with file, line in the new file, severity and a short description. Read the
surrounding code where you need it. Do not modify files.

<diff>
$(git diff main...HEAD)
</diff>"
out=$(claude -p "$prompt" --model claude-haiku-5-5 --tools "Read,Grep,Glob" \
  --permission-mode dontAsk --max-turns 20 --max-budget-usd 0.25 \
  --output-format json --json-schema "$schema") || { echo "claude exited $?" >&2; exit 2; }
if ! jq -e '.is_error == false and .structured_output != null' >/dev/null <<<"$out"; then
  echo "no findings returned: $(jq -r '.subtype + ": " + (.result // "")' <<<"$out")" >&2; exit 2
fi
jq '.structured_output.findings' <<<"$out"
jq -e '[.structured_output.findings[] | select(.severity == "high")] | length == 0' >/dev/null <<<"$out"
```

Run it before you push (`./review.sh || echo "look before you push"`), or from cron for a nightly pass. In a crontab, `%` must be escaped:

```bash
0 6 * * 1-5  cd /srv/repo && git fetch -q && ./review.sh > reports/review-$(date +\%F).json 2>&1
```

To use the bundled reviewer instead, pass the skill as the prompt and read the findings from `result`, since it doesn't fill `structured_output`. This variant allows only `git` commands, a narrower rule than the lab's sandboxed Bash:

```bash
claude -p "/code-review low main...HEAD" --model claude-haiku-5-5 --permission-mode dontAsk \
  --tools "Read,Grep,Glob,Bash,Skill" --allowedTools "Bash(git *)" \
  --max-budget-usd 0.25 --output-format json |
  jq -er 'if .is_error or (.permission_denials | length > 0)
    then "review incomplete: \(.result)\n" | halt_error(2) else .result end'
```

Name the reading tools in `--tools` only. Reads inside the project need no rule, and a bare `Read`, `Grep` or `Glob` in `--allowedTools` [also allows paths outside it](https://code.claude.com/docs/en/permissions). An earlier version of this article made that mistake here and in the workflow below.

The last lines catch refused commands. The skill sometimes wraps its git commands in parentheses, which `Bash(git *)` didn't match in Claude Code 2.1.353. The review then stops, but the run still reports success. That happened in 10 of 30 runs on a one-line change, so expect to rerun it about a third of the time.

For GitHub Actions, add a repository secret, then commit `.github/workflows/claude-review.yml`. This is the review job that ran, minus its `concurrency` block and artifact upload, and with `Read`, `Grep` and `Glob` moved from `--allowedTools` to `--tools`. The new arguments were tested with `claude -p` on a small repository, not in Actions. For a shared pipeline, swap the token line for `anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}`.

```yaml
name: Claude review
on:
  pull_request:
    types: [opened, synchronize, reopened]
jobs:
  review:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0
      - id: review
        uses: anthropics/claude-code-action@v1
        with:
          claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}
          github_token: ${{ secrets.GITHUB_TOKEN }}
          prompt: |
            Review this pull request: the changes are `git diff origin/${{ github.base_ref }}...HEAD`.
            Report only correctness bugs the change introduces, not style. Do not modify files.
            For each finding give file, line (in the new file), severity (high, medium or low)
            and a one- or two-sentence description. Return an empty list if there are none.
          claude_args: |
            --model claude-haiku-5-5 --max-turns 8 --max-budget-usd 0.50
            --permission-mode dontAsk --tools "Read,Grep,Glob,Bash" --allowedTools "Bash(git diff *)"
            --json-schema '{"type":"object","properties":{"findings":{"type":"array","items":{"type":"object","properties":{"file":{"type":"string"},"line":{"type":"integer"},"severity":{"type":"string","enum":["high","medium","low"]},"description":{"type":"string"}},"required":["file","line","severity","description"]}}},"required":["findings"]}'
```

The step after it reads the output through `env:`, posts a comment and fails on high severity:

```yaml
      - name: Post findings and fail on high severity
        if: steps.review.outputs.structured_output != ''
        env:
          OUTPUT: ${{ steps.review.outputs.structured_output }}
          GH_TOKEN: ${{ github.token }}
          PR: ${{ github.event.pull_request.number }}
        run: |
          {
            echo "Claude review: $(jq '.findings | length' <<<"$OUTPUT") finding(s)"
            jq -r '.findings[] | "- `\(.file):\(.line)` [\(.severity)] \(.description)"' <<<"$OUTPUT"
          } > review.md
          gh pr comment "$PR" --repo "$GITHUB_REPOSITORY" --body-file review.md
          jq -e '[.findings[] | select(.severity == "high")] | length == 0' <<<"$OUTPUT"
```

![Flowchart of the CI review: a pull request starts an Actions job, which checks out the code with .claude settings restored from the base branch, runs claude -p with read-only tools and caps, then posts findings and fails the check if any is high severity, or fails if no structured output came back.](/diagrams/c11-ci-review.svg)

Then:

- Keep an explicit `--permission-mode` (`dontAsk`, `default` or `acceptEdits`) when you rely on `--allowedTools` as the full list; the action otherwise runs in auto mode.
- Add a `concurrency` group keyed on the PR number with `cancel-in-progress: true`, so quick pushes don't stack runs.
- Put review rules in CLAUDE.md; the action reads it from the base branch.
- Claude can also start `/code-review` on its own when you ask for a review in plain words. To stop that, add `"skillOverrides": {"code-review": "user-invocable-only"}` to settings.

## In the real world

Anthropic says it runs its managed Code Review "on nearly every PR at Anthropic", and that the share of pull requests getting substantive review comments went from 16% to 54% ([Bringing Code Review to Claude Code](https://claude.com/blog/code-review), Anthropic, March 2026). The same post reports findings on 84% of pull requests over 1,000 changed lines (7.5 issues on average) and on 31% of those under 50 lines (0.5 on average), with "less than 1% of findings are marked incorrect" by engineers. It puts the average review at about 20 minutes and $15 to $25. Anthropic's deputy CISO wrote in July 2026 that Claude authors "about 80% of the code merged into our codebase", and credited the rise from 16% to 54% to "requiring the agents to write a proof that their finding is valid" ([How Anthropic secures its AI-native SDLC](https://claude.com/blog/how-anthropic-secures-its-ai-native-software-development-lifecycle)). These are Anthropic's own figures, not independent measurements. The proof requirement matches what this test saw: among the Haiku arms, the one that could run code made the fewest wrong claims.

Human review isn't mainly about bugs either. A Microsoft study of review at scale found that "while finding defects remains the main motivation for review, reviews are less about defects than expected" ([Bacchelli and Bird, 2013](https://www.microsoft.com/en-us/research/publication/expectations-outcomes-and-challenges-of-modern-code-review/)). A headless reviewer can take on some of the defect hunting, while someone still has to understand the change.

## Common misconceptions

- **"A `success` result means the review ran."** The docs say a `success` subtype "doesn't by itself mean the run produced an answer". Check `is_error` and that `structured_output` is present, and treat anything else as a failed review, not a clean one.
- **"`--json-schema` makes every run return JSON."** It did for the plain prompt in all 100 runs here, but `/code-review` returned its findings as text in all 60 of its runs despite the same flag.
- **"`--max-budget-usd` is a hard limit."** It is a client-side estimate checked between steps; the docs say "Spend can pass the cap". In the guardrail run, a $0.002 cap ended at a $0.0030 estimate.
- **"A finding on a clean PR is a false positive."** Here 48 of 144 extra findings were real problems in merged upstream code, so a PR without a planted bug still had bugs.
- **"Ultrareview is just `/code-review` at a higher level."** It runs a fleet of agents in Anthropic's cloud, takes 5 to 15 minutes, and is billed after 3 free runs.

## Key takeaways

- Run reviews with `--output-format json`, `--json-schema`, `--permission-mode dontAsk`, an explicit `--tools` list and turn and budget caps, and treat a missing `structured_output` as a failed run.
- On 13 planted single-line bugs in real fixes, Haiku 5.5 found 24 of 26 read-only at about $0.007 a review; Sonnet found 13 of 13 at 16 times the cost. The set is too small to rank them.
- Every arm except `low` caught all 5 plants that the PR's own tests missed, and most of the "false positives" were real or already there.
- Letting the reviewer run tests in a sandbox cut wrong findings; the cheaper `/code-review low` missed more and doesn't fill `structured_output`.
- In CI, use an API key for shared pipelines, a `claude setup-token` token only for your own repositories, and pass `structured_output` to scripts through `env:`.

## What's next

Part 12, "Working in parallel", moves from one unattended session to several at once: git worktrees, background sessions and agent teams, and when splitting a job across them actually finishes it sooner.

## Further reading

- [Run Claude Code programmatically](https://code.claude.com/docs/en/headless), Claude Code docs
- [CLI reference](https://code.claude.com/docs/en/cli-reference), Claude Code docs
- [Structured outputs](https://code.claude.com/docs/en/agent-sdk/structured-outputs), Agent SDK docs
- [Claude Code GitHub Actions](https://code.claude.com/docs/en/github-actions) and [GitLab CI/CD](https://code.claude.com/docs/en/gitlab-ci-cd), Claude Code docs
- [Review code locally with /code-review](https://code.claude.com/docs/en/code-review-local) and [Code Review](https://code.claude.com/docs/en/code-review), Claude Code docs
- [claude-code-action usage guide](https://github.com/anthropics/claude-code-action/blob/main/docs/usage.md), Anthropic on GitHub
- [Bringing Code Review to Claude Code](https://claude.com/blog/code-review), Anthropic, March 2026
- [Claude Code in Action](https://anthropic.skilljar.com/claude-code-in-action), Anthropic Academy
- [Expectations, Outcomes, and Challenges of Modern Code Review](https://www.microsoft.com/en-us/research/publication/expectations-outcomes-and-challenges-of-modern-code-review/), Bacchelli and Bird, ICSE 2013
- [Using secrets in GitHub Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions), GitHub docs
