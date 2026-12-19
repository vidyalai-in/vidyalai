---
title: "Measuring Delivery When Agents Write the Code: Two Numbers"
description: "DORA's five metrics, why PR counts mislead, how to define a revert rate, and a test: seven repos ranked 16 ways to see how often the answer flips."
slug: "ai-delivery-metrics"
category: "software-delivery"
tags: ["software-delivery", "code-review", "agents", "statistics"]
series: "ai-native-sdlc"
seriesOrder: 3
pubDate: 2027-01-05
---

## TL;DR

To know whether agents improved your delivery, you need one speed number and one quality number, each with its definition written down before you look. This article covers DORA's five current metrics, what Anthropic, Intercom and Salesforce report about themselves, and why counts of pull requests mislead. It then ranks seven open-source repositories under eight reasonable definitions of speed and eight of quality. Swap one speed definition for another and the answer to "which of these two repos is faster?" flipped 28% of the time, and still 26% when both differences were statistically clear. Quality flipped 19% of the time, mostly because reverts are too rare to compare: two repos had none, and one had a single revert in 1,287 changes. These are seven public projects over four months, chosen to differ from each other, so read the percentages as a warning about definitions and not as rates to expect on your team.

## Why it matters

Did Prometheus, the monitoring system, get faster or slower at merging changes this autumn? Count only the pull requests people opened, and the median time to merge went from 54 hours to 83. Count the bots' pull requests too, and over the same months it fell from 62 hours to 25.

Both numbers are correct, and either could sit on a dashboard labeled "median time to merge". One says things got worse. The other says the project more than doubled its speed, and only that one is statistically clear.

Teams adopting coding agents meet this problem early. Agents open more pull requests, bots review and merge some of them, and the mix of work changes from month to month. A metric that was good enough last year can now move because the mix moved.

[Part 2](/blog/sdlc-bottleneck/) found where changes wait. This part is about the two numbers that tell you whether fixing that wait worked.

## The intuition

Think of judging a restaurant kitchen. You could time how long a typical order takes, count the plates that leave each hour, or look at the slowest table of the night. You could track dishes sent back, complaints, or refunds. All of these are reasonable, and a kitchen can improve on one while slipping on another. If it starts sending each side dish on its own plate, plates per hour goes up and nobody eats sooner.

A change to software is an order, and a pull request (PR, a proposed change waiting to be merged) is a plate.

The analogy breaks on quality. A diner sends back a bad dish within minutes, while a bad change can sit in production for weeks before anyone notices. The quality number always arrives later than the speed number.

## Step 1: the five numbers DORA uses

DORA is a research program run by Google Cloud that has surveyed software teams for over a decade. Many teams still quote its "four keys". There have been five metrics since 2024, and one of the old names is gone. These are the names and definitions in [DORA's current guide](https://dora.dev/guides/dora-metrics/), last updated January 5, 2026:

| Group | Metric | Definition in the guide |
|---|---|---|
| Throughput | Change lead time | "The amount of time it takes for a change to go from committed to version control to deployed in production." |
| Throughput | Deployment frequency | "The number of deployments over a given period or the time between deployments." |
| Throughput | Failed deployment recovery time | "The time it takes to recover from a deployment that fails and requires immediate intervention." |
| Instability | Change fail rate | "The ratio of deployments that require immediate intervention following a deployment." |
| Instability | Deployment rework rate | "The ratio of deployments that are unplanned but happen as a result of an incident in production." |

Failed deployment recovery time replaced "mean time to recover" in 2023, because the old definition didn't separate failures caused by a software change from outside causes such as a data center outage. Deployment rework rate arrived in 2024 ([DORA's history of the metrics](https://dora.dev/insights/dora-metrics-history/)).

The failure metrics need a deploy log and a record of incidents. Most teams have pull request history first, so PR numbers stand in for them.

### Lead time and cycle time

Lead time runs from a starting event to the moment users have the change. Cycle time usually means a shorter stretch inside it, such as from the first commit to the merge. Neither word fixes the two endpoints. DORA's lead time starts at the commit, while the example target in [Anthropic's article on where to start](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) starts at the ticket: "median days from ticket to deploy". When you read "lead time fell 30%", look for both ends.

## Step 2: what companies report, and what the definition leaves out

Every number in this table is a company describing itself, and none was checked independently:

| Company | Speed number | Quality number | Left out |
|---|---|---|---|
| Anthropic, [Claude Code and Claude apps](https://claude.dev/blog/our-prs-doubled-every-45-days/) (December 8, 2026) | merged changes per week, up more than 12x in 23 weeks | merged reverts per 1,000 merged changes, from 4.9 in June to 1.6 in October | "Fix-forwards are not counted as reverts" |
| [Intercom](https://ideas.fin.ai/p/2x-nine-months-later) (April 16, 2026) | merged PRs divided by everyone in R&D, doubled in nine months | downtime from breaking code changes, down 35% over 11 months | the size and value of each PR; the post calls the metric "not quite perfect" |
| [Salesforce](https://www.salesforce.com/news/stories/agentic-shift-for-salesforce-engineers/) (September 9, 2026) | "Effective Output", a machine-learning score for each commit built with Stanford, up 200.3% in July year over year; merged PRs per developer up 88.1% | total incidents, down 5% in a [May 2026 post](https://www.salesforce.com/news/stories/how-engineering-became-agentic/) | how the score is calculated, so outsiders can't reproduce it |

A fix-forward repairs a bad change with another change instead of undoing it. A team that always fixes forward has a revert rate of zero.

Salesforce's two speed numbers describe the same engineers in the same month, and one is more than twice the other.

Anthropic's revert rate has a subtler property. It divides the reverts merged in a month by the changes merged in that month. Suppose five changes in every 1,000 are eventually reverted, half of them in the following month. With steady volume the rate reads 5.0. If merges double every month, last month's smaller batch supplies half the reverts, and the rate reads 3.75 with no change in risk. The effect fades when reverts come quickly. In vscode, 96% of the reverts found within 30 days came within seven. Tracking each month's changes forward removes it.

## Step 3: why counting pull requests misleads

A PR is a container, and the team decides how much goes in it. Split one change into three and the count triples while users get the same thing.

That makes the count easy to move once it becomes a target, the effect known as Goodhart's law, which [Measuring LLMs Part 1](/blog/why-llm-evals-are-hard/) covers for benchmarks. DORA's guide puts "Setting metrics as a goal" first in its list of pitfalls.

Not every rise is gaming. [He and colleagues](https://arxiv.org/abs/2607.01904) studied a company whose CTO set a goal of doubling merged PRs per engineer, using data on 802 developers and 196,212 PRs. They report that the target was met in the tenth month, that the added PRs got larger instead of smaller, and that the share of PRs that were reverts declined slightly. The cost appeared in a number without a target: review load per reviewer doubled.

Lines of code have the same problem with a stronger pull, since an agent can produce more of them at almost no cost. In the December 16, 2026 version of a [Harvard working paper](https://fion.ac/jellyfish.pdf) on 655 firms, agent adoption came with an estimated 44.0% more lines of code and 35.7% more pull requests opened, but 13.7% more resolved issues, which the authors call "borderline significant".

Tool telemetry counts volume too. Claude Code can export `claude_code.pull_request.count`, which the [monitoring page](https://code.claude.com/docs/en/monitoring-usage) defines as "Number of pull requests created", along with commits and lines modified. Those help you understand usage and cost, which [Coding Agents in Practice Part 16](/blog/coding-agent-playbook/) covers, but a created PR may never be merged.

## Step 4: defining the two numbers

### Speed: which clock, which changes, which average

Time from opened to merged is easy to collect, but it stops before users see anything. Time to release is closer to what matters and needs a deploy log or tags.

Then choose the average. In home-assistant/core, the median PR by a person merged in 6 hours, and the mean was 72. The median describes the typical change, and the mean is pulled up by the few that sat for weeks. Report the median with a high percentile next to it, such as p90, the time that one change in ten exceeds.

### Quality: four questions a revert rate has to answer

A revert is a change that undoes an earlier one. "Our revert rate is 0.7%" leaves four things open:

1. What is it divided by? Changes merged, changes opened, weeks, or lines.
2. How long do you wait? A change merged yesterday hasn't had time to be reverted.
3. Which month does a revert belong to? The month it happened, or the month of the change it undid.
4. Do repairs count? If fix-forwards don't, say so next to the number.

How you detect reverts matters as much. This article's own template first found one revert in a month of uv's history where the fuller analysis found two. The second was written as "Reverts" followed by a full link instead of a PR number.

### Leading and lagging numbers

A lagging metric confirms what already happened, such as reverts or incidents. A leading one moves earlier and hints at what's coming, such as the wait for a first review. Use leading numbers to steer week by week and lagging ones to decide whether the change was worth keeping. A 30-day revert rate for January can't be final before March.

## Try it

This demo asks how often a reasonable person would reach the opposite conclusion by picking a different reasonable definition. The AI writing agent wrote the scripts and checked the results, with no human review. No Claude Code runs were needed.

### The setup

The data is [Part 2](/blog/sdlc-bottleneck/)'s: pull requests opened from July 1 to October 31, 2026 in eight public repositories that were chosen by a rule fixed in advance, read on December 19. Here every PR in the window counts, not a sample. Every PR gets the same follow-up time, however late it was opened. For speed that means changes merged within 49 days of opening (22,834 across seven repos). For quality it means changes merged within 19 days, so that each has 30 more days in which to be reverted (21,970).

The eighth repository, openai/codex, is left out of the main comparison. After July 10, its merged PRs all came from a bot that opens and merges each one about 15 seconds apart, so its public history doesn't describe a team at work. It comes back below as an example.

Reverts come from three places: GitHub's "Reverts #N" text, commit messages that name the commit they undo, and revert titles that quote the original. "Clear" means that a 95% interval for the difference excludes zero, using a bootstrap for times and volumes and Beta or Gamma draws for rare events.

### Who is fastest?

![Rank chart of seven repositories under eight definitions of speed. uv ranks first by median time to merge with or without bots and by median time to release, third by mean and by 90th percentile, fifth by pull requests per week and second per author. sqlglot ranks third by median time to merge, first by mean, second by time to release, sixth by pull requests per week and last by lines per author. home-assistant core ranks third or fourth on every time-based definition, first by pull requests per week and fourth per author. vscode ranks first by 90th percentile and by the two per-author definitions. Prometheus is last on five of the eight, runtime on two and sqlglot on one.](/diagrams/s03-speed-ranks.svg "Seven repositories ranked from fastest (top) to slowest under eight definitions of speed.")

Four repositories take first place under at least one definition: uv, sqlglot, vscode and home-assistant/core. sqlglot is first by mean time to merge and last by lines changed per author.

Compare repositories two at a time and you get 21 pairs, judged by 28 pairs of definitions. Leaving out ties, the two definitions disagreed about which repo was faster in 161 of 581 cases, or 28%. Noise doesn't explain it: where both differences were clear, 131 of 505 still flipped (26%). For 15 of the 21 pairs, one definition clearly favored one repo and another definition clearly favored the other.

The biggest split was between time and volume. Time to release and merged PRs per week disagreed on 11 of 20 pairs, about what a coin would do.

### Who is safest?

| Repository | Merged PRs | Reverted within 30 days | Per 1,000 (95% CI) | Revert PRs per 1,000 | Reverted or named as a cause, per 1,000 | Files fixed again in 14 days, per 1,000 |
|---|---|---|---|---|---|---|
| prometheus/prometheus | 505 | 0 | 0.0 (0.0-7.5) | 0.0 | 4.0 | 69 |
| tobymao/sqlglot | 596 | 0 | 0.0 (0.0-6.4) | 0.0 | 8.4 | 277 |
| pandas-dev/pandas | 1,287 | 1 | 0.8 (0.1-4.4) | 0.8 | 1.6 | 115 |
| home-assistant/core | 8,450 | 15 | 1.8 (1.1-2.9) | 2.2 | 4.6 | 102 |
| dotnet/runtime | 2,357 | 7 | 3.0 (1.4-6.1) | 4.7 | 9.3 | 223 |
| astral-sh/uv | 1,624 | 11 | 6.8 (3.8-12.1) | 9.2 | 9.2 | 107 |
| microsoft/vscode | 7,151 | 51 | 7.1 (5.4-9.4) | 5.5 | 20.0 | 509 |

The column "named as a cause" adds changes that a later PR blamed for a bug or regression. The last column counts changes whose files were touched again within 14 days by a PR with "fix" in its title. It's a rough signal of rework that also catches ordinary activity, especially in projects with a few large, busy files.

Definitions disagreed here in 107 of 561 cases (19%), but only in 9 of the 170 where both differences were clear (5%). Most of the disagreement on quality was noise from tiny counts. With 505 changes and no reverts, Prometheus's true rate could still be anywhere up to 7.5 per 1,000, higher than vscode's measured 7.1. The choice between a 7-day and a 30-day window, which people argue about, didn't change the order of the repos at all.

sqlglot shows what a revert rate can't see. It had no reverts among these PRs, and more than a quarter of its changes had files fixed again within two weeks. Its maintainers may simply fix forward. A revert rate would call it the joint safest of the seven.

### Did this team get better?

Comparing different projects is something DORA's guide warns against. The comparison most teams want is with themselves, before and after. So the second test compares PRs opened in July and August with those opened in September and October, inside each repo:

![Matrix of seven repositories by sixteen definitions, showing whether the second half of the window was better or worse than the first. For home-assistant core all eight speed definitions are clearly better, while reverts per week and files fixed again are clearly worse. For vscode three volume definitions are clearly better and two time definitions clearly worse. Prometheus is clearly better with bots included and by the three volume definitions, and worse but not clearly on four other time definitions. Most quality cells are not clear, or show no change in Prometheus and sqlglot.](/diagrams/s03-before-after.svg "September and October against July and August, under each definition. Filled: the 95% interval excludes zero.")

Only home-assistant/core gave the same answer under all eight speed definitions: faster. In the other six, at least one definition said better and another said worse. In vscode, merged PRs per author clearly rose while the mean time to merge clearly got longer, so "we sped up" and "we slowed down" are both defensible there.

Of 56 quality comparisons, 5 were clear. Four months of history from these projects couldn't tell, under most definitions, whether changes had become safer. [Part 15](/blog/ai-sdlc-rollout/) works out how many PRs a team needs before a change in revert rate becomes visible.

home-assistant/core also shows why volume belongs next to quality. Its reverts per week clearly rose, from 0.3 to 1.4. Its reverts per 1,000 changes went from 1.0 to 2.2, which wasn't clear, partly because it merged nearly twice as many changes per week.

### What a mirror does to a ranking

Add codex to the list with bots counted, and it becomes the fastest of the eight by far, with a median time to merge of about one minute (the bot's own PRs take 15 seconds; PRs by people in early July took hours). Count only PRs by people and it ranks fifth. With codex included, speed verdicts flipped 34% of the time.

### What this does and does not show

The percentages depend on the definitions and repositories chosen, and the comparisons overlap, so they carry no error bars. Different projects make flips more likely than two similar teams would. Public history doesn't say which changes an agent wrote, so nothing here measures agents. Detecting reverts from text misses some: in vscode, 15 of the 54 merged revert PRs couldn't be matched to a change opened in the window.

## When to use it and when not

Use one speed number and one quality number when:

- You're about to change something, such as review rules or a new agent, and will want to know whether it helped.
- The same team or service can be compared with itself over time.
- You merge enough changes for the numbers to settle. At a few reverts per 1,000, the quality number needs thousands of changes.

Hold back when:

- Someone wants to rank teams or people. Here, four of seven repos came first under one definition or another.
- You merge fewer than about 100 changes a month. Keep the speed number, and for quality read every revert and incident instead of computing a rate.
- The number would become a bonus target. Expect it to move, and expect to learn less from it.

[The statistics of evals](/blog/eval-statistics/) covers the error bars and paired comparisons used here in more depth.

## Setup checklist

1. Pick one speed number and one quality number, and write both into `metrics.yaml`.
2. Compute them for the last three months before you change anything.
3. Compute each one a second way, with bots included, or with the mean instead of the median. If the story changes, find out why before you report it.
4. Set a target such as "median opened-to-merged falls by a quarter in 60 days, with no rise in reverts".
5. Read the quality number only after its window has closed.
6. Change the definitions only through a pull request, and recompute the old periods when you do.

The definitions file:

```yaml
# metrics.yaml: one speed number, one quality number, every choice written down.
# Change a definition only in a pull request, and recompute the old periods when you do.
repo: astral-sh/uv
period: {start: 2026-09-01, end: 2026-09-30}   # merge dates, UTC, both included
population:
  base_branch: main
  exclude_bot_authors: true                    # agent PRs opened under a person's account still count
speed:
  name: hours from opened to merged
  statistic: median                            # p90 is always printed next to it
quality:
  name: share of merged PRs later reverted
  denominator: merged PRs in the population    # not "PRs opened", not "reverts this month"
  revert_window_days: 30                       # wait this long after `end` before you read the number
  counts_as_revert: a merged PR whose body says "Reverts #N" or "Reverts <PR link>"
  not_counted: fixes that repair the change instead of undoing it; direct pushes
```

The script that computes it, `delivery_metrics.py`, uses the [GitHub CLI](https://cli.github.com/) with your own login and only reads. It needs Python 3.11 or later and PyYAML. It acts on `repo`, `period`, `population` and `revert_window_days`; the other fields record choices built into the code:

```python
"""Compute the two numbers defined in metrics.yaml. Usage: python3 delivery_metrics.py metrics.yaml"""
import json, re, statistics, subprocess, sys
from datetime import datetime, timedelta
import yaml

cfg = yaml.safe_load(open(sys.argv[1])); repo, pop = cfg["repo"], cfg["population"]
start, end = cfg["period"]["start"], cfg["period"]["end"]
window = timedelta(days=cfg["quality"]["revert_window_days"])
QUERY = """query($q:String!,$after:String){search(query:$q,type:ISSUE,first:100,after:$after){
  pageInfo{hasNextPage endCursor} nodes{... on PullRequest{number body createdAt mergedAt author{__typename}}}}}"""
when = datetime.fromisoformat
everything, day = [], start
while day <= end + window:                     # one day at a time: GitHub search stops at 1,000 results
    after = []
    while after is not None:
        q = f"q=repo:{repo} is:pr is:merged base:{pop['base_branch']} merged:{day}"
        out = subprocess.run(["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", q, *after], capture_output=True, text=True, check=True).stdout
        page = json.loads(out)["data"]["search"]; everything += page["nodes"]
        after = ["-f", "after=" + page["pageInfo"]["endCursor"]] if page["pageInfo"]["hasNextPage"] else None
    day += timedelta(days=1)
is_bot = lambda p: bool(p["author"]) and p["author"]["__typename"] == "Bot"
mine = {p["number"]: p for p in everything if when(p["mergedAt"]).date() <= end and not (pop["exclude_bot_authors"] and is_bot(p))}
pattern = rf"^\s*reverts (?:(?:{re.escape(repo)})?#|https://github\.com/{re.escape(repo)}/pull/)(\d+)"
reverted = {int(n) for p in everything for n in re.findall(pattern, p["body"] or "", re.I | re.M)
            if int(n) in mine and timedelta(0) <= when(p["mergedAt"]) - when(mine[int(n)]["mergedAt"]) <= window}
hours = [(when(p["mergedAt"]) - when(p["createdAt"])).total_seconds() / 3600 for p in mine.values()]
print(f"{repo}, merged {start} to {end}: {len(mine)} PRs")
print(f"speed:   median {statistics.median(hours):.1f} h from opened to merged (p90 {statistics.quantiles(hours, n=10)[8]:.1f} h)")
print(f"quality: {len(reverted)} reverted within {window.days} days = {1000 * len(reverted) / len(mine):.1f} per 1,000 merged")
```

With the file above, on December 19, 2026, it printed:

```text
astral-sh/uv, merged 2026-09-01 to 2026-09-30: 245 PRs
speed:   median 2.6 h from opened to merged (p90 121.1 h)
quality: 2 reverted within 30 days = 8.2 per 1,000 merged
```

The collection and ranking scripts belong to the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc).

### For a team of three to five

Keep the speed number and drop the revert rate, because you won't have enough changes for it to mean anything. Keep a list of every revert, hotfix and incident with one line on the cause, and read it together once a month. Skip dashboards and write both months' numbers in the team notes.

## In the real world

- Anthropic's article suggests one target with both halves in it: cut "median days from ticket to deploy" from 20 to 15 in 30 days with no increase in regression rate, which it defines as reverted PRs divided by total merged PRs. That definition doesn't name a window, so add one.
- Intercom explains its denominator in [its own post](https://ideas.fin.ai/p/2x-nine-months-later): it divides by all of R&D, "everyone from IC engineers to VP of product design", because that is the full cost. The same post says its top 5% of contributors produce six times the median PR throughput, a spread that an average hides.
- DORA's [2025 report](https://dora.dev/research/2025/dora-report/) associates AI adoption with higher throughput and with higher instability, from a survey of nearly 5,000 people. A team that tracks only throughput would see half of that.
- DORA's article on [choosing measurement frameworks](https://dora.dev/insights/measurement-frameworks/) advises starting from the decision you want to make, and says "you shouldn't expect to measure everything".

## Common misconceptions

- **"DORA has four keys."** It has had five metrics since 2024. Mean time to recover became failed deployment recovery time, and deployment rework rate was added.
- **"More merged PRs means we're delivering more."** It means more PRs were merged. In this data, PRs per week and time to release ranked pairs of repos in opposite orders about half the time.
- **"Our revert rate is zero, so quality is fine."** Two of the seven repos had no reverts. One of them had files fixed again after more than a quarter of its changes.
- **"The window is what matters in a revert rate."** Moving from 7 to 30 days didn't reorder the repos. Counting repairs did.
- **"A clear statistical result settles it."** 26% of clear-against-clear speed comparisons still flipped, because the two definitions measure different things. The interval accounts for noise, and choosing the question is still up to you.

## Key takeaways

- Pick one speed number and one quality number, and write down the endpoints, the population, the average and the window before you look.
- Report a median with a high percentile beside it.
- Decide what to do about bots first. In two of the seven repos, including them turned an unclear slowdown into a clear speedup.
- Reverts are rare. Below a few thousand changes, a revert rate mostly shows noise, so read the incidents themselves.
- Compare a team with its own past, and compute the number a second way before you report it.

## What's next

You can now find the bottleneck and tell whether a fix worked. The next parts go stage by stage, starting at the beginning. [Part 4](/blog/intent-md/) covers capturing intent: what to ask a requester before an agent writes anything, and how many hidden constraints an interview brings out that a one-line request misses.

## Further reading

- [DORA's software delivery performance metrics](https://dora.dev/guides/dora-metrics/): the five definitions and the common pitfalls, in DORA's own words.
- [A history of DORA's software delivery metrics](https://dora.dev/insights/dora-metrics-history/): what changed each year, and why.
- [Choosing measurement frameworks to fit your organizational goals (DORA, 2025)](https://dora.dev/insights/measurement-frameworks/): how SPACE, DevEx and DORA's metrics fit different questions.
- [Monitoring (Claude Code docs)](https://code.claude.com/docs/en/monitoring-usage): the metrics and events Claude Code can export.
- [Closing the loop on metrics, in The AI-native SDLC playbook (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/closing-the-loop-on-metrics): the matching course lesson, on control bands and acting on a metric.
- [Our PRs doubled every 45 days. Here's how code review kept up (Anthropic, 2026)](https://claude.dev/blog/our-prs-doubled-every-45-days/): a revert rate used as a guardrail, with its definition stated.
- [AI Writes Faster Than Humans Can Review (He et al., 2026)](https://arxiv.org/abs/2607.01904): what happened when one company made PR throughput the goal.
