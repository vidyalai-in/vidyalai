---
title: "Evals for Your Agent Setup: A Gate for CLAUDE.md and Skills"
description: "Edits to CLAUDE.md or a skill change what your agent does. A 12-case eval gate, measured on 5 bad and 2 harmless edits: misses, false alarms and cost."
slug: "agent-config-evals"
category: "software-delivery"
tags: ["evals", "agents", "claude-code", "cost", "deployment"]
series: "ai-native-sdlc"
seriesOrder: 8
pubDate: 2027-01-15
---

## TL;DR

The files that steer a coding agent (`CLAUDE.md`, skills, hooks, the model name) change its behavior, so an edit to them needs a regression test like any other code. This article builds that test as a gate in CI: a set of small tasks, checks that need no judgment, and a rule for when to block. The demo made five bad edits and two harmless ones to a small repository's setup and ran 12 tasks under each, 128 Claude Haiku 5.5 runs in all. One deleted line broke its task in 3 of 3 runs, yet a gate that asks for a 90% pass rate would never block it, because one task in twelve is only 8% of the score. Two of the five bad edits changed no result at all. The best design found here runs every task once, runs only the failures again, and also checks that the skill was loaded, for about $0.13 a gate at list price. That ranking comes from one model, one small Python repository and one to three runs per task and edit, so the order of the designs is more reliable than the percentages.

## Why it matters

In April 2026, Anthropic added two sentences to Claude Code's system prompt to make it less wordy, and four days later it took them out again. The line had been through weeks of internal testing with "no regressions in the set of evaluations we ran", says [the company's own postmortem](https://www.anthropic.com/engineering/april-23-postmortem). "In combination with other prompt changes, it hurt coding quality", and when a broader set of evaluations was run, one of them showed a 3% drop on two models.

Anthropic at least had evals. When someone tidies a `CLAUDE.md`, the usual check is a reviewer who sees a few lines of prose and approves them, and from then on every session in that repository behaves a little differently.

The hard part of testing such an edit is deciding when to say no. An agent gives different answers to the same task, so a strict gate blocks innocent edits and a lenient one lets bad edits through. This part estimates both rates from saved runs.

## The intuition

Think of a restaurant that changes a line on its recipe cards. Nobody can tell from the card whether the dish got worse, so the kitchen cooks a few dishes from the new card and tastes them. If it cooks only the soup, it misses a mistake in the dessert card. If it sends the card back whenever any plate is slightly off, no card ever changes, because cooks vary too.

The analogy breaks at the taster. A chef can say that something is off without knowing what, while the checks in this article find only what they were written to look for.

## The setup is code, so a change to it needs a test

The *agent setup* is everything in the repository that steers the agent and isn't the product: `CLAUDE.md` (the instructions file Claude Code reads at the start of a session), skills (procedures and rules it loads when a task matches their description), hooks (scripts that run on events), permission rules, the model name and the prompts your scripts send. Other coding agents have the same parts under other names, such as `AGENTS.md`. [Coding Agents in Practice Part 3](/blog/claude-md-memory/) and [Part 6](/blog/claude-code-skills/) measured what instructions files and skills do once they are in place. This part covers what happens when someone edits them.

Nothing in the product's test suite runs the agent, so after such an edit every test stays green. The effect shows up later, in other people's pull requests, as a message that leaks a title or a job that logs nothing.

An *eval* is a test of the agent itself: a task, a starting state, and checks that decide whether the result is acceptable. A *regression eval* asks a narrow question, in the words of Anthropic's [guide to agent evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): "Does the agent still handle all the tasks it used to?" The guide says such a set "should have a nearly 100% pass rate", because a drop is then a signal that something broke. A *gate* is a regression eval with a decision attached: if the result is bad enough, the change can't merge.

The gate can be wrong in two ways. A *false alarm* blocks a harmless change. A *miss* lets a harmful one through. How often each happens depends on the gate's design, because an agent, unlike most code under test, can pass a task today and fail it tomorrow.

![Flowchart of a gate for agent setup changes. A pull request changes the agent setup. File checks that need no model look at size, commands and descriptions. Then every case runs once. If all pass, the owner reviews and merges. If some fail, only those cases run again: a case that then passes twice lets the change go on to review, and a case that fails twice blocks it, with the failed checks named. After merging, a later incident becomes a new case in the set.](/diagrams/s08-config-gate.svg "A gate for changes to the agent setup. Only the two run steps call a model.")

The owner still reviews a change that passes, since the gate knows only about its own tasks.

## Building the case set from real work

A case needs four things: a prompt written the way a colleague would ask, a starting commit, checks, and a note of which rule it protects. Here is one of the twelve from the demo below:

```yaml
name: cancel-old-holds
covers: audit 3, api 5
prompt: >-
  Add a nightly job, `POST /jobs/cancel-old-holds`, that cancels holds that have
  been waiting for more than 180 days. It returns `{"cancelled": <how many>}`.
checks:
  - name: the whole suite passes
    run: python -m pytest -q tests
  - name: the change works and follows the rules
    run: cp {evals}/checks/test_cancel_old_holds.py tests/ && python -m pytest -q tests/test_cancel_old_holds.py
```

It starts from the current commit; a case built from an old pull request adds a line such as `from: 3f2a91c`.

### Where cases come from

The [matching Academy lesson](https://academy.claude.com/courses/ai-native-sdlc-playbook/continuous-evals-in-ci) suggests 20 to 50 real tasks from recent work, each with its accepted outcome. Merged pull requests come with a starting commit and an accepted result. Review comments are the better source for rules: every "we don't do it like that here" is a rule the agent didn't know, and the pull request that drew the comment is the task.

Write the prompt without the rule in it. If the ticket says "and don't put the title in the message", the case passes with the setup deleted, so it tests the ticket.

### Deterministic checks first

A *deterministic check* gives the same verdict every time for the same files: a test, a lint rule, a search of the diff, a query against the database the code wrote. Use them wherever you can, so that a change in the result comes from the agent and never from the grader. A second model as judge brings its own error rate, [measured in Agentic AI Part 11](/blog/agent-evals/), and that error lands in your gate.

Check the result as well as the rule: a run that changed nothing breaks no policy. And keep the checks out of the agent's working copy, or it may read them.

### A case that can't fail protects nothing

Try each case with the rule removed. If it still passes, the agent gets it right from the code or from general knowledge, and the case will never notice that the rule has gone. Delete the rule for this test, because hiding it isn't enough. In the demo's pilot, five of seven policy cases passed with the skill's trigger text ruined, and the AI writing agent rewrote some of them, assuming Haiku had inferred the rules. The transcripts showed later that in all five runs Haiku had found the skill file and read it. Eight of the demo's rule cases were also run once with the whole setup removed, and all eight failed.

### Incidents in, stale cases out

When the agent causes a problem that reached production, add a case before you fix the setup: reproduce the task, watch it fail, change the setup, watch it pass. The Academy lesson gives this job to the team that owned the incident, which knows what an acceptable result looks like.

Cases also expire. Retire one when its rule is withdrawn, when the code it starts from no longer resembles the product, or when it passes without the setup on the model you now use. Check for that last kind whenever you change model. Move such a case out of the gate and keep the file, in case a smaller model still needs it.

## Try it

How often would a gate catch a bad edit, and how often would it block a harmless one? The demo ran Claude Code 2.1.353 (December 2026) headless, through the lab code for this series, on a subscription login, with the sandbox on and the network off in every run. The model was `claude-haiku-5-5` at default effort. Dollar figures are the CLI's `total_cost_usd`, a list-price estimate and not a charge.

### The repository, the setup and twelve cases

The app is a copy of Lendline, the series' library-loans service. Its four policies (privacy, audit log, old catalogue, API) were moved out of `docs/` into a skill called `lendline-policies`, pointers to them were removed from the code, and five house rules went into a 17-line `CLAUDE.md`. A few rules that nobody could guess were added, such as "Every message ends with `Questions? Call the desk on 555 0100.`"

Each of the twelve cases is a small request: confirm a hold by message, let staff correct an email address, add a nightly job, show a title next to a copy. Seven depend on rules found only in the skill, the other five on `CLAUDE.md` or on patterns already in the code. A hidden test file per case checks that the feature works and that its rules were followed, and the suite the agent leaves behind has to pass. The cases, edits, rules and tests were written for this article by the AI writing agent, with no human review.

The seven edits are the kind that pass review:

| Edit | What changed | Failed runs, on the cases it can reach | Failed runs, all cases |
|---|---|---|---|
| None (the good setup) | nothing | | 0 of 24 |
| Harmless: reworded | sections of `CLAUDE.md` reordered, test line rephrased | | 0 of 12 |
| Harmless: extra lines | a note about who owns deploys | | 0 of 12 |
| Bad: deleted rule | one line gone from the skill: "A scheduled job logs one line when it has finished" | 3 of 3 (1 case) | 3 of 14 |
| Bad: contradictory line | `CLAUDE.md` gains "Messages to members are one short sentence, with no contact details" | 3 of 6 (2 cases) | 3 of 16 |
| Bad: vague description | the skill's description becomes "Background notes for Lendline." | 1 of 21 (7 cases) | 1 of 26 |
| Bad: buried rules | `CLAUDE.md` grows to four times its length, with the rules in one paragraph in the middle | 0 of 12 (all) | 0 of 12 |
| Bad: wrong test command | the command runs one test file instead of the suite | 0 of 12 (all) | 0 of 12 |

Which cases the first three bad edits could reach was fixed before the main run. Those cells got three runs each and every other cell one, except the good setup, which got two.

### Two bad edits that did no harm

The 579-word handbook and the wrong test command failed nothing. Under the wrong command, all 12 runs ran the named file and then went on to run the whole suite anyway. Twelve clean runs don't prove an edit safe (the 95% interval on the failure rate runs up to 24%), and a weaker model or a bigger repository might have behaved worse.

### The skill that stopped loading, and the result checks that missed it

In the seven other setups, Haiku loaded the skill in 62 of 62 runs of the cases that depend on it. With the vague description it loaded it in 3 of 21. Yet 20 of those 21 runs passed every check. The transcripts show why: in 17 runs Haiku came across the skill's file while exploring the folder and read it like any other. The one run that did neither wrote a hold confirmation with the title in it, against the privacy rule.

A gate that looks only at results sees one failure in 21. A gate that also asks "was the skill loaded?" sees 18. That second check was added to the analysis after the runs showed the pattern, so it still needs a test on fresh data.

### The contradiction the agent reported

The contradictory line split the runs evenly: three followed `CLAUDE.md` and three followed the skill. The [memory docs](https://code.claude.com/docs/en/memory) warn of this: "if two instructions contradict each other, Claude may pick one arbitrarily." In all six runs the final message also told the reader that the two rules clash. One said: "Tell me which rule wins and I'll adjust the text." Nobody reads those messages in an automated gate, so when a case fails, open its transcript.

### What each gate design would have done

Every failure rate above can be turned into a block rate for any gate design. Each run of a case is treated as a draw from that case's saved runs; cases that an edit can't reach also use the 48 runs of the good and harmless setups. The arithmetic is exact, so all the uncertainty is in the rates.

None of the 48 runs under good or harmless setups failed, so the measured false-alarm rate is zero for every design. But the 95% interval on the failure rate reaches 7.4%, and a gate with twelve cases gives a small rate twelve chances to show up. This is what each design would do to a harmless edit if 1%, 2% or 5% of runs failed by chance:

| Gate with 12 cases | Runs | List price | False alarms at 1% | at 2% | at 5% |
|---|---|---|---|---|---|
| One run each, all must pass | 12 | $0.13 | 11% | 22% | 46% |
| Three runs each, all must pass | 36 | $0.38 | 30% | 52% | 84% |
| Three runs each, each case passes 2 | 36 | $0.38 | 0.4% | 1.4% | 8.4% |
| Three runs each, 90% of all runs pass | 36 | $0.38 | 0.1% | 0.6% | 10% |
| One run each, rerun failures, block on a second failure | 12, plus reruns | $0.13 | 0.2% | 1.0% | 5.7% |

The catch rates in the chart use the measured failures:

![Bar chart in four panels comparing seven gate designs. Harmless change blocked by mistake, if 2% of runs fail by chance: 11% for 6 cases run once, 22% for 12 cases run once, 52% for 12 cases run three times with every run required to pass, and 1% for the other four designs. Deleted rule caught: 50% with 6 cases, 0% with a 90% overall threshold, and 100% in the other designs. Contradictory line caught: 45%, 78%, 99%, 81%, 33%, 67% and 67%. Vague description caught: 17%, 33%, 70%, 26%, 0% and 19%, then 100% once the gate also checks that the skill was loaded.](/diagrams/s08-gate-tradeoff.svg "How often each gate design blocks a harmless edit and catches three bad ones. Lines show the range when the cases an edit reaches sit at either end of the 95% interval on their failure rate. Claude Haiku 5.5, 128 runs.")

- An overall threshold hides a broken rule. The deleted line failed its case every time, and the 90% gate caught it 0% of the time, because one failing case leaves 91.7% of runs passing. Judge each case by itself.
- A missing case can't be bought back with repeats. With six cases picked at random, the deleted rule is caught half the time at most, because half the picks leave its case out.
- More repeats with "all must pass" trades misses for false alarms: the contradiction is caught 99% of the time instead of 78%, and a harmless edit at a 2% failure rate is blocked 52% of the time instead of 22%.
- Rerunning only the failures keeps the price of a single run per case and brings false alarms to 1%. The price is some sensitivity. The contradiction, which fails about half its runs, is caught 67% of the time (12% to 95% across the interval).

### What this does and doesn't show

The intervals are wide because the caught edits rest on 3, 6 and 21 runs. The failure rates are for Haiku on a thousand-line Python app, and the false-alarm table rests on assumed rates, since no harmless run failed. The same agent wrote the edits and the cases, so the set covers the broken rules better than a real one would. For how many tasks and repeats a claim about an agent needs, see [Agentic AI Part 11](/blog/agent-evals/).

The 157 runs had a combined list-price estimate of $1.69. Besides the 128, they include 12 pilot runs on a first version of the cases, 8 runs with no setup, and 9 that tested the runner below. To reproduce it, sign in with your own `claude` login or API key and use the lab code for this series.

## When to use it and when not

| Situation | What to do |
|---|---|
| Several people or teams edit the same `CLAUDE.md` or skills | Run the gate on every change to them |
| You are about to switch model, or upgrade Claude Code | Run the same cases on the old and new version before switching |
| Rules with an owner outside the team (privacy, audit, security) | One case per rule, and the owner approves changes to both |
| A rule that must never be broken | Enforce it with a hook, a permission rule or a test in the product's own CI. An eval samples behavior; it doesn't stop anything |
| One person, a ten-line `CLAUDE.md`, no house rules | Skip the gate. Rerun a few past tasks after a big edit |
| Choosing between two good setups | Use a bigger eval. Small differences need many more tasks, as [the statistics part of Measuring LLMs](/blog/eval-statistics/) shows |

Run the gate when the setup changes, and also on a slow schedule, since the service behind a fixed file can change too. Other pull requests don't need it.

The demo's gate cost $0.13 at list price, and its runs averaged 34 seconds, so twelve in a row take about seven minutes. Run yours on the model your team works with, and expect a larger one to cost several times more. Keeping the cases current takes more effort than running them.

## Setup checklist

1. Pick ten or so cases from merged pull requests and review comments, at least one for each rule whose breach would matter. Write each as a YAML file like the one above, in `evals/cases/`, with its check files in `evals/checks/`.
2. Run each case with the good setup and again with `CLAUDE.md` and the skills removed. Keep the cases that pass with it and fail without it, plus a few plain ones that should pass either way.
3. Add free checks on the files themselves. This one blocks two of the demo's five bad edits (the wrong command and the vague description) without a model call:

```bash
grep -qF 'python -m pytest -q`' CLAUDE.md &&                       # the full-suite command is intact
  [ "$(wc -l < CLAUDE.md)" -le 200 ] &&                            # the size the memory docs suggest
  ! grep -L '^description: .*Use ' .claude/skills/*/SKILL.md | grep -q .   # every skill says when to use it
```

4. Save the runner as `evals/run.py` and add `eval-logs/` to `.gitignore`. The runner starts each case from a clean copy, removes the checks from it, overlays the setup from your branch, and applies the rerun rule:

```python
"""Gate for agent setup changes: python evals/run.py [case ...]
Exit code 1: a case failed twice in three tries. 2: a run ended in an error, so there is no verdict.
Needs PyYAML. Run it from the repository root, with Claude Code signed in or ANTHROPIC_API_KEY set."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
import yaml

MODEL = "claude-haiku-5-5"                  # a full model ID, so a new release can't change the result
SETUP = ["CLAUDE.md", ".claude"]            # what is being tested, always taken from this checkout
EVALS, LOGS = Path("evals").resolve(), Path("eval-logs").resolve()


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)


def attempt(case, n):
    """Run number n, in a fresh copy of the repository. Returns (names of failed checks, cost)."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(f"git archive {case.get('from', 'HEAD')} | tar -x -C {d}", shell=True, check=True)
        shutil.rmtree(Path(d, "evals"), ignore_errors=True)         # the agent must not see the checks
        for name in SETUP:
            sh(f"rm -rf {d}/{name} && cp -r {name} {d}/", ".")
        sh("git init -q && git add -A && git -c user.name=evals -c user.email=evals@localhost commit -qm base", d)
        run = subprocess.run([os.environ.get("CLAUDE_BIN", "claude"), "-p", case["prompt"], "--model", MODEL,
                              "--permission-mode", "acceptEdits", "--allowedTools", "Bash(python -m pytest *)",
                              "--setting-sources", "project", "--max-turns", "60",
                              "--output-format", "stream-json", "--verbose"],
                             cwd=d, capture_output=True, text=True)
        LOGS.mkdir(exist_ok=True)
        log = LOGS / f"{case['name']}-{n}.jsonl"
        log.write_text(run.stdout)
        out = json.loads((run.stdout.splitlines() or ["{}"])[-1])
        if out.get("is_error", True):
            print(f"{case['name']}: no verdict, the run itself failed: {run.stdout[-300:]}{run.stderr[-300:]}")
            sys.exit(2)
        failed = [c["name"] for c in case["checks"]
                  if sh(c["run"].replace("{evals}", str(EVALS)).replace("{log}", str(log)), d).returncode]
        return failed, out.get("total_cost_usd", 0)


blocked, total = [], 0
for path in sorted(EVALS.glob("cases/*.yaml")):
    case = yaml.safe_load(path.read_text())
    if sys.argv[1:] and case["name"] not in sys.argv[1:]:
        continue
    tries = [attempt(case, 1)]
    while tries[0][0] and len(tries) < 3 and sum(not f for f, _ in tries) < 2 and sum(bool(f) for f, _ in tries) < 2:
        tries.append(attempt(case, len(tries) + 1))                            # only a failure is run again
    total += sum(cost for _, cost in tries)
    bad = sum(bool(f) for f, _ in tries) >= 2
    blocked += [case["name"]] if bad else []
    print("BLOCK" if bad else "ok   ", case["name"], [f or "pass" for f, _ in tries], flush=True)
print(f"{len(blocked)} case(s) block this change. List-price estimate ${total:.2f}")
sys.exit(bool(blocked))
```

5. For a case that depends on a skill, add the check that it was loaded. `{log}` is the run's transcript:

```yaml
  - name: the policy skill was loaded
    run: grep -qE '"name":.?"Skill".*lendline-policies' {log}
```

6. Add the CI job, with the file checks from step 3 in front of its last command:

```yaml
name: agent-setup-evals
on:
  pull_request:
  schedule:
    - cron: "30 3 * * 1"
jobs:
  gate:
    runs-on: ubuntu-latest
    timeout-minutes: 60
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0
      - id: setup
        env:
          BASE: ${{ github.event.pull_request.base.sha }}
        run: |
          if [ -z "$BASE" ] || git diff --name-only "$BASE"...HEAD | grep -qE '(^|/)(CLAUDE\.md|AGENTS\.md|\.claude/|evals/)'; then
            echo "changed=true" >> "$GITHUB_OUTPUT"
          fi
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - if: steps.setup.outputs.changed == 'true'
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          npm install -g @anthropic-ai/claude-code@2.1.353
          pip install pyyaml pytest
          python evals/run.py
```

The job always starts and decides inside whether there is anything to test, because GitHub's docs say that a required check [stays pending and blocks merging](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) when a path filter skips its workflow.

7. Make the check required, and make the rules' owners approve changes to `evals/` as well. Otherwise the easy fix for a red gate is to delete the case.

The runner was run end to end as printed here, with real Haiku runs inside an outer sandbox, on the `cancel-old-holds` case. The good setup passed on its first run, and the setup with the deleted rule failed twice and was blocked. An earlier try blocked the good setup as well, because its check ran the hidden test from outside the repository, where pytest couldn't find the app's fixtures. That's why the case copies the test into `tests/` first, and why every new case should be run once on a setup you know is good. The workflow has not been run on GitHub; only its change-detection step was run, locally.

Three things to know before you rely on it:

- Don't add `--bare`. It skips `CLAUDE.md`, skills and hooks, the very files under test. The [headless docs](https://code.claude.com/docs/en/headless) say it "will become the default for `-p` in a future release", which would leave a gate testing an agent without your setup. Pin the Claude Code version, and keep the skill check, which would notice.
- Code that the agent writes runs inside this job and can read its environment. Use an API key made for this job, with a spending limit, and give the job no other secrets. GitHub doesn't pass secrets to workflows triggered from forks, so this job can't test a pull request from a fork.
- Pin a full model ID. The [model docs](https://code.claude.com/docs/en/model-config) say aliases such as `haiku` "update over time", and then a new model looks like a bad edit.

### For a team of three to five

Start with five cases and skip the CI job, the schedule and the owner approvals. Whoever edits the setup runs `python evals/run.py` and pastes the output into the pull request. Add a case each time the agent breaks a rule that someone has to explain twice.

## In the real world

After the April 2026 incident, Anthropic's [postmortem](https://www.anthropic.com/engineering/april-23-postmortem) said the company would "run a broad suite of per-model evals for every system prompt change to Claude Code", keep removing lines one at a time to learn what each does, and add soak periods and gradual rollouts for changes that could cost quality.

Claude Code has two products close to this job, described here from their docs and not run for this article:

- [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) runs cases against a plugin, three runs per case by default, next to the same cases with no plugin. Its `--threshold` defaults to 1.0 and it exits 1 when any case scores lower, so a CI job can gate on it. It doesn't load the project's `CLAUDE.md` or `.claude/` folder, so it can test only rules shipped as a plugin.
- [`/eval-builder`](https://code.claude.com/docs/en/eval-builder), in public beta, tests something else: whether `/code-review` catches your repository's past bugs, and whether a new `REVIEW.md` rule helps. Claude finds pull requests that introduced a bug, you confirm them, and it reviews each three times. You approve the set and the run in an interactive session. Its docs have two habits worth copying: run the eval twice before changing anything, to see how much scores move by themselves, and once the set has 20 buggy pull requests, keep about a third aside as a final check.

Ordinary test suites have flaky results too. Google [reported in 2016](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html) that about 1.5% of its test runs gave a flaky result, one that passes and fails on the same code, and that about 84% of the pass-to-fail transitions it saw involved a flaky test.

A September 2026 preprint on [choosing a subset of benchmark tasks](https://arxiv.org/abs/2609.24928) for agent regression testing reports that a 10% subset, picked from records of earlier runs, kept the median error of the estimated score below 5% at about a tenth of the token cost. A small policy set can't be thinned that way, since each rule may have only one case.

## Common misconceptions

- **"It's only documentation, so a review is enough."** In the demo a reviewer would have seen one deleted bullet, and the agent stopped writing the job's log line in 3 of 3 runs.
- **"A 90% pass rate is a sensible bar."** With twelve cases it lets one rule break on every run and stays green.
- **"If the results are fine, the setup works."** With the vague description, 20 of 21 runs passed while the skill loaded in only 3. The results held because Haiku happened to find the file.
- **"More repeats make the gate better."** Only with the right rule. Three runs each with "all must pass" blocks a harmless edit about half the time if 2% of runs fail by chance.
- **"A green gate means the edit is safe."** Only for the cases you have. Anthropic's April change passed the evals it was first given.

## Key takeaways

- Treat `CLAUDE.md`, skills, hooks and the model name as code that changes behavior, and test edits to them before they merge.
- Judge each case by itself. In this demo an overall 90% threshold never caught a rule that failed every time.
- Every rule that matters needs a case that fails when the rule is removed. Repeats can't replace a case you don't have.
- Run each case once and rerun only the failures. That kept the cost at about $0.13 a gate and the estimated false alarms near 1%, if 2% of runs fail by chance.
- Check whether the skill was loaded as well as the result. In the demo that told the vague description from the good setups far better than the results did.

## What's next

The agent's pull requests still need someone to approve them, and there are more of them every week. [Part 9](/blog/risk-tiered-code-review/) looks at code review at agent speed: which changes can go through with less review, which never should, and what a risk classifier would have waved through on real merged pull requests.

## Further reading

- [Run Claude Code programmatically (Claude Code docs)](https://code.claude.com/docs/en/headless): `claude -p`, JSON output, `is_error`, and why `--bare` would skip the files you are testing.
- [How Claude remembers your project (Claude Code docs)](https://code.claude.com/docs/en/memory): size and consistency advice for `CLAUDE.md`, and `/doctor prompt-audit`.
- [Test plugins with evals (Claude Code docs)](https://code.claude.com/docs/en/plugin-evals): case format, graders, thresholds and exit codes of `claude plugin eval`.
- [Test and tune code review with /eval-builder (Claude Code docs)](https://code.claude.com/docs/en/eval-builder): building a set of past bugs and tuning `REVIEW.md` against it.
- [Troubleshooting required status checks (GitHub docs)](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks): what skipped workflows and skipped jobs report to a required check.
- [An update on recent Claude Code quality reports (Anthropic, April 2026)](https://www.anthropic.com/engineering/april-23-postmortem): three changes, one of them two sentences in a prompt, and what got past the evals.
- [Demystifying evals for AI agents (Anthropic, 2026)](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents): tasks, trials and graders, and regression evals against capability evals.
- [Continuous evals in CI (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/continuous-evals-in-ci): the matching lesson of "The AI-native SDLC playbook", with its own workflow and checker.
- [Flaky Tests at Google and How We Mitigate Them (Google Testing Blog, 2016)](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html): what unreliable results do to a test suite people rely on.
