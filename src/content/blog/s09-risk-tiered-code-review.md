---
title: "Risk-Tiered Code Review: Deciding Which Changes Need a Person"
description: "Risk tiers, REVIEW.md, shadow mode and its exit test, with a trial on 11,922 merged changes: what gets fast-tracked, and which bad ones slip through."
slug: "risk-tiered-code-review"
category: "software-delivery"
tags: ["software-delivery", "code-review", "agents", "statistics"]
series: "ai-native-sdlc"
seriesOrder: 9
pubDate: 2027-01-17
---

## TL;DR

When agents write most of the code, people can't read every change closely, so a team has to decide which changes need a person. Risk-tiered review sorts each change into low, medium or high risk and sets the number of approvals from that. This article explains how to choose tiers, who may approve what, and how to test the sorting in shadow mode, where it gives verdicts that nobody acts on yet. The test here replays 11,922 merged changes from four open-source projects, 41 of which were reverted or blamed for a problem within 30 days. A short script that reads only paths and sizes called 26% of changes low risk, along with 4 of the 41 bad ones. Claude Haiku 5.5, reading a sample of the changes themselves, called about 52% low and let through 8 of the 41. Taking the stricter of the two answers gave about 17% and 1 of 41. The counts of bad changes are small, so the true miss rate of the combination could be as high as 13%. Reverts also miss many real problems, and the history holds only changes that had already passed whatever review the project gave them.

## Why it matters

In four open-source projects, 41 of 11,922 merged changes were undone or blamed for a new problem within 30 days. Someone other than the author had approved 35 of those 41.

Any mistakes that reviewers stopped don't appear in a list of merged changes. Still, an approval by itself promises little, and each one costs somebody's attention just as agents are multiplying the requests for it.

A script of 25 lines, given file names, line counts and a list of sensitive paths, could set aside a quarter of all the changes and keep 37 of the 41 bad ones in front of a person. This part covers how to build such a sorter and how far to trust it.

## The intuition

A bank lets a cashier pay out a small sum alone. A larger one needs a manager, and opening the vault takes two people with two keys. The bank has decided where a mistake would hurt, and it spends its managers' time there.

Risk-tiered review does the same with code changes. Each one is sorted by what could go wrong, and the tier decides who has to approve.

The analogy breaks because a check has the amount printed on it. Nobody prints the risk on a code change, so something has to guess, and one changed line can open the vault.

## Step 1: decide what review is for

Code review does two jobs, as Anthropic's post on [how the Claude Code team does it](https://claude.dev/blog/solving-code-review-at-anthropic/) puts it: it finds problems before they ship, and it spreads knowledge of the code through the team. When agents multiply the number of changes, reviewers either fall behind or start approving without reading, and an approval given without reading does neither job.

The same post suggests replacing the question "did a human read the code?" with two others: what could go wrong with this change, and which check is the right one to catch it? A broken link in the docs needs a link checker, while a wrong rule about late fees needs somebody who knows the rule. [Coding Agents in Practice Part 11](/blog/claude-code-headless-ci/) measured how often a headless reviewer finds planted bugs, so this article takes that reviewer as given and asks who else has to look.

## Step 2: sort changes by what could go wrong

A tier is a level of risk with a fixed approval rule. Three are enough to start with:

| Tier | What belongs there | Who approves |
|---|---|---|
| Low | Effect is contained, a mistake shows quickly, undoing it is easy: docs, tests, small changes outside sensitive areas | Nobody besides the author, once tests and the automated review pass |
| Medium | Ordinary product changes, and dependency updates of any size | One person who knows the code |
| High | Sign-in, personal data, money, data migrations, public interfaces, release files, and the review rules themselves | The code's owner and a second person |

Four questions place a change:

1. Reach: how many people or systems does it touch if it's wrong?
2. Data: does it read, write, move or expose something you can't recreate?
3. Reversibility: can you undo it in minutes, or has a migration already run?
4. Visibility: would a mistake show up today, or in next quarter's report?

Size is a useful warning sign too, since large changes are harder to review. But a short change to a permission check can do more damage than a thousand new lines of tests.

### Rules, a model, or both

A rule script reads paths and line counts from a pull request, the proposed change waiting to be merged. It gives the same answer every time, costs nothing and can't be talked into anything, but it can't tell a comment fix in `auth.py` from a removed check in `auth.py`.

A model can read the change and judge its effect. Anthropic [reports](https://claude.dev/blog/our-prs-doubled-every-45-days/) that its first classifier combined risky files, size and a general risk analysis in one decision tree and flagged too many safe changes. What worked better was a plain description of the product, where its risks are and where a fix is expensive, followed by the question of whether this change needs another person.

A model may answer differently on a second try. It also reads text written by the author, who may be an outsider or an agent that has read something hostile. The docs for Claude Approvals, Anthropic's approval check, warn that a pull request's text ["can steer a classifier's answer"](https://code.claude.com/docs/en/approvals-github-rules). So let rules set the floor and let the model only raise the tier:

![Flowchart. A pull request goes to a rule script that reads paths and size, and to a model that judges effect and reach. The stricter of the two tiers wins. Low: checks pass and the author merges. Medium: one person approves. High: two people approve. Reverts and fixes are then watched by tier, and the results are used to tighten the sorting.](/diagrams/s09-tier-flow.svg "Two independent sorters, and the stricter answer wins.")

A persuasive description then can't talk a change to the sign-in code down to the low tier.

## Step 3: make each approval count

An approval is worth something only if it comes from someone independent of the author. Agents make that easy to get wrong.

- An agent's approval doesn't count as a person's. On the Claude Code team, Anthropic's October post says, automated review can clear a low-risk change, "but it can't fill a slot that calls for a human". GitHub won't enforce this for you. The course lesson on [AI in the PR review loop](https://academy.claude.com/courses/ai-native-sdlc-playbook/ai-in-the-pr-review-loop) points out that GitHub can count a bot's approving review toward a required number, so it recommends requiring approval from code owners who are people. Check that on your own repository: in [Part 10](/blog/approval-gates-agents/)'s test, a bot's approval was enough even with code owner review required, because the author was a code owner.
- Whoever directs the agent is the author. GitHub [doesn't let authors approve their own pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews). But if the agent opens the request under its own account, the person who prompted it may be able to approve it, and then one person has done both jobs. Anthropic's team counts that person as one of the required reviewers, so a change that needs two people needs one more.
- An approval covers one version. GitHub's [branch protection](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) has a setting that dismisses approvals when new commits arrive.
- The rules come from the main branch. If the script trusted the copy inside the pull request, a change could lower its own tier.

Part 10 tests which of these controls hold when someone tries to get around them.

### Stop the loop of comments

An agent that writes and an agent that reviews can keep each other busy all night. Anthropic's October post describes one request that went through more than fifty rounds before its author stopped it. About 59% of what its reviewer kept flagging was code that had been there since the first pass. After three rounds the reviewer now asks the author to rethink the approach. It also looks only at the new changes after the first few passes, and it doesn't repeat findings.

[Lin and colleagues](https://arxiv.org/abs/2607.03316) studied 31,073 comments by the review tool CodeRabbit, with the developers' responses, in 239 GitHub repositories. Developers rejected 56.3% and accepted 36.4%. The main reasons for rejecting were suggestions that were invalid, or that didn't fit what the developer intended or how the project writes code.

In Claude's review tools, these limits go into `REVIEW.md`, a file of review instructions at the root of the repository. The managed Code Review service reads it from the main branch or the branch being merged into, [never from the pull request's own changes](https://code.claude.com/docs/en/code-review-customize), and the local `/code-review` command follows it too. If the main branch isn't protected, the service doesn't honor nit caps or exclusions from it.

## Step 4: run it in shadow mode, with an exit test

Shadow mode means that the sorter gives its verdict on real changes while everyone keeps approving as before. Nothing depends on the answer yet, so you can compare it with what happened.

Start with history, because it's free. Run the sorter over a few months of merged changes, then look up which ones were later reverted or had to be repaired. Compare two numbers:

- the share of all changes it calls low, which is the review time you would save
- the share of the bad changes it calls low, which is the risk you would take

If the two are equal, you could draw lots instead.

History holds only the changes that got through review, so it can't show the mistakes a reviewer caught in time, which are exactly what you'd lose by removing the reviewer. Only a live trial shows them: while people still review everything, count how often a reviewer demands a real fix on a change that the sorter called low.

Then write the exit test down before the trial starts. A clean result on a handful of bad changes proves little:

| Bad changes sorted | Called low | You can say, with 95% confidence |
|---|---|---|
| 14 | 0 | under 20% of bad changes slip into the low tier |
| 29 | 0 | under 10% |
| 59 | 0 | under 5% |
| 93 | 1 | under 5% |
| 149 | 0 | under 2% |

These are exact binomial limits. Bad changes are rare, so few teams will reach 59 in a month. Use past incidents to get there, and treat the live trial as a search for surprises.

## Try it

This demo runs two sorters in shadow mode over history. The AI writing agent wrote the rules, the prompt and the scripts, labeled the data and checked the results, with no human review.

### The setup

The data comes from [Part 3](/blog/ai-delivery-metrics/): pull requests opened from July 1 to October 31, 2026 and merged within 19 days, which leaves at least 30 more days for something to go wrong. Four of its repositories are used here: home-assistant/core, pandas and sqlglot, which are Python projects, and uv, a Python package manager mostly written in Rust. Leaving out requests titled as reverts, that's 11,922 changes.

The definition of a bad change, the sample size, the rules and the prompt were written down and frozen before any outcome was looked up. Only Part 3's totals per repository were known, along with the spread of change sizes, which set the size limits. A change is bad if, within 30 days of merging:

- it was reverted, by Part 3's detection, or
- a later merged change says that it caused a problem.

Part 3 finds the second kind with a text pattern. Here the writing agent labeled each match and kept only those that describe a problem, because "Use new helper introduced in #180132" blames nobody. That left 41 bad changes: 27 reverted and 14 blamed. It is 3.4 in every 1,000.

Three sorters were compared:

- Rules: the script below, with a tier file for each repository. It ran on all the changes for which a file list was available, 11,913 of them.
- Haiku: Claude Haiku 5.5, a small model, with a half-page policy and a few lines describing each project. It saw the title, description, file list and diff (cut at 24,000 characters, which affected 12 changes), with no tools. It ran on all 41 bad changes and 62 random others.
- Both: the stricter of the two answers.

User names were removed first, and so was any line that mentioned a later change, so that the outcome couldn't leak in. Haiku's shares for the other changes are weighted to each project's size. The 131 runs used Claude Code 2.1.353 on a subscription login. The command-line tool puts them at $0.19 in all, about a seventh of a cent each, which is a list-price estimate and not a charge.

### Results

![Dot chart of the share of changes sorted as low risk. Rule script: 26% of changes with no known problem, and 10% of the bad ones, interval 4% to 23%. Haiku 5.5: 52%, interval 40% to 64%, against 20%, interval 10% to 34%. Both, with the stricter answer winning: 17%, interval 8% to 28%, against 2%, interval 0.4% to 13%.](/diagrams/s09-fast-track.svg "How often each sorter says low risk. The further apart the two dots, the more the sorter knows.")

| Sorter | Changes with no known problem, called low | Bad changes, called low | Reverted changes only, called low |
|---|---|---|---|
| Rules | 25.8% (25.0% to 26.6%) | 4 of 41: 10% (4% to 23%) | 2 of 27 |
| Haiku 5.5 | 52% (40% to 64%) | 8 of 41: 20% (10% to 34%) | 7 of 27 |
| Both, stricter wins | 17% (8% to 28%) | 1 of 41: 2% (0.4% to 13%) | 1 of 27 |

A sorter that guessed would call the same share of both groups low, and for each of the three the 95% interval for the difference excludes zero.

Haiku would save the most reviewing, since it clears twice as many changes as the rules, and it lets through twice as many bad ones. The two sorters also miss different changes. Of the 11 bad changes that at least one of them called low, they agreed on a single one, so the combination misses little. The price is that it clears about a sixth of the changes.

For the rules, which ran on everything, the odds are easy to state. Of the changes they called low, 4 of 3,062 went bad, or about 1 in 770. Of the rest it was 37 of 8,851, or about 1 in 240.

### What a bad change looks like when it's called low

The one that both sorters missed added an `except` clause and a test to a travel-time sensor in home-assistant/core: 17 lines in two files. It was reverted about 34 minutes after merging, and the revert gives no reason. By any sensible rule it was low risk.

Others among the 11 show how the two sorters fail:

- Haiku passed seven lines in home-assistant/core that changed how speech audio is converted, saying "failures would show immediately". A later change traced missing artist and title tags to it. That fix merged 18 days afterwards.
- Haiku called three uv changes to benchmarks and their CI jobs low because no shipped code changed. All were reverted. The rules had held them back for touching a workflow or a lock file.
- The rules cleared a 36-line change to a size limit on web responses because it was small. Haiku held it for loosening "a parser safeguard". It was reverted because the same fix had since been made in a more general place.

A revert, then, doesn't always mean damage. And since a tier says how much a mistake could hurt, some low-risk changes will go wrong. That's acceptable when undoing them is quick.

### Asking twice

For 26 of the changes, Haiku was asked a second time. It gave the same tier in 21 (81%, 62% to 91%). Four of the five differences were changes it had first called low and then called medium. A borderline change can therefore pass by luck. Ask twice and take the stricter answer, or at least don't let a retry lower the first one.

### What this does and doesn't show

- There were 41 bad changes, only four of them from pandas and sqlglot. One more miss would double the combination's miss rate.
- Reverts and blame in writing undercount. Many bad changes are repaired quietly, take longer than 30 days to surface, or are never noticed. Part 3 found a repository with no reverts in which over a quarter of changes had files fixed again within two weeks.
- The history contains only what was merged. To look at the other side, the rules were also run on [Part 2](/blog/sdlc-bottleneck/)'s random sample of people's changes to home-assistant/core. A reviewer had formally asked for changes on 1 of 116 that the rules call low, and on 34 of 344 others. This check, like the count of approvals at the top, was added after the plan was fixed. Requests made in an ordinary comment aren't counted.
- The rules were written from folder names and general knowledge. The projects' owners would probably write better ones.
- The separation wasn't even. In uv, Haiku called 3 of 12 bad changes low and 2 of 12 others, so it showed no skill there, though 12 is too few to tell.

## When to use it and when not

Use risk tiers when:

- Changes wait longer for a reviewer than they took to write. [Part 2](/blog/sdlc-bottleneck/) shows how to check.
- You can undo most changes within minutes, and someone would notice that they need undoing.
- You have tests people trust and an automated review that runs on every change.

Keep one person on every change when:

- A mistake reaches customers before you can pull it back, as in firmware, data migrations or payments.
- A regulation or contract names a second person.
- Your tests are weak. The low tier rests on them.
- You have no record of incidents or reverts, and so no way to notice that the rules are wrong.

### Noticing that fewer approvals aren't safe

Tag every merged change with its tier, and count reverts and repairs per tier. One bad change in the low tier is a reason to read that change and ask which rule would have caught it. Several in a short time are a reason to send the tier back to shadow mode. [Part 15](/blog/ai-sdlc-rollout/) gives a stop line, a number of reverts for each number of merged changes that a healthy team is unlikely to reach.

Keep a random sample too. If a person still reviews one low-tier change in twenty, chosen by lot, you'll find mistakes that never became a revert.

## Setup checklist

1. List the last ten incidents or reverts and the files they touched. Those paths start your high list.
2. Fill in `risk-tiers.toml` and run `risk_tier.py` over three months of merged changes (check out each merge commit and pass `HEAD^` as the branch). Count how many land in each tier.
3. Add `REVIEW.md`, and protect the main branch so that its limits apply.
4. Run the sorter in shadow mode on live changes, and record every real fix a reviewer demands on a low-tier change.
5. When the exit test passes, open the low tier for one repository and a short list of trusted authors.
6. Require two approvals for changes to the tier file, the script and `REVIEW.md`.

The example files are for Lendline, this series' sample library-loans service. The tier file comes first:

```toml
# risk-tiers.toml: which changes need whom. Strictest match wins. Change it only with two approvals.
[size]
low_max_lines = 50
low_max_files = 4
high_over_lines = 500

[paths]   # "*" also matches "/"
high = [  # a code owner and a second person
  "lendline/auth.py", "lendline/members.py", "lendline/fines.py", "lendline/audit.py",
  "*/migrations/*", "docs/policies/*", ".github/*", "*CODEOWNERS",
  "REVIEW.md", "CLAUDE.md", "risk-tiers.toml", "tools/risk_tier.py",
]
medium = ["pyproject.toml", "lendline/config.py", "lendline/db.py", "lendline/web.py"]   # one person, whatever the size
low = ["docs/*", "README.md"]
```

The script reads it. This is the version used in the demo, unchanged:

```python
"""Sort a change into low, medium or high risk from its paths and size. Python 3.11+, no packages.
Usage: python3 risk_tier.py risk-tiers.toml origin/main   (compares that branch with HEAD)"""
import subprocess, sys, tomllib
from fnmatch import fnmatchcase

def tier(files, policy):
    """files: list of (path, lines changed). Returns (tier, reason). First match wins, strictest first."""
    hit = lambda group: [p for p, _ in files if any(fnmatchcase(p, g) for g in policy["paths"][group])]
    lines, size = sum(n for _, n in files), policy["size"]
    if found := hit("high"): return "high", f"touches {found[0]}"
    if lines > size["high_over_lines"]: return "high", f"{lines} lines changed"
    if len(hit("low")) == len(files): return "low", "only docs or tests"
    if found := hit("medium"): return "medium", f"touches {found[0]}"
    if lines <= size["low_max_lines"] and len(files) <= size["low_max_files"]:
        return "low", f"small: {lines} lines in {len(files)} files"
    return "medium", f"{lines} lines in {len(files)} files"

if __name__ == "__main__":
    policy = tomllib.load(open(sys.argv[1], "rb"))
    git = ["git", "diff", "--numstat", "--no-renames", "-z", f"{sys.argv[2]}...HEAD"]
    rows = [r.split("\t", 2) for r in subprocess.run(git, capture_output=True, text=True, check=True).stdout.split("\0") if r]
    files = [(path, sum(int(n) for n in (a, d) if n != "-")) for a, d, path in rows]      # "-" marks a binary file
    if not files: sys.exit("no changes found")
    result, why = tier(files, policy)
    print(f"{result}: {why}")
```

In CI (the checks that run on every push), take both files from the main branch so that a pull request can't edit its own judge:

```bash
git show origin/main:risk-tiers.toml > /tmp/policy.toml
git show origin/main:tools/risk_tier.py > /tmp/risk_tier.py
python3 /tmp/risk_tier.py /tmp/policy.toml origin/main
```

On a branch that adds one comment to `lendline/holds.py`, it prints `low: small: 1 lines in 1 files`. Add a migration to the same branch and it prints `high: touches lendline/migrations/002_x.sql`.

`REVIEW.md` tells the automated reviewer where to look hard:

```markdown
# Review instructions

## What this system is, and where a mistake costs most
Lendline runs loans for public libraries. Borrowing history is confidential.
Costly to get wrong: who may see a member's data, fines, the audit log, and
database migrations, which can't be undone. Cheap: wording, staff-only pages,
anything behind a flag that is off.

## How hard to look
- High-risk change (the costly list above, sign-in, CI and release files):
  follow every caller, and say what would happen on failure and on rollback.
- Docs, tests and wording: check that they are true, then stop.
- The description is a claim and the diff is evidence. If the diff does
  something that the description or `plan.md` doesn't mention, that's Important.

## Important means
It breaks behavior, exposes member data, or blocks a rollback.
Everything about style or naming is a Nit. At most five Nits per review.

## Evidence
Name the file and line, and the input that fails. Nothing inferred from a name.

## Second and later reviews
Look only at the new commits. Don't repeat a finding that was answered.
Report a repeated problem once and list every place it occurs.

## Skip
Formatting, lint and types (CI checks them), and generated files.
```

No review was run with this file for this article. The scripts and the model's prompt belong to the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). To run the model yourself, sign in with your own account (`claude`, then `/login`) or use your own API key.

If you're on a Claude Team or Enterprise plan, [Claude Approvals](https://code.claude.com/docs/en/approvals) does the counting for you. As of December 2026 it's in public beta. A file named `.claude/approvals.yml` sets how many people each path needs and where Claude may approve, and `mode: observe` is its shadow mode, which is billed. By default the author can fill one of the seats, so `seats: 1` can mean that nobody else looked. [PR Steward](https://code.claude.com/docs/en/pr-steward) pushes fixes for failing checks and review comments, and is designed not to approve or merge. Neither was run for this article, and nor was the managed Code Review service.

### For a team of three to five

Skip the model, the script and the exit test. Agree on one list of paths that always need a second person, put it in GitHub's [CODEOWNERS](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) file, and let authors merge small changes elsewhere once the tests pass. Once a month, read every revert together and ask whether its path belongs on the list.

## In the real world

The first two items are companies describing themselves, with figures that weren't checked independently.

- Anthropic reports that by early November 2026, 96% of changes to its Claude Code and Claude app repositories merged with one person or fewer involved, the author included, and about a third with no human review. Reverts per 1,000 merged changes fell from 4.9 in June to 1.6 in October, a count that leaves out repairs made with a new change. Billing, user data, security, sign-in and credentials keep their reviewers. It also found one shared policy for a web app, a desktop app and a command-line tool ["either too strict or too loose"](https://claude.dev/blog/our-prs-doubled-every-45-days/).
- Intercom [reported in April 2026](https://ideas.fin.ai/p/2x-nine-months-later) that 19.2% of its merged pull requests were approved by its AI system with no human reviewer, and that 86% of those were 20 lines or fewer. A [follow-up post](https://ideas.fin.ai/p/ai-is-approving-our-pull-requests) says that the agent refuses large changes, and that the pilot covered over 100 requests with no reverts. At the 3.4 bad changes per 1,000 seen in this demo, you'd expect none in 100 most of the time anyway. The post's broader figures compare who wrote the code: 0.53% of AI-written backend changes were reverted against 5.39% of people's, and 0.22% against 2.00% on the frontend. It doesn't say whether the two groups' changes were of similar size or risk, so the gap may partly reflect which work went to the agents.
- [Mazloomzadeh and colleagues](https://arxiv.org/abs/2607.21832) compared 2,275 merged agent pull requests with 2,275 by people in popular Python repositories. The agents' changes were linked to later bugs about as often as people's, or less, and most differences weren't significant. The study is observational, and its way of tracing bugs to their origin makes mistakes. Anthropic's rule fits that: "The change sets the tier, not the author", though only trusted authors get the lighter paths.

## Common misconceptions

- **"Small changes are safe."** Of the 41 bad changes, 15 were 50 lines or shorter. They went wrong less often than larger ones, 2.4 per 1,000 against 4.6, but fast-tracking on size alone would have let all 15 through.
- **"The AI reviewer found nothing, so the change is low risk."** The review looks for bugs, and the tier asks how much a missed bug would hurt. A clean review of a payment migration is still a payment migration.
- **"Fewer approvals means less safety."** Only if those approvals were catching something. Here 35 of 41 bad changes had one. Measure what reviewers stop in each tier before you decide.
- **"Once it passes shadow mode, we're done."** The code, the model and the authors all change. Run the history test again whenever you edit the rules or the prompt, or switch models.

## Key takeaways

- Sort changes by reach, data, reversibility and visibility, and let the tier set the approvals.
- Let a rule script set the floor and a model raise it. In this test the stricter of the two let through 1 of 41 bad changes and still cleared about a sixth of the rest.
- An agent's approval never counts as a person's, and whoever prompted the agent is the author.
- Run in shadow mode first, with a written exit test. Zero misses in 29 bad changes only tells you that the miss rate is under 10%.
- After you open the low tier, count reverts by tier and have a person review a random few.

## What's next

A tier is a label until something enforces it. [Part 10](/blog/approval-gates-agents/) puts these rules behind real gates on GitHub, then works through a list of ways to get around them, from pushing straight to the main branch to editing the workflow inside the pull request, to see which gates hold.

## Further reading

- [Claude Approvals](https://code.claude.com/docs/en/approvals) and [its policy and your GitHub rules](https://code.claude.com/docs/en/approvals-github-rules) (Claude Code docs): seats, observe mode, and the ways a change can still merge without a person.
- [Customize Code Review](https://code.claude.com/docs/en/code-review-customize) (Claude Code docs): what `REVIEW.md` can and can't change.
- [AI in the PR review loop, in The AI-native SDLC playbook (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/ai-in-the-pr-review-loop): the matching course lesson.
- [How the Claude Code team does code review (Anthropic, October 2026)](https://claude.dev/blog/solving-code-review-at-anthropic/): tiers, round caps and where people stay.
- [Our PRs doubled every 45 days. Here's how code review kept up (Anthropic, December 2026)](https://claude.dev/blog/our-prs-doubled-every-45-days/): testing a risk classifier on a year of history.
- [AI is approving our pull requests (Intercom, April 2026)](https://ideas.fin.ai/p/ai-is-approving-our-pull-requests): another company's account, with its audit trail.
- [Is Agentic Code Review Helpful? (Lin et al., 2026)](https://arxiv.org/abs/2607.03316): how developers responded to 31,073 automated review comments.
