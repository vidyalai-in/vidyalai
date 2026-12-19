---
title: "CI/CD When Agents Multiply Your Changes"
description: "Run only the tests a change can break, find out why a build failed, and release in steps that undo themselves. Measured on 300 real commits and six releases."
slug: "ci-cd-for-agents"
category: "software-delivery"
tags: ["software-delivery", "agents", "deployment", "evals", "claude-code"]
series: "ai-native-sdlc"
seriesOrder: 11
pubDate: 2027-01-21
---

## TL;DR

When agents write more changes, the automatic checks and the release process have to keep up. This part measures three ways to do that. On 300 real commits from two small Python projects, picking tests from a record of which test runs which code skipped 38% of the tests in one and 50% in the other. It still caught all 240 small faults that the full test runs noticed, even with a record 50 commits old. Claude Haiku 5.5, given a failed build's log, its diff and the code, named the right kind of cause in all 12 of our test cases. Given only the log, it did so in 23 of 36 runs. A staged release of the sample app caught a crash after 4 failed requests and undid itself, and later let a wrong calculation through to everyone, because a health check only sees errors. Both projects have fast tests, the failed builds were invented for this test, and nothing was deployed to a real server.

## Why it matters

How many of your tests can the next change break? For 300 commits to two open-source Python projects, an 86-line script worked it out. By its count, 38% of the test runs in one project and 50% in the other had nothing to do with the change.

Running them anyway is easy to live with at ten changes a day. Anthropic [reports](https://claude.com/resources/articles/agentic-coding-is-straining-ci-heres-how-we-scaled-test-impact-analysis-at-anthropic) that its own CI jobs grew 25 times in six months. CI, continuous integration, is the automatic build and test run that every proposed change triggers.

More changes also mean more failed builds to look at and more releases that can go wrong. [Part 2](/blog/sdlc-bottleneck/) showed that a faster stage fills up the next one, and these are the next ones.

## The intuition

A mechanic who has changed a car's headlight checks the lights. Nobody tests the brakes, because the wiring diagram shows no connection between the two. A new battery is different. Everything hangs off it, so everything gets checked.

Picking tests works the same way, with a record of which test runs which code as the wiring diagram.

The analogy breaks in two places. A car's wiring stays put, while code gets rewired by the very changes you're checking, so the diagram starts to age as soon as it's drawn. A mechanic can also see whether the headlight works. A change that passes every test may still crash on data that only exists in production, which is why the second half of this article is about releasing in steps.

## More changes, same machines

Four ordinary remedies come first:

| Remedy | What it does | Where it stops helping |
|---|---|---|
| Cache | Reuse downloaded packages and build output between runs | The tests themselves still run |
| Cancel old runs | When a newer commit arrives on the same pull request, stop the run for the previous one | Only helps when commits arrive in bursts, as an agent's do |
| Shards | Split the tests over several machines | You wait less and pay the same or more |
| Merge queue | Test each change together with the ones ahead of it, then merge in order | The line moves at the speed of one test run per group |

A pull request is a proposed change waiting to be merged into the main branch. The merge queue deals with a problem that grows with their number: two changes can each pass alone and fail together. GitHub's [merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue) tests each change on top of the latest main branch and everything queued before it, and takes out the ones that fail. It needs a repository owned by an organization, so it wasn't run for this article.

A queue has a ceiling too. Anthropic [says](https://www.anthropic.com/engineering/redesigning-source-control) it merged over 30,000 changes a day in September 2026 and could no longer use a global one: "What does CI even mean when hundreds or even thousands of changes can merge while tests are running?" Few teams are near that volume.

## Picking the tests a change can break

None of those four remedies runs fewer tests. Test impact analysis does: it works out which tests a change can affect and runs only those. It takes three steps:

1. On the main branch, run every test once with a coverage tool and note which functions each test executes. This is the map.
2. For a change, list the functions it edits.
3. Run the tests that execute any of those functions, plus any test file the change edits.

In Python, [pytest-cov](https://pytest-cov.readthedocs.io/en/latest/contexts.html) records step 1 with one option, `--cov-context=test`.

Here is one change from the demo. A commit to Click, a library for building command-line programs, made one function in `shell_completion.py` faster. The map listed 16 tests that execute that function, out of 1,697, and those are the ones to run. A coarser map that only looks at files would have run 59, every test that touches this one. The finer map skips more, and has a blind spot.

### The blind spot: code that runs once

```python
LINE_ENDINGS = re.compile(r"(\r\n|\n|\r)")      # runs once, when the file is loaded

def iter_lines(text):
    return LINE_ENDINGS.split(text)             # runs in every test that splits lines
```

When Python loads a file, it runs every line outside the function bodies: constants, default values, decorators, class attributes. That happens before the first test starts, so no test gets credit for it. Edit the pattern above and a function-level map finds no test to run, though every test of `iter_lines` depends on it.

The script in this article runs everything when such a line changes. It does the same for a changed build setting or a shared fixture, which is setup code that many tests use.

### Full runs are part of the design

A map can be wrong in other ways too: a test may start a second process that the coverage tool doesn't follow, and setup shared by many tests is credited only to the first one that runs it. So the full suite still runs, after the merge instead of before it, and each full run also draws a fresh map. If that run goes red, the suspects are the commits since the last green one.

A model trained on past results can do the picking too. Facebook's [2018 paper](https://arxiv.org/abs/1810.05286) reports half the testing cost, while still catching over 99.9% of faulty changes.

## A red build that isn't your fault

A flaky test is one that both passes and fails on the same code. Google [reported in 2016](https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html) that about 1.5% of its test runs were flaky, and that 84% of the switches from pass to fail it observed involved a flaky test. People who see that many false alarms learn to ignore red builds. An agent told to make the tests pass may "fix" code that was right, or weaken the test. The usual treatment has three parts:

- Rerun a failure on the same commit. A pass and a fail on the same code means something is random, in the test or in the code. Two failures prove little.
- Quarantine it: keep running the test, stop letting it block merges, and open a ticket with an owner and a date.
- Fix or delete it by that date, because until then nothing guards what it used to test.

Working out which kind of failure you have is a good first job for an agent in CI. This command gives Claude Code the log, the diff and the code, and no tool that can change anything:

```bash
gh run view "$RUN_ID" --log-failed > ci.log
git diff origin/main...HEAD > change.diff
claude -p "$(cat triage.md)" --model claude-haiku-5-5 \
  --tools "Read,Grep,Glob" --permission-mode dontAsk --output-format json \
  --json-schema '{"type":"object","required":["verdict","cause","evidence","next_step"],
    "properties":{"verdict":{"enum":["change","flaky","environment","unclear"]},
    "cause":{"type":"string"},"evidence":{"type":"string"},"next_step":{"type":"string"}}}'
```

`--tools` limits what exists, `dontAsk` [denies anything that would prompt](https://code.claude.com/docs/en/permission-modes), and the schema forces one of four verdicts. The prompt file defines them. [Coding Agents in Practice Part 11](/blog/claude-code-headless-ci/) covers headless runs and how a CI job signs in.

Start read-only, because the log is text that a library or a stranger's pull request can write. [Part 13](/blog/securing-ai-sdlc/) tests what agents do with such text. Letting the agent open a pull request with a fix can come later, behind the same gates as any other change.

## Releasing in steps, with a way back

A staged release puts the new version in front of a little real traffic first, checks its health and goes on only if it looks well. *Rolling back* means sending the traffic to the previous version again.

![Flowchart of the path from pull request to production. A pull request runs the tests it can break. If they pass it is merged, and main runs all tests and draws a new map. Then dev and staging each have a health check. If healthy and approved, production takes 10, 50 and then 100 percent of traffic. If healthy, the version is live. On errors, traffic goes back to the old version, and an undo or a fix starts again as a pull request.](/diagrams/s11-release-path.svg "The path measured in this article. The approval before production is the subject of Part 10.")

Five decisions make the way back work:

- The old version keeps running until the new one has passed every step. Going back is then only a switch of traffic.
- The release knows what "live" is. In the demo that's the newest commit whose deployment succeeded, read from GitHub's deployment records.
- The health rule is a number agreed in advance. In the demo, the new version's error rate may exceed the old one's by at most one percentage point, measured over the same minutes.
- One release at a time. GitHub's [`concurrency`](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency) setting queues the next one. Leave `cancel-in-progress` off, so nothing is stopped halfway.
- Both versions can use the same database. A release that renames a column can't be undone by switching traffic. Add the new column first and drop the old one in a later release.

If an agent may start releases, give it one tool per environment, each with its own credential. The [course lesson](https://academy.claude.com/courses/ai-native-sdlc-playbook/ci-cd-integration-and-deployment) behind this part explains why: a rule that allows an MCP tool (a tool offered through the Model Context Protocol) names the server and the tool, but can't name the arguments. So no such rule opens a single `deploy` tool for staging only. With two separate servers it's one line.

The credential should last one job. With GitHub Actions and [OpenID Connect](https://docs.github.com/en/actions/concepts/security/openid-connect), a job trades a signed statement of who it is for a token that expires with it. In the demo's workflow only the production job may ask for one. [Part 10](/blog/approval-gates-agents/) tests what happens when someone tries to get around that. For step sizes and how long to wait at each one, see [Rolling Back a Bad Prompt Change](/blog/prompt-rollback-production/).

## Try it

Three demos, all on December 19, 2026. The AI writing agent wrote the scripts, the faults and the failing builds, and checked the results. No person reviewed them.

### 300 commits, replayed

The two projects were chosen by a rule written down beforehand: one made of independent modules and one with a shared core, each with tests that run offline in under 30 seconds. They are boltons, a collection of utilities, and Click.

For each of the last 150 steps on the main branch, the scripts built the map at the commit before, picked tests for the change, and ran the full suite. They also put up to three small faults into the lines each commit had added: a flipped comparison, a dropped call, a changed constant. The full suites noticed 240 of the 354, and those 240 are the test. A fault counts as missed when no failing test was picked.

![Bar chart of the share of tests skipped over 150 commits by four rules, with faults missed. Click: the script's rule skips 38%, with an interval from 30% to 45%, a file-level map 48%, a plain function-level map 57%, each missing 0 of 129 faults, and running only the edited test files skips 89% and misses 27 of 129. boltons: the script's rule skips 50%, from 43% to 58%, file level 76%, function level 77%, each missing 0 of 111, and edited test files only skips 95% and misses 20 of 111.](/diagrams/s11-tests-skipped.svg "Share of tests each rule would have skipped, with 95% intervals over commits. The first rule is the script's: function by function, and everything when a line that runs at load time changes.")

The script's rule missed none of the 240 faults, which still leaves room for a true miss rate of one or two in a hundred. Running only the test files the commit edited is a tempting shortcut, and it missed 47.

In 59 of the 300 the script ran nothing, mostly because the commit only touched documentation or the project's own workflows. In 150 it ran everything. In the other 91 it picked a part, and the median part was 13% of Click's tests and 2% of boltons'.

An old map cost time and no faults. With a map from 50 commits earlier, the script skipped 28% for Click and 46% for boltons, because it also runs every test file edited since the map was drawn.

Each project also merged a broken commit in this stretch, without any help from us. One to Click in March 2026 made four tests fail, and every map picked all four. One to boltons in December 2025 left a merge conflict marker (`<<<<<<< Updated upstream`) in a file, so Python couldn't read it. The plain function rule found no function to look up and would have run nothing. The file rule and the script caught it.

### Where the map went blind

That result has a simple cause. Edited test files always run, and of the 119 commits that received faults, 99 had edited tests too. So the count was repeated as if those edits weren't there, using only tests that existed before the commit. Of 157 faults that such a test could catch, the function rule missed six, the file rule two and the script one. For the script's one, the file rule's two and three of the function rule's six, the same commit had rewritten the failing test, so an older map could not have known. The other three are the blind spot: two text patterns defined at the top of a file, and a new method that Python calls by itself when it saves an object.

An agent that changes code and leaves the tests alone gives up the protection that edited tests gave here. The script's caution also has a price: of its 150 full runs, 91 happened only because a line that runs at load time had changed.

### Twelve failed builds

Twelve small pull requests to a copy of Lendline, the series' library-loans app, each failed a real GitHub Actions run. Five broke something, five met a test that was already flaky, and two met a broken build machine. Some were chosen to mislead. One change picks the next person in a queue from an unordered set, so its bug shows up only on some runs and looks like a flaky test. Another calls a server the tests can't reach, so its bug looks like a network problem.

The log went to Haiku three times per case, alone or with the diff and the code:

| What it got | Right kind of cause | "Unclear" | Wrong |
|---|---|---|---|
| Haiku 5.5, log only | 23 of 36 | 10 | 3 |
| Haiku 5.5, log, diff and code | 36 of 36 | 0 | 0 |
| The same, plus three rerun results | 36 of 36 | 0 | 0 |
| Sonnet 5.5, log only | 8 of 12 | 4 | 0 |
| Sonnet 5.5, log, diff and code | 12 of 12 | 0 | 0 |
| No model: rerun three times, any pass means flaky | 7 of 12 | 0 | 5 |

![Grid of verdicts for twelve failed builds. With the log only, three Haiku runs per case gave mixed right and unclear answers for changes that broke the build, were wrong all three times for the change that calls an unreachable server, and were mostly right for flaky tests and always right for the build machine. With the log, diff and code, all 36 answers were right. The rule of rerunning three times was wrong for the unordered queue, the real clock, the port clash and both build machine cases.](/diagrams/s11-triage-grid.svg "Verdicts by case, three Haiku runs each. The rerun column is the rule without a model.")

When the log didn't settle it, the model mostly said so. Its three wrong answers were all the same case: the change that called an unreachable server was put down to the environment, with the advice to run the job again. Given the diff, Haiku saw the new call every time, for $0.0026 a run at list price and in 13 seconds.

Rerunning, the standard remedy, was right in 7 cases. Two flaky tests failed all three reruns. The change with the unordered set passed one, so the rule would have called a real bug flaky.

A right category can hide a wrong cause. In one case the disk for temporary files was too small for the download. The installer reported this as `Connection interrupted`, and added a note: "This is an issue with network connectivity, not pip." All nine Haiku runs answered "environment" and all nine blamed the network, though six of them had the workflow file that sets up the tiny disk. Sonnet's run with the code noticed the disk and still named the network as the cause.

### Six releases

The releases went through the same throwaway GitHub repository as [Part 10](/blog/approval-gates-agents/)'s tests: a pull request with passing tests, a merge, then a workflow with dev, staging and production. Each "server" is a folder on the build machine, with the old and the new version running side by side and 3,000 scripted read requests per step. The merges and the production approvals were scripted from the owner's account. No person reviewed the changes.

| Release | What was wrong | Dev and staging | Production |
|---|---|---|---|
| 1. The release scripts | Nothing | Healthy | Released |
| 2. Show days left on each loan | Crashes on loans imported from an older system | Healthy | Rolled back at 10% |
| 3. Fix for release 2 | Nothing | Healthy | Released |
| 4. Read an address from a setting | The setting doesn't exist anywhere | Stopped in dev: it never answered | Not reached |
| 5. Simplify the days-left sum | Overdue loans show a positive number | Healthy | Released, and wrong |
| 6. Put the original app back | Nothing | Healthy | Released |

All six passed their tests. The second failed on 250 of production's 5,000 loans, whose due dates carry a time of day, unlike any in staging:

```text
production: 10% on 7d5f135: 4 errors in 300 requests; live 8b7cfe1: 0 in 2700
production: rolled back to 8b7cfe1, error rate 1.3% at 10%. ValueError: Invalid isoformat string: '2026-11-22T00:00:00Z'
```

Four errors is just over the limit, so the same release was repeated locally with 20 different streams of requests. It was rolled back every time, 17 times at 10% and 3 times at 50%, after 12.7 failed requests on average (4 to 48). Sent to everyone at once, it failed 74 requests on average before the check stopped it.

The limit also decides what gets through. If a fault hits 2.5% of requests, 300 requests catch it 94% of the time. If it hits 0.5%, all three steps together catch it 7% of the time, because the rule allows 1%.

Release 5 got through. Every answer had status 200, which means success, and the check was green from dev to 100%. Sending the same 300 requests to both versions and comparing the answers would have shown it: 133 differed, for a change that was supposed to alter nothing. The same version compared with itself differed in none.

A rollback repairs production and leaves the main branch broken. After releases 2 and 4, main still held the bad change, ready to go out with the next one. The workflow should open a ticket or a pull request that undoes the change.

### What this does and doesn't show

- The two libraries are small, with fast tests and good habits. In a large system with many services, both the savings and the misses will differ.
- The faults are small and sit in changed lines. Real bugs can be in code that should have been changed and wasn't. A full run misses those too.
- The triage cases are tiny, and a perfect score can't show where Haiku starts to fail. Real logs can be far longer.
- The release traffic is scripted and read-only, on invented data.

To repeat it, use the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc) and sign in with your own account (`claude`, then `/login`). The runs used Claude Code 2.1.353 on a subscription login, with the sandbox on. The 135 runs come to $1.14 by the tool's list-price estimate, which isn't a charge.

## When to use it and when not

Pick tests when the full run takes longer than anyone is willing to wait. On 20 random commits per project, the picked runs took 35% less time than full ones for Click and 61% less for boltons. Drawing the map makes a full run about twice as slow.

Skip it when the whole suite takes a minute or two, when most tests start a browser or another process that a coverage tool can't see, or when nobody will look at a red full run on main.

Let an agent triage failed builds when it gets the diff and the code along with the log. Use its answer to decide who looks first, but don't let it mark a test as flaky by itself, since a wrong "flaky" hides a real bug.

Use staged releases for anything with many users and more than one running copy. For an internal tool with ten users, one health check after the switch and a rehearsed way back are enough.

## Setup checklist

1. Measure first: how long is the full run, and how much of a change's wait is it? [Part 2](/blog/sdlc-bottleneck/) has a script.
2. Turn on caching and cancel outdated runs on pull requests.
3. Run every test on main after each merge, or every hour if merges come faster, and save the map. Decide who acts when it goes red.
4. Use `pick_tests.py` on pull requests, at first only to print its choice next to a full run. Start skipping when a few weeks of failures were all in the picked set.
5. Save the failed log and the diff, and add the read-only triage step.
6. Write down the health rule, the steps and the command for going back. Practice a rollback in staging every month.

The template is the script from the replay. It needs pytest, pytest-cov and git, and was run with Python 3.12:

```python
"""Print the tests a change can break, one per line, or just the test folder when it isn't safe to choose.

On main:      pytest --cov --cov-context=test && git rev-parse HEAD > .coverage.commit
On a change:  python3 pick_tests.py origin/main PACKAGE tests > picked.txt
              if [ -s picked.txt ]; then pytest @picked.txt; fi
Under [tool.coverage.run] set `relative_files = true` and `source = ["PACKAGE"]`. @picked.txt needs pytest 8.2 or later.
"""
import ast, io, re, sqlite3, subprocess, sys, tokenize
from pathlib import Path

base, package, tests = sys.argv[1:4]
HARMLESS = re.compile(r"^(docs|examples|\.github)/|^[^/]+\.(md|rst)$|^(LICENSE|\.gitignore)$")    # can't change a test result here


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def source(commit, path):
    return git("show", f"{commit}:{path}") if git("ls-tree", commit, "--", path) else ""


def owners(code):
    """Line number -> the function whose body holds it. All other lines run at import time and aren't listed."""
    lines = {}
    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if child.body[0].lineno > child.lineno:
                    lines.update({n: prefix + child.name for n in range(child.body[0].lineno, child.end_lineno + 1)})
            else:
                walk(child, prefix + child.name + "." if isinstance(child, ast.ClassDef) else prefix)
    walk(ast.parse(code), "")
    return lines


def quiet(code):
    """Lines that hold nothing but a comment or white space. A line inside a long string isn't one of them."""
    tokens = tokenize.generate_tokens(io.StringIO(code).readline)
    return {t.start[0] for t in tokens if t.type in (tokenize.COMMENT, tokenize.NL) and not t.line[:t.start[1]].strip()}


def everything(reason):
    print(f"everything: {reason}", file=sys.stderr)
    print(tests)
    sys.exit()


if not (Path(".coverage").exists() and Path(".coverage.commit").exists()):
    everything("there is no map")
start, mapped = git("merge-base", base, "HEAD").strip(), Path(".coverage.commit").read_text().strip()
db = sqlite3.connect("file:.coverage?mode=ro", uri=True)
changed = git("diff", "--name-only", "--no-renames", start, "HEAD").splitlines()
picked = set()
for path in changed:
    if path.startswith(f"{package}/") and path.endswith(".py"):
        before, after, functions = source(start, path), source("HEAD", path), set()
        try:
            if ast.dump(ast.parse(before)) == ast.dump(ast.parse(after)):
                continue                                               # only comments or layout changed
        except SyntaxError:
            everything(f"{path} can't be read as Python")
        hunks = re.findall(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", git("diff", "-U0", "--no-renames", start, "HEAD", "--", path), re.M)
        for code, side in ((before, 0), (after, 2)):
            owner, skip = owners(code), quiet(code)
            for hunk in hunks:
                for n in range(int(hunk[side]), int(hunk[side]) + int(hunk[side + 1] or 1)):
                    if n not in skip:
                        functions.add(owner.get(n) or everything(f"{path}:{n} runs at import time"))
        owner = owners(source(mapped, path))
        if functions - set(owner.values()):
            everything(f"the map doesn't know {min(functions - set(owner.values()))} in {path}")
        rows = db.execute("SELECT context, numbits FROM line_bits JOIN file ON file.id = file_id JOIN context ON context.id = context_id "
                          "WHERE path = ? AND context != ''", (path,)).fetchall()
        if not rows:
            everything(f"no test is recorded for {path}")
        for context, bits in rows:
            if any(byte >> bit & 1 and owner.get(i * 8 + bit) in functions for i, byte in enumerate(bits) for bit in range(8)):
                picked.add(context.rsplit("|", 1)[0])
    elif not (path.startswith(f"{tests}/") and Path(path).name.startswith("test_") or HARMLESS.search(path)):
        everything(f"{path} changed")
# Test files edited by this change or since the map was made: run them whole.
for path in git("diff", "--name-only", "--no-renames", mapped, "HEAD", "--", tests).splitlines() + changed:
    if path.startswith(f"{tests}/") and Path(path).name.startswith("test_") and Path(path).exists():
        picked = {t for t in picked if not t.startswith(f"{path}::")} | {path}
print("\n".join(sorted(t for t in picked if Path(t.split("::")[0]).exists())), end="\n" if picked else "")
```

When it isn't safe to choose, the script prints the test folder and says why on the error stream, for example `everything: src/click/core.py:2152 runs at import time` (importing is Python's word for loading a file). Edit `HARMLESS` before you trust it. If your tests read files in `docs/`, take `docs` out of that line. Its choices were compared with the lab's own code on 37 of the replayed commits and were the same on all of them.

### For a team of three to five

Keep the full run on every pull request until it takes more than about ten minutes. Caching and cancelled runs are enough before that. Do the triage step early, since it costs a fraction of a cent and a small team has nobody whose job is watching builds. For releases, keep the old version running and have one command that sends traffic back to it. Skip the percentages until 10% of your traffic is hundreds of requests.

## In the real world

- Anthropic [reports](https://claude.com/resources/articles/agentic-coding-is-straining-ci-heres-how-we-scaled-test-impact-analysis-at-anthropic) that three quick repairs to its test-picking service lasted 70 days, 29 days and less than a day before it was redesigned. At its volume, it says, a recorder running 20 minutes behind can leave tens of thousands of updates out of the data used to choose tests.
- The same team [uses Claude as the first responder](https://claude.com/resources/articles/ai-ci-cd-on-call) for failures of the CI system. It reports a median of 14 minutes from the opening of an incident to a first analysis. Claude Tag, the product behind it, was not run for this article.
- In Google's [2017 study](https://static.googleusercontent.com/media/research.google.com/en//pubs/archive/45861.pdf) of its own testing, only 63,000 of 5.5 million affected tests ever failed.
- At TELUS, a telecom company, researchers [trained a small model](https://arxiv.org/abs/2601.22264) to sort 2,458 failures of unreliable CI jobs by cause, from the logs alone. It scored 84.3% (macro F1, an average over the categories). Another [2026 study](https://arxiv.org/abs/2602.05465) asked language models to spot flaky tests from the test code alone, and the best was only slightly better than guessing.

## Common misconceptions

- **"Skipping tests means lower quality."** Skipping by guesswork does. Skipping by a map missed none of 240 seeded faults here, with a full run after the merge as the backstop.
- **"If it passes on a rerun, it was flaky."** A real bug with a random trigger also passes on a rerun. One of our five real bugs did.
- **"An agent can triage from the log."** From the log alone Haiku was right in 23 of 36 runs. With the diff and the code it was right in all 36.
- **"Green health checks mean a good release."** They mean it answers without errors. Release 5 did, with wrong numbers.
- **"We rolled back, so we're done."** The bad change is still on main.

## Key takeaways

- A map of which test runs which code let us skip 38% and 50% of the tests in two small libraries, without missing any of 240 seeded faults.
- Lines that run when a file is loaded are the blind spot of a function-level map. Run everything when one changes.
- Keep the full run and move it to after the merge, where it catches what the map misses and draws the next one.
- Give the triage agent the diff and the code as well as the log, and no tools that write.
- Keep the old version running, agree on the limit beforehand, and let the machine switch back. One faulty release failed 13 requests on average in steps, and 74 all at once.
- A health check can't see wrong answers. For a change that should alter nothing, compare the old and the new version's answers.

## What's next

After a rollback someone still has to find out what went wrong. [Part 12](/blog/incident-to-intent/) follows an alert from the first odd number to a diagnosis and a new `intent.md`.

## Further reading

- [Managing a merge queue (GitHub docs)](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue): how groups are built and what happens when one fails.
- [Control the concurrency of workflows and jobs (GitHub docs)](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency): cancelling old runs and queuing releases.
- [Contexts (pytest-cov docs)](https://pytest-cov.readthedocs.io/en/latest/contexts.html) and [Measurement contexts (coverage.py docs)](https://coverage.readthedocs.io/en/latest/contexts.html): recording which test ran which line.
- [Run Claude Code programmatically (Claude Code docs)](https://code.claude.com/docs/en/headless): flags for scripts and CI, including structured output.
- [CI/CD integration and deployment (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/ci-cd-integration-and-deployment): the matching lesson of the free course, with deploy tools per environment.
- [Agentic coding is straining CI (Anthropic, September 14, 2026)](https://claude.com/resources/articles/agentic-coding-is-straining-ci-heres-how-we-scaled-test-impact-analysis-at-anthropic): what happened to one company's test-picking service under load.
- [Determining affected tests (pytest-testmon)](https://www.testmon.org/blog/determining-affected-tests/): the assumptions behind a ready-made tool for Python.
- [Canarying Releases (Google SRE Workbook)](https://sre.google/workbook/canarying-releases/): choosing what to measure in a staged release, and for how long.
