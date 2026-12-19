---
title: "Find Your Bottleneck: Where Changes Wait When Agents Write Code"
description: "Map where a change waits from idea to release: stage times for eight open-source repos, and a queue model of coding 5x faster with review unchanged."
slug: "sdlc-bottleneck"
category: "software-delivery"
tags: ["software-delivery", "code-review", "agents", "observability"]
series: "ai-native-sdlc"
seriesOrder: 2
pubDate: 2027-01-03
---

## TL;DR

Faster coding only helps until the next stage fills up, so the first job is to find where changes wait. This article gives you a one-page stage map, the arithmetic behind queues, and two measurements. In the public history of eight open-source repositories, the median change waited longer for a stable release after it was merged than it had taken to get merged, in every repo. In a queue model of an eight-person team (a model, with review times assumed), making coding five times faster merged 39% more changes a week, and the median change took four times as long to go from opened to merged. GitHub timestamps miss planning, design and most of the coding, and open-source projects aren't company teams, so use the method on your own data and don't borrow these numbers.

## Why it matters

Make coding five times faster on a simulated team of eight, change nothing else, and the team merges 39% more changes a week. The median change also takes four times as long to get from opened to merged, 12.0 working hours instead of 2.8.

Reviewers worked at the same speed as before. They were already busy 67% of the time, so the extra changes stood in line.

Something similar shows up in real companies. [Chen and Stratton](https://fion.ac/jellyfish.pdf), in the December 16, 2026 version of a Harvard working paper, studied 655 firms. After firms adopted coding agents, pull requests opened rose by an estimated 35.7%, and the average time from submitting a pull request to merging it rose by 56.1%. Firms chose when to adopt, so the estimate rests on comparing early and late adopters, and the paper has not been peer reviewed.

Whether agents speed up the coding itself is a separate question, and [METR's trials](/blog/how-claude-code-works/) have given mixed answers. This part asks what happens to a change after it's written, and which stage to fix first.

## The intuition

Think of a supermarket with eight people filling carts and one open checkout. Give every shopper a faster cart and people don't get home any sooner. The line at the till gets longer, and each shopper spends more of the visit standing in it.

A change to software makes the same trip. Someone works on it, then it sits until the next person is free, then someone works on it again. The time it sits is wait time, and the time somebody spends on it is work time. The stage that holds everything else back is the bottleneck.

The analogy breaks in two places. Shoppers don't come back from the till with half their cart rejected, and changes do. And in most teams the cashiers are also the shoppers: the people who review are the people who write, so an hour spent clearing the line is an hour not spent filling it.

## Step 1: map one change

Pick one change that shipped last week and write down when each thing happened to it. Seven stages cover most teams, and each is a pair of timestamps:

| Stage | Starts when | Ends when | Where the timestamps live |
|---|---|---|---|
| Plan | the request is created | someone accepts it | tracker |
| Design | the request is accepted | the spec is approved | tracker, design docs |
| Build | the first commit is written | the PR is ready for review | git, PR history |
| Test | CI starts | CI finishes | CI history |
| Review | the PR is ready | the last required approval | PR history |
| Release | the PR is merged | users have it | deploy log |
| Maintain | a problem is detected | the fix is live | incident log |

A PR is a pull request, a proposed change waiting to be merged into the main code. CI, continuous integration, is the automatic build and test run that each PR triggers.

Anthropic's article on [where to start](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) uses a similar table and asks for one to three months of data per stage. It says to pick the stage with the longest wait, provided it has an owner with time reserved each week. DORA, Google Cloud's research program on software delivery, calls the exercise [value stream mapping](https://dora.dev/guides/value-stream-management/) and adds a useful warning: "You generally need low precision in the data." If review takes two days and CI takes twelve minutes, an error of an hour changes nothing.

Each pair measures elapsed time, which mixes waiting and working. "Ready to first review" is nearly all wait. "First review to last approval" is both, with the PR moving between two people.

## Step 2: why a faster stage makes the next one slower

### Little's law: the queue you can count

Little's law says that the average number of items in a system equals the rate they arrive times the average time each one spends there ([Little, 2011](https://people.cs.umass.edu/~emery/classes/cmpsci691st/readings/OS/Littles-Law-50-Years-Later.pdf)). Turn it around and you can estimate a wait from two numbers anyone can count:

```text
average wait = PRs waiting / PRs finished per day
12 waiting / 8 a day  = 1.5 days
30 waiting / 10 a day = 3.0 days
```

The second team merges more per day and is slower for everyone in the line. Using today's queue to predict the next change's wait assumes the pace holds. If the pile grows every week, a change that joins the line today will wait longer than one that left it this morning.

### Utilization: why the last 20% hurts

Utilization, or load, is the share of available time a stage is busy. Waits don't rise in a straight line with it. In the simplest textbook queue, with one reviewer, random arrivals and reviews that average 30 minutes, the mean wait before a review starts is `30 min × load / (1 − load)`:

| Reviewer load | Mean wait for a review to start |
|---|---|
| 50% | 30 minutes |
| 80% | 2 hours |
| 90% | 4.5 hours |
| 95% | 9.5 hours |

Going from 80% to 90% busy adds an eighth more work and more than doubles the wait. At 100% the queue keeps growing for as long as the load stays there.

### Amdahl's arithmetic: what a 5x speedup delivers

Writing code is one part of the job. Chen and Stratton estimate that engineers spend 30% to 40% of their time on it. Take 35%, make it five times faster and leave the rest alone:

```text
1 / (0.65 + 0.35 / 5) = 1.39x as many changes
```

Even infinitely fast coding would give only 1.54x. Computer engineers know this reasoning as [Amdahl's law](https://www3.cs.stonybrook.edu/~rezaul/Spring-2012/CSE613/reading/Amdahl-1967.pdf), from a 1967 paper about parallel machines. It also limits [running several agents in parallel](/blog/claude-code-parallel/): the results still reach one reviewer.

Put the two together: a review stage that was 75% busy and receives 1.39 times the work needs 104% of its time. With these numbers, any review stage more than 72% busy before the speedup is over capacity after it.

### The constraint moves

The [theory of constraints](https://www.leanproduction.com/theory-of-constraints/), which Eliyahu Goldratt developed for factories, starts from one observation: a process moves at the pace of its slowest stage, so improving any other stage barely helps. When you fix that stage, another one becomes the slowest. Anthropic's article ends on the same point. The reward for the work, it says, is "A new bottleneck."

## Step 3: pick the first fix

Start with the stage that has the longest wait and a person willing to own it. Then ask what kind of wait it is, because the same two-day delay has different cures:

| What you see | Likely cause | First fix to try |
|---|---|---|
| Long wait before the first review, short after | reviewers are busy, or don't know they're needed | reserve review time each day; send fewer changes to people |
| Many rounds between first review and approval | the change was unclear or too big | agree on the plan before the code; smaller changes |
| Approved changes sit unmerged | it's nobody's job, or CI must run again | merge automatically once checks pass |
| CI is most of the elapsed time | every PR runs every test, or jobs wait for machines | run the affected tests first; add machines |
| Merged code waits to ship | releases are batched on a calendar | release more often, or accept the wait on purpose |

Anthropic's article describes three levels of maturity, which it calls crawl, walk and run: "Crawl: People prompt", "Walk: People approve", "Run: People set limits and/or policies". For review, crawl means a colleague reads every PR. Walk means an AI reviewer comments on every PR and a code owner still approves each one. Run means rules the team wrote decide which changes need a person. A team can be at a different level in each stage, and the level worth raising is the bottleneck's.

Before changing anything, write down the wait you want to shrink and a quality number that must not get worse. [Part 3](/blog/ai-delivery-metrics/) covers how to choose both.

### When the data isn't there

Plan and design often leave no timestamps, because the work happened in a meeting or a chat thread. You can still start:

1. Walk through five recent changes with the people who made them and write down the dates they remember. Being a day out is fine when the wait is two weeks.
2. Ask the team to guess the longest wait before you measure it, then compare.
3. Start recording one new timestamp this week, such as when a request was accepted. In a month you'll have data.

## Try it

This part has two demos: stage times from public pull requests, and a queue model fed with them. The AI writing agent wrote the scripts and checked the results; no person reviewed them. Neither demo ran Claude Code.

### Demo 1: where changes wait in eight repositories

The selection rule was written down before any PR was queried: eight shapes of project, each with an ordered list of candidates, taking the first one with at least 200 PRs in the window that lands most of its changes through GitHub's merge. All eight first choices qualified. The window is PRs opened from July 1 to October 31, 2026, read on December 19. That gave 36,817 PRs. A random sample of 600 per repo was read in detail, and the table uses the sampled PRs that people opened and that were merged to the main branch.

Medians, in hours unless marked:

| Repository | PRs | CI on last commit | Ready to first review | Ready to merged (95% CI) | Merged to stable release (95% CI) |
|---|---|---|---|---|---|
| astral-sh/uv | 252 | 14 min | 0.7 | 0.7 (0.4-1.1) | 26 (22-32) |
| microsoft/vscode | 394 | 58 min | 0.5 | 1.5 (1.2-1.7) | 137 (132-145) |
| home-assistant/core | 489 | 15 min | 2.2 | 4.4 (3.3-7.3) | 521 (479-556) |
| tobymao/sqlglot | 455 | 6 min | 2.7 | 5.0 (3.6-6.9) | 93 (76-100) |
| openai/codex (10 days) | 136 | 13 min | 2.0 | 5.3 (2.3-9.0) | 39 (29-43) |
| pandas-dev/pandas | 363 | 61 min | 23 | 20 (18-25) | 2,177 (1,797-2,467) |
| dotnet/runtime | 317 | 3.9 h | 5.4 | 30 (24-44) | not reached |
| prometheus/prometheus | 222 | 28 min | 21 | 67 (42-92) | 1,007 (933-1,049) |

"Ready" is when the PR was opened, or when it left draft. First review means the first one by a person other than the author, and covers only PRs that had one (38% in pandas, 54% in uv, 84% or more elsewhere). That is why pandas can show a longer wait for review than to merge. The intervals are bootstrap intervals: they show how much each median moves when the sampled PRs are redrawn at random.

![Dot and line chart of five stages for eight repositories on a log time scale, from under a minute to over 60 days. Dots are medians, lines run to the 90th percentile. In every repository the purple merge-to-stable-release dot is furthest right: about one day for uv, 1.6 days for codex, 4 days for sqlglot, 6 days for vscode, 22 days for home-assistant core, 42 days for prometheus and 91 days for pandas, while over half of dotnet runtime's changes were not yet in a stable release. Ready to first human review has medians from 28 minutes in vscode to 23 hours in pandas, with 90th percentiles up to 9 days. First review to last approval has a median near zero everywhere but 90th percentiles up to 13 days.](/diagrams/s02-stage-waits.svg "Stage times for merged PRs opened by people, July to October 2026. Dot: median. Line: to the 90th percentile.")

The longest wait came after the merge in every repo, which a team that only tracks "time to merge" would never see. For dotnet/runtime, 207 of the 317 changes weren't in a stable release when the data was read, because the main branch had moved on to the next yearly version. These waits are mostly a choice: home-assistant ships monthly, and libraries batch changes so that users upgrade less often. A web service that deploys on every merge has no such stage.

Before the merge, the wait for a first review was the largest part in six of the eight repos. In pandas and dotnet/runtime, the back-and-forth between first review and last approval took more of the total. The median for that back-and-forth is close to zero everywhere, because in most PRs the first review is the approval. The 90th percentile, the time that one PR in ten exceeds, ran from 2 hours to 13 days, and those slow PRs are the ones people remember.

Two traps turned up in the data. The first is that bots count as reviewers unless you exclude them. On sqlglot's last 100 merged PRs by people, the median wait for a first review was 3.6 hours. Counting review bots, it was 0.1 hours, on the same PRs.

The second is that a public repo may be a mirror. After July 10, every merged PR to codex's main branch came from a bot that opened and merged it, with a median of about 15 seconds between the two. Only 136 merged PRs there came from people, all from the window's first ten days, so all of them were read instead of a sample.

### Demo 2: coding five times faster, review unchanged

The second demo is a discrete-event simulation, a program that plays out each change as a list of timed events. Eight developers each loop: write code, do the rest of the job, open a PR, start the next change at once. The PR runs CI, waits for the one review slot, gets reviewed, and may come back.

PR sizes, CI times and the share sent back with a formal request for changes (2.5%, the median repo) come from Demo 1. Three inputs are assumptions, because GitHub doesn't record them: coding takes 35% of a developer's time, a review takes 10 minutes plus an hour per 300 changed lines up to three hours, and each working day has eight hours. The developers' pace was then set so that the model's median wait for a first review matches the eight repos' middle value. With simple inputs, the simulator's waits match the standard queueing formula within 3%.

Each scenario ran 400 times, for 60 working days, after 20 simulated days to let the queue settle:

| Scenario | Review load | Merged per week | Median time, opened to merged (95% CI) | Waiting for review on day 60 |
|---|---|---|---|---|
| Baseline | 67% | 36.6 | 2.8 h (2.8-2.9) | 1.3 |
| Coding 5x faster | 93% | 50.8 | 12.0 h (11.2-12.8) | 14.2 |
| 5x, second review slot | 47% | 51.0 | 1.5 h (1.5-1.6) | 0.3 |
| 5x, 30% of PRs need no human | 65% | 50.8 | 2.1 h (2.0-2.1) | 1.4 |
| 5x, each PR split in two | 100% | 44.2 | 65.5 h (63.0-67.9) | 220 |

Taking 30% of PRs out of the human queue brought the wait back to the baseline without adding a reviewer. Which 30% is safe to take out is the subject of [Part 9](/blog/risk-tiered-code-review/).

Splitting PRs made things much worse here, and that result depends on one assumption. Every review in the model costs 10 fixed minutes, so two halves cost 10 minutes more than one whole. With a fixed cost of 2 minutes, splitting barely mattered: 3.9 hours against 3.8 unsplit. The model also leaves out the usual reasons to prefer small changes, such as better reviews and easier rollbacks. What it does show is that splitting adds no review capacity.

How much the speedup hurts depends on how busy reviewers were to begin with:

![Line chart of median time from opened to merged, in working hours on a log scale, against the share of review capacity in use before the speedup. Before the speedup the median rises slowly from 1.9 hours at 42% load to 2.2 at 54%, 2.8 at 67%, 3.7 at 76% and 5.3 at 84%. With coding five times faster it rises from 2.5 hours to 3.7, 12.0, 36.9 and 77.2 hours at the same starting loads.](/diagrams/s02-queue-load.svg "The same 5x coding speedup for teams whose reviewers start out less or more busy. Queue model, 400 runs per point.")

A team whose reviewers were 42% busy would barely notice the extra work. At 84%, the median went from under a day to almost two working weeks and was still growing when the run stopped.

### What this does and does not show

Demo 1 describes eight public projects. GitHub records nothing before the first commit, a rebase can rewrite when that commit seems to have been made, and "ready to first review" includes nights and weekends. None of it says whether agents caused any wait.

Demo 2 is a model. Its developers don't stop to clear the backlog when it grows, and a long queue doesn't make anyone review less carefully. Trust the direction and the shape of the curve, and replace the inputs with your own before quoting an hour figure.

## When to use it and when not

Map your stages when:

- Coding got faster and delivery didn't.
- People disagree about what is slow. A page of medians settles that sooner than a meeting.
- You're about to buy or build something for one stage. Check that the stage is the bottleneck first.

Skip it, or keep it to a whiteboard, when:

- You merge a few changes a week. With ten data points, the median means little; talk through each change.
- The answer is already obvious. If 40 PRs are waiting for one reviewer, start there.
- The numbers would be used to compare people. A stage map describes a process, and using it to rank reviewers will get you fast, careless approvals.

## Setup checklist

1. Guess first: ask the team to name the longest wait.
2. Run the script below on your main repository.
3. Fill in the stage map, using dates people remember where there's no data.
4. Name one stage, one owner and one fix to try for 30 days.
5. Write down the quality number that must not get worse, and the date you'll look again.

The stage map, as `stage-map.yaml`:

```yaml
# stage-map.yaml: one page per team. Fill it from the last 1 to 3 months. Guess first, then replace guesses with data.
team: library-loans
period: 2026-10-01 to 2026-12-31
stages:            # wait = nobody is working on it; work = somebody is. Use medians, and note the p90.
  - {stage: plan,     from: request created,     to: request accepted,       source: tracker,        wait: todo, work: todo, p90: todo}
  - {stage: design,   from: request accepted,    to: spec approved,          source: tracker,        wait: todo, work: todo, p90: todo}
  - {stage: build,    from: first commit,        to: PR ready for review,    source: git and PRs,    wait: todo, work: todo, p90: todo}
  - {stage: test,     from: CI started,          to: CI finished,            source: CI history,     wait: todo, work: todo, p90: todo}
  - {stage: review,   from: PR ready for review, to: last required approval, source: stage_waits.py, wait: todo, work: todo, p90: todo}
  - {stage: release,  from: PR merged,           to: live for users,         source: deploy log,     wait: todo, work: todo, p90: todo}
  - {stage: maintain, from: problem detected,    to: fix live,               source: incident log,   wait: todo, work: todo, p90: todo}
longest_wait: todo   # the stage, not the person
owner: todo          # who has time reserved each week to fix it
first_fix: todo      # one change, small enough to judge in 30 days
guardrail: todo      # the quality number that must not get worse
recheck_on: todo     # the bottleneck moves; redo this page on this date
```

The script reads the last 100 merged PRs through the [GitHub CLI](https://cli.github.com/) with your own login. It only reads, and it leaves out bots on both sides:

```python
"""Where do merged pull requests wait? Usage: python3 stage_waits.py OWNER/REPO"""
import json, statistics, subprocess, sys
from datetime import datetime

QUERY = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){
  pullRequests(states:MERGED,first:100,orderBy:{field:CREATED_AT,direction:DESC}){nodes{
    createdAt mergedAt author{__typename login}
    reviews(first:50){nodes{submittedAt state author{__typename login}}}}}}}"""
owner, name = sys.argv[1].split("/")
out = subprocess.run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", "owner=" + owner, "-f", "name=" + name],
                     capture_output=True, text=True, check=True).stdout
person = lambda x: x["author"] and x["author"]["__typename"] == "User"
hours = lambda a, b: (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 3600
waits = {"opened to first review": [], "first review to last approval": [], "last approval to merge": []}
prs = [p for p in json.loads(out)["data"]["repository"]["pullRequests"]["nodes"] if person(p)]
for p in prs:
    seen = [r for r in p["reviews"]["nodes"] if person(r) and r["submittedAt"]
            and r["submittedAt"] <= p["mergedAt"] and r["author"]["login"] != p["author"]["login"]]
    approved = [r["submittedAt"] for r in seen if r["state"] == "APPROVED"]
    if approved:
        first, last = min(r["submittedAt"] for r in seen), max(approved)
        for w, a, b in zip(waits.values(), (p["createdAt"], first, last), (first, last, p["mergedAt"])):
            w.append(hours(a, b))
print(f"{len(prs)} merged PRs by people, {len(waits['last approval to merge'])} approved by another person")
for label, w in waits.items():
    if len(w) > 1:
        print(f"{label:30} median {statistics.median(w):6.1f} h   p90 {statistics.quantiles(w, n=10)[8]:6.1f} h")
```

On `tobymao/sqlglot`, on December 19, 2026, it printed:

```text
100 merged PRs by people, 58 approved by another person
opened to first review         median    3.6 h   p90   24.9 h
first review to last approval  median    0.0 h   p90   25.4 h
last approval to merge         median    0.7 h   p90   18.0 h
```

It needs Python 3.11 or later. For the wait after the merge, compare merge times with your deploy log. The collector, the simulator and the aggregated results belong to the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc).

### For a team of three to five

Skip the plan, design and maintain rows at first, along with the percentiles. Run the script, add your release wait, and spend half an hour with the five slowest changes of the last month. Put the fix and the recheck date in the README. A small team's bottleneck is often one person's calendar, and a fixed review hour each day may be the whole project.

## In the real world

- Anthropic reports that on claude.ai's web app, the median wait for approval fell from 5 hours to 2 between roughly August and early November 2026, and the median from landing to production fell from 11 hours to 4 ([claude.dev, December 8, 2026](https://claude.dev/blog/our-prs-doubled-every-45-days/)). By those company figures, the longer wait was after the merge there too.
- [He and colleagues](https://arxiv.org/abs/2607.01904) followed 802 developers at one company whose CTO set a goal of doubling merged PRs per engineer. Throughput reached the target in the tenth month, and review load per reviewer doubled. The slowest tenth of PRs took longer and longer through 2025, up to about 66 hours, and then sped up as more PRs skipped human review. The company kept pace "by routing work around human review rather than by reviewing faster".
- DORA's [2025 report](https://dora.dev/research/2025/dora-report/), a survey of nearly 5,000 people, associates AI adoption with higher delivery throughput and also with higher instability, meaning more deployments that need fixing. It calls value stream management a "force multiplier" that turns local gains into team results. These are associations in survey answers.
- In the Harvard study, 79.1% of firms had adopted AI code review tools, yet people still wrote the overwhelming majority of reviews.

## Common misconceptions

- **"If coding is five times faster, we'll ship five times as much."** Coding is perhaps a third of the job. With the other 65% unchanged, the ceiling is 1.39 times, and only if every later stage can take the extra work.
- **"Reviewers should be busy all the time."** A reviewer at 95% load in the textbook queue leaves a 30-minute review waiting 9.5 hours on average.
- **"Review is always the bottleneck."** It was the largest wait before the merge in most of these repos. After the merge, waiting for a release took longer in all eight.
- **"The median looks fine, so review is fine."** In home-assistant/core the median wait for a first review was 2.2 hours, and one PR in ten waited more than four days.
- **"Once we fix the bottleneck, we're done."** The next-slowest stage takes over. In the model, the team with a second review slot sends 39% more changes a week to whatever comes after the merge.

## Key takeaways

- Measure the waits between stages as well as the work inside them.
- Two numbers give you a first estimate: PRs waiting, divided by PRs finished per day.
- A faster stage helps until the next one fills up. In the model, review stages more than about 70% busy couldn't absorb coding that was five times faster.
- Look past the merge. In all eight repos here, the longest wait was for a release.
- Exclude bots, report a high percentile next to the median, and check that a public repo isn't a mirror.
- Fix one stage with one owner for 30 days, then measure again, because the bottleneck will have moved.

## What's next

You now have a candidate for the first fix, and you need to know whether it worked. That takes one speed number and one quality number, and both are easier to get wrong than they look. [Part 3](/blog/ai-delivery-metrics/) ranks these same repositories under different, equally reasonable definitions and counts how often the answer flips.

## Further reading

- [The path to an AI-native SDLC: where and how to start (Anthropic, 2026)](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start): the stage table, crawl/walk/run, and how to run a first fix with one team.
- [What changes and where to start, in The AI-native SDLC playbook (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook): the introduction to the course this series follows.
- [DORA's guide to value stream management](https://dora.dev/guides/value-stream-management/): how to run a mapping session, step by step.
- [Our PRs doubled every 45 days. Here's how code review kept up (Anthropic, 2026)](https://claude.dev/blog/our-prs-doubled-every-45-days/): one company's account of moving its review bottleneck.
- [Artificial Intelligence in the Firm: Bottlenecks in Software Production (Chen and Stratton, December 16, 2026 version)](https://fion.ac/jellyfish.pdf): the 655-firm study. Its numbers changed between versions, so check the date on the one you read.
- [AI Writes Faster Than Humans Can Review (He et al., 2026)](https://arxiv.org/abs/2607.01904): one company's 802 developers, month by month.
- [Little's Law as Viewed on Its 50th Anniversary (Little, 2011)](https://people.cs.umass.edu/~emery/classes/cmpsci691st/readings/OS/Littles-Law-50-Years-Later.pdf): the law, its proof and its uses, by its author.
