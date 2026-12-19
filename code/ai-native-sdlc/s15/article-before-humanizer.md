---
title: "Rolling Out an AI-Native SDLC: Roles and a 30-Day Pilot"
description: "Who owns what, a week-by-week pilot plan, rules for expand, hold or stop, and a simulation of how little 30 days of pull requests can prove."
slug: "ai-sdlc-rollout"
category: "software-delivery"
tags: ["software-delivery", "agents", "statistics", "code-review"]
series: "ai-native-sdlc"
seriesOrder: 15
pubDate: 2027-01-29
---

## TL;DR

A rollout needs named owners, one pilot team, and rules for expanding, holding or stopping that are written before the pilot starts. This article gives you those, and then simulates pilots to ask what 30 days can prove. With pull request times from seven open-source repositories, a team of eight can see its median time to merge halve within a month. A 25% improvement takes two to five months of that team's changes, and a doubling of reverts from 2% to 4% takes about four and a half. The popular target "25% faster with no increase in reverts" was met by only 28% of simulated pilots that really were 25% faster and no riskier. These are simulations, they treat each change as independent, and real projects move more than that from month to month, so the waiting times are closer to a minimum than a forecast.

## Why it matters

Suppose your pilot works exactly as hoped: changes merge 25% faster, and nothing breaks more often than before. Judged after 30 days against the target "a quarter faster, with no increase in reverts", it fails 72% of the time.

That comes from simulating one team of eight that merges 157 changes in a month and reverts 2% of them. Half the time the measured speedup lands under 25%. Close to half the time, the month happens to contain a slightly higher share of reverts than the three months before. Both have to go right.

The opposite mistake is available too. Let the same team change nothing at all, and 51% to 59% of the simulated pilots look worse than before, either 25% slower or with more reverts.

Most rollout plans put a decision at day 30. People will be told to change how they work because of it, or a useful change will be dropped. This part covers who should make that decision, what they can know by then, and what to do about the rest.

## The intuition

Imagine trying a new route to work for one week. Your old commute took anywhere from 20 to 60 minutes depending on the day. After five mornings you'd know if the new road was closed or took twice as long. You wouldn't know whether it saves five minutes.

You'd probably keep driving it, because a wrong guess costs little and more mornings will settle the question. If someone asked you to move the whole office to the new route, you'd want more than five mornings.

A pilot is that week. It can rule out a disaster, and it can show a very large gain. It can't confirm a modest one.

The analogy breaks in two ways. A route stays the same while you test it, but a team learns, so week four isn't a repeat of week one. And a bad morning costs you half an hour, while a bad change to software costs other people something.

## Step 1: name the owners

Anthropic's article on [where to start](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) lists the roles most organizations need. The first two columns below follow it. The last two are this series' reading of what each person does differently when agents write most of the code.

| Role | Owns | Does more of | Does less of |
|---|---|---|---|
| Executive sponsor | Priorities, and one approach for all teams | Protecting the pilot's time; making the day-30 call | Asking for adoption numbers |
| Product owner | The intent and the spec | Answering questions before the build; accepting written rules | Explaining the same ticket three times |
| Tech lead | The review policy | Deciding which changes need a person (Part 9) | Reading every change line by line |
| Security lead | Limits on what agents can reach | Writing policies agents read, from day one (Part 13) | Reviewing at the end |
| Platform engineer | Gates, shared setup, test speed | Keeping one working configuration for everyone | Fixing laptops one at a time |
| Release manager | Approval to ship (Part 10) | Watching staged releases and rollback | Collecting evidence for a meeting |

One person can hold several of these roles, with one exception. If your rules require that the author of a change can't also approve it, the same limit applies to whoever starts an agent: they shouldn't be the only approver of what it produced.

Two more names belong on the list. Someone must own the shared instructions, skills and settings. Anthropic's guide to [large codebases](https://claude.com/resources/articles/how-claude-code-works-in-large-codebases-best-practices-and-where-to-start) puts the minimum at one person who has the authority to decide on them. And someone outside the pilot team should read the results, because people who worked hard on a pilot want it to succeed.

### Shared standards, and who may change them

Three things should be the same in every team: the format of an intent, the review policy, and the approval gates. Anthropic's article recommends exactly that split, with teams free to choose how they work inside those limits. Put the three in one repository, with an owner for each file, and change them through pull requests.

There is a limit to sharing. Anthropic reports that its first review policy, a single one for its web, desktop, mobile and command-line code, was "either too strict or too loose" ([December 8, 2026](https://claude.dev/blog/our-prs-doubled-every-45-days/)). It now keeps a default policy that projects can override, and every override goes through the same process.

In Claude Code, shared skills and hooks travel as [plugins](/blog/claude-code-plugins/), and rules a developer must not override go in managed settings, covered in [Coding Agents in Practice Part 16](/blog/coding-agent-playbook/).

## Step 2: run the 30 days

### Pick the team

Choose one team that has a real backlog, a product owner with time reserved, tests that run with one command, and a lead who wants to try this. Avoid your most fragile system, and avoid a demo project nobody depends on. A pilot on easy code tells you about easy code.

Then check that the team can start. Agents already help with real work there every week. Telemetry is switched on. Policies are in the repository. Someone has mapped where changes wait ([Part 2](/blog/sdlc-bottleneck/)) and written down the speed and quality definitions ([Part 3](/blog/ai-delivery-metrics/)). If any of these is missing, the first month goes into setup and gets reported as a result.

### Week by week

| Week | Work | Done when |
|---|---|---|
| Before | Compute three months of baseline; fill in `rollout.md` | The sponsor has merged the file |
| 1 | Take one real change from intent to release with everyone in the room | It's in production, and the gaps are written down |
| 2 | Do the team's normal work the new way; run any AI reviewer in shadow mode | Every change links to its intent; nothing is approved by an agent |
| 3 | Fix the stage with the longest wait | One rule, check or limit has changed, and its date is recorded |
| 4 | Change nothing else; collect the numbers and read every revert | The decision is made against the rules in the file |

Shadow mode means the tool gives its verdict and nobody acts on it, so you can compare it with what people decided. Salesforce reports running a 30-day pilot in March 2026 with about 44 teams and more than 200 engineers, skeptics and legacy systems included. Its [own account](https://www.salesforce.com/news/stories/agentic-shift-for-salesforce-engineers/) says the job was to show the tool could be trusted across its real systems, and that the more important question was "Can we absorb this change at speed?"

A month is a good length for that question. You learn which instructions are wrong, which approvals nobody can explain and where people get stuck, and you don't need statistics for any of it.

## Step 3: expand, hold or stop

Write the rule before day 1. Afterwards, every ambiguous number has a friendly explanation.

![Flowchart of the decision. Before day 1, owners, baseline, target and stop line go into rollout.md. From day 1 to day 30 one team works the new way and checks the stop line weekly. At the day-30 review there are three exits: if the stop line was crossed, stop, find the cause and fix it; if under half the hoped-for gain is visible, hold with the same team for 30 more days; if half the gain or more is visible, expand so that three more teams join. At day 60 the same rules apply to all pull requests so far.](/diagrams/s15-decision.svg "The day-30 decision. Expanding buys more evidence, so the same rules are applied again at day 60.")

Three ideas make this rule work better than a plain target:

1. Ask for half the gain. If you hope for 25%, expand when the median is at least 12.5% lower. A real 25% gain will often measure as 18% or 22% in a small sample.
2. Replace "no increase in reverts" with a stop line. This is a count of reverts, set in advance for each number of merged changes, that a healthy team is unlikely to reach.
3. Expand in steps, and keep counting. Three more teams give you five times as many pilot changes by day 60 as you had at day 30, so the second decision rests on much better evidence. Each joining team brings its own three months of baseline.

Some events should stop a pilot without any arithmetic: customer data exposed, an agent acting outside its limits, or a production change nobody approved. List yours in the file.

Hold isn't a polite word for failure. It says the evidence is thin and the harm is small. Give each hold an end date, and stop after the second one unless someone can say what will be different.

## Step 4: take the concerns seriously

### Reviewers

Review changes first, and it can get worse. [He and colleagues](https://arxiv.org/abs/2607.01904) found that review load per reviewer doubled at a company that set out to double its merged pull requests. Anthropic's December post describes two ways its own teams coped badly: some approved each other's changes as a favor, and others held the line and built up weeks of backlog.

Reviewers end up spending less time on style and typos, and more on whether this is the right change and whether the proof is good enough. Reserve hours for it, track the review wait next to the speed number, and treat a rising wait as a reason to hold. People also need time to trust the new rules. Anthropic says engineers kept asking for reviews, and blocking their own changes until they got one, after its policy no longer required them.

### Skills and junior developers

In a [randomized trial](https://arxiv.org/abs/2601.20245) from Anthropic's fellows program, 52 mostly junior developers learned a Python library they hadn't used. Those with an AI assistant scored 15.4% lower on a quiz straight afterwards, with no significant gain in speed. The sample was small, the assistant was a chat sidebar and not a coding agent, and a quiz on the day says nothing certain about the following year. Participants who used the assistant to ask about concepts tended to keep their scores.

Salesforce's engineering head [asks the same question](https://www.salesforce.com/news/stories/how-engineering-became-agentic/) about how junior engineers grow "if AI is absorbing much of the entry-level work", and says "We don't have clear answers yet". Until someone does, some practices are cheap:

- Have the junior developer write the intent and the acceptance examples, and explain the agent's change to a colleague before it merges.
- Rotate them through incident reviews, where reading and debugging can't be skipped.
- Try Claude Code's Learning style, which [per the docs](https://code.claude.com/docs/en/output-styles) "explains its choices and leaves small pieces of code for you to write yourself". It wasn't tested for this article.

### Accountability

An agent can't answer for an outage, so each merged change needs a person who can. Write down who that is before the first incident. A workable default is that whoever started the agent owns the change, and whoever set the rule that let it through owns the rule.

Say plainly what the numbers are for. If merged changes per person show up in performance reviews, you'll get more of them, and Part 3 explains why that tells you little.

## Try it

How much can a pilot show? This demo simulates thousands of them, so that the true effect is known and the verdict can be checked. The AI writing agent wrote the scripts and checked the results, with no human review. It needed no Claude Code runs and no API calls.

### The setup

The raw material is the pull request history from Parts 2 and 3: 20,936 merged changes opened by people from July to October 2026 in seven public repositories, with the hours from opened to merged.

- The team: Part 2's simulated group of eight merged 36.6 changes a week, which is 157 in 30 days.
- The baseline: the three months before the pilot, so three times as many changes.
- A speedup: every merge time in the pilot is multiplied by 0.75, or by 0.5 for a halving.
- Reverts: each change is reverted with a fixed chance. The starting point is 2%. Outright reverts in the seven repos were rarer, at most 0.7%. In vscode, 2.0% were either reverted or named as the cause of a regression.
- "Visible" means an 80% chance that a standard test at the 5% level finds the difference. [Measuring LLMs Part 3](/blog/eval-statistics/) explains that convention, called power. Speed uses a rank-sum test, simulated. The change counts for reverts come from exact binomial arithmetic.

### How many changes before you can see it

![Dot chart on a log scale of pilot pull requests needed for 80% power. Halving the median time to merge needs 61 to 139 across seven repositories, and a 25% fall needs 333 to 793. Reverts going from 2% to 10% need 70, from 2% to 4% need 701, from 2% to 3% need 2,438, and from 0.7% to 1.4% need 2,026. A rework signal going from 10% to 15% needs 439. Dashed lines mark 157 pull requests, one team for 30 days, and 785, four teams in the second month by day 60.](/diagrams/s15-prs-needed.svg "Pilot pull requests needed to see each change, with a baseline three times as large. Blue: speed, one dot per repository. Orange: reverts. Purple: a more common quality signal.")

Only two of these fit inside the month: a halving of the time to merge, and reverts becoming five times as common.

| True change | Pilot PRs needed | For a team of eight |
|---|---|---|
| Median time to merge down 50% | 61 to 139 | under a month |
| Median time to merge down 25% | 333 to 793 | 2 to 5 months |
| Reverts from 2% to 10% | 70 | two weeks |
| Reverts from 2% to 4% | 701 | 4.5 months |
| Reverts from 2% to 3% | 2,438 | 15.5 months |

With a baseline only as long as the pilot, the needs grow: 492 to 1,217 changes on each side for the 25% speedup, 1,115 for 2% to 4%, and 3,798 for 2% to 3%. Old history is free, so use three months of it.

Merge times are so spread out that speed, too, needs patience. At day 30 the team has a 24% to 49% chance of detecting a real 25% gain. The rank-sum test is also the kind option. Comparing the two medians directly needs 452 to 2,256 pilot changes.

### What a month says when you read it plainly

Now apply the usual target, at least 25% faster with a revert share no higher than the baseline, to 40,000 simulated pilots for each repo and each row. Ranges run over the seven repos:

| What is really true | Meets the target at day 30 |
|---|---|
| Nothing changed | 3% to 12% |
| 25% faster, same reverts | 28% |
| 50% faster, same reverts | 47% to 54% |
| 25% faster, reverts doubled | 6% |

A pilot that halved the time to merge still fails about half the time. The quality half of the target is to blame: with 157 changes and no real difference, the revert share comes out higher than the baseline 44% to 45% of the time.

### The stepped rule

The same kind of simulation, with 10,000 pilots per repo and row, for the rule from Step 3, where three more teams join after day 30:

| What is really true | Expand at day 30 | Passes at day 60 | Stop line crossed by day 60 |
|---|---|---|---|
| Nothing changed | 22% to 36% | 4% to 21% | 2% |
| 25% faster, same reverts | 67% to 80% | 81% to 95% | 2% |
| 50% faster, same reverts | 94% to 99% | 98% | 2% |
| 25% faster, reverts doubled | 54% to 65% | 13% to 14% | 84% to 85% |
| 25% faster, five times the reverts | 1% to 2% | 0% | 100% |

The simulation brings in the extra teams in every case, so that the day-60 columns can be compared. The day-30 decision is still weak. It expands a useless change up to a third of the time, and a harmful one more often than not. That's tolerable because the next step is four teams and not four hundred, and by day 60 the harmful case has usually been caught.

### Looking every week

Teams check numbers weekly, and repeated looks at an ordinary test raise false alarms. For a team that merges 37 changes a week with a true revert rate of 2%, a one-sided 5% test repeated each week cried wolf at least once in 12% of 13-week runs and in 20% of one-year runs. The stop line is built for repeated looks, on the [sequential test](https://doi.org/10.1214/aoms/1177731118) that Abraham Wald published in 1945. It raised a false alarm in 2% and 3% of the same runs.

The price is speed. When reverts truly doubled, the line was crossed within 13 weeks in 67% of runs, against 87% for the weekly test. When they rose fivefold, the line caught it within four weeks in 97%.

### Better things to count

A common event settles sooner than a rare one. Part 3's rework signal, files touched again by a fix within 14 days, applied to 10% of home-assistant/core's changes. Seeing a rise from 10% to 15% takes 439 pilot changes, against 2,438 for the same proportional rise in reverts. The catch is that it's a weaker sign of harm.

Old mistakes are another source. Collect past changes that caused incidents and run the new review setup over them. Telling a 60% catch rate from 80% takes 80 past changes for each setup, and no waiting. Part 8 builds such a set.

### What real projects do without a pilot

The simulations shuffle changes as if each were independent. The real history is rougher. Here is how far each repo's median moved from one month to the next:

![Dot chart of month-to-month changes in median time from opened to merged for seven repositories, July to October 2026. vscode stays within 10% each time. dotnet/runtime moves between minus 26% and plus 17%, prometheus between minus 10% and plus 54%. uv goes up 129%, down 14%, then down 62%. sqlglot goes down 68%, up 104%, then down 68%. pandas goes down 66%, up 28%, then up 77%. home-assistant/core goes down 56%, up 105%, then down 72%.](/diagrams/s15-month-moves.svg "Month-to-month change in the median time from opened to merged, for pull requests opened by people. No known pilot took place.")

In 14 of 21 steps the median moved by 25% or more, seven times down and seven times up. Ten of those moves were larger than reshuffling the same changes would produce, so something real shifted: the mix of work, holidays, a release, a new contributor. No amount of extra data from the same month separates that from your pilot.

The textbook cure is a comparison group. It didn't help here. For random groups of eight people in the three largest repos, subtracting the change in the rest of the repo produced more 25% moves in all three, because the comparison group brings noise of its own. The better protection is to ask what else changed that month, and to see whether the gain shows up again when other teams join.

### What this does and doesn't show

- The thresholds depend on how spread out your times are and on your revert rate. Run the script below with your own numbers.
- Simulated changes are independent, and the speedup is the same for every change. Real gains probably help some changes a lot and others not at all.
- The stop line assumes the 2% baseline is known exactly, and that reverts show up at once. In vscode, 96% of the reverts found within 30 days came in the first seven, so the last week is always undercounted.
- A pilot team is usually keen and well supported. Later teams may gain less, and no sample size fixes that.

## When to use it and when not

Use the stepped pilot when the process affects more than one team, when a bad outcome would reach customers, or when someone senior will ask for proof.

Skip the statistics when:

- You merge fewer than about 40 changes a month. Reaching 333 would take most of a year. Read every revert and incident, ask the team, and decide.
- The change is cheap to undo, such as a new instruction file or a faster test command. Try it and keep it if people like it.
- The problem is safety. Nobody needs 701 changes to decide that agents shouldn't hold production credentials.

Wait before starting at all if the team can't run its tests with one command, or if nobody has time reserved to own the pilot. DORA's 2026 report on [return on investment](https://dora.dev/ai/roi/report/) expects a temporary drop in productivity first, so a month that is already overloaded is a poor month to measure.

## Setup checklist

1. Fill in the owners. An empty name is your first task.
2. Compute the baseline from the last three months, using the definitions in `metrics.yaml` from Part 3.
3. Run `pilot_size.py` with your revert share and monthly volume. Copy the stop line into the file.
4. Have the sponsor merge `rollout.md` before day 1.
5. Check the stop line once a week. Look at the speed number on days 30 and 60 only.

The template is `rollout.md`. It was written for this series, and only its numeric rules were tested, in the simulation above. Replace the sample numbers with your own:

```markdown
# Rollout: agents in the delivery process, pilot 1

## Owners
| Role | Name | Hours a week |
|---|---|---|
| Sponsor (makes the day-30 call) | | |
| Product owner | | |
| Tech lead (review policy) | | |
| Security lead | | |
| Platform (shared setup, gates) | | |
| Release manager | | |
| Reads the results, not on the pilot team | | |

## Entry checks (all true before day 1)
- [ ] Build and tests run with one command, in under __ minutes.
- [ ] Policies are in the repo, each with an owner.
- [ ] What agents can read, write and reach is limited and tested.
- [ ] Telemetry arrives somewhere we already look.
- [ ] Three months of baseline are computed and linked here: ____

## The two numbers (definitions: metrics.yaml)
- Speed: median hours from opened to merged. Baseline __ . Hoped for: 25% lower.
- Quality: share of merged PRs reverted within 30 days. Baseline 2%.
- Also watched, no target: wait for first review, incidents, rework.

## Weeks
1. One real change, intent to release, everyone in the room.
2. Normal work the new way. AI reviewers in shadow mode.
3. Fix the longest wait. Record what changed and when.
4. No more changes. Read every revert. Decide.

## Stop at once if
- Customer data is exposed, an agent acts outside its limits, or
  something reaches production without the required approval.
- Reverts among pilot PRs reach the stop line:
  5 in 25 PRs, 6 in 50, 8 in 100, 10 in 200, 19 in 500.

## Day 30 and day 60
- Expand (three more teams): median at least 12.5% lower, no stop.
- Hold (30 more days, at most twice): no stop, smaller gain.
- Stop: a line above was crossed. Write the cause before restarting.
- What else changed this month (holidays, releases, people)? ____

## After the decision
- Moved into the shared setup, with owner: ____
- What the team wants back the way it was: ____
```

The script that sizes the pilot uses only Python's standard library:

```python
"""How many merged PRs before a pilot can answer? Baseline: the three months before it.
Usage: python3 pilot_size.py REVERT_SHARE PILOT_PRS_PER_MONTH [hours.txt]   (hours.txt: hours from opened to merged, one per line)"""
import math, statistics, sys

base, per_month = float(sys.argv[1]), float(sys.argv[2])
Z = statistics.NormalDist().inv_cdf
need, extra = Z(.975) + Z(.8), 1 + 1 / 3          # two-sided 5% test, 80% power; a baseline three times the pilot
show = lambda label, n: print(f"{label:34}{math.ceil(n):7,} pilot PRs = {n / per_month:5.1f} months")
for worse in (1.5, 2, 5):
    p = base * worse; mean = (p + 3 * base) / 4
    n = (Z(.975) * math.sqrt(mean * (1 - mean) * extra) + Z(.8) * math.sqrt(p * (1 - p) + base * (1 - base) / 3)) ** 2 / (p - base) ** 2
    show(f"reverts {base:.1%} -> {p:.1%}", n)
if len(sys.argv) > 3:
    spread = statistics.stdev(math.log(max(float(h), 1 / 60)) for h in open(sys.argv[3]) if h.strip())
    for drop in (.25, .5): show(f"median time {drop:.0%} lower (estimate)", need ** 2 * spread ** 2 * extra / math.log(1 - drop) ** 2)
bad, gain = 2 * base, math.log((1 - base) / (1 - 2 * base))          # stop line: tuned to catch reverts doubling
print("stop when reverts reach:", ", ".join(f"{math.ceil((math.log(20) + n * gain) / (math.log(bad / base) + gain))} in {n} PRs" for n in (25, 50, 100, 200, 500)))
```

`python3 pilot_size.py 0.02 157` prints:

```text
reverts 2.0% -> 3.0%                2,446 pilot PRs =  15.6 months
reverts 2.0% -> 4.0%                  707 pilot PRs =   4.5 months
reverts 2.0% -> 10.0%                  78 pilot PRs =   0.5 months
stop when reverts reach: 5 in 25 PRs, 6 in 50 PRs, 8 in 100 PRs, 10 in 200 PRs, 19 in 500 PRs
```

Its formulas are approximations. For reverts they land within 1% of the exact counts above, except for the fivefold rise (78 against 70). The speed estimate came within a third of the simulated need for all seven repos. The simulations belong to the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc).

### For a team of three to five

You are the pilot team and the whole company, so skip the stop line, the steps and the role table. Keep three things from the file: the list of events that stop everything, one sentence on what you hope will improve, and a date to talk about it. At that meeting, read each revert and ask everyone what they'd undo. With perhaps 60 to 100 changes a month, that conversation will tell you more than the median.

## In the real world

- Stripe made Claude Code available to 1,370 engineers, installed and configured in advance, according to [Anthropic's customer story](https://claude.com/customers/stripe). Producing a signed version that met Stripe's security needs took two to three months. The story says the team "hasn't isolated metrics attributable to any single AI assistant", and that the hardest part was teaching people to supply context.
- [Intercom reports](https://ideas.fin.ai/p/2x-nine-months-later) doubling merged pull requests per R&D employee in nine months. A dedicated team ran the shared platform, and 153 people, 31% of R&D, contributed to its plugins. In the same post, its own code-quality score fell before it recovered, the kind of dip a 30-day pilot could catch at its worst or miss.
- Salesforce's pilot was big enough to measure something. If its 200 engineers merged at this article's simulated rate, which is an assumption, they would produce about 3,900 changes in 30 days. From a 2% baseline three times that size, that gives a 94% chance of seeing reverts reach 3%. Its posts don't give a revert rate.
- DORA's [2025 report](https://dora.dev/research/2025/dora-report/), a survey, names seven capabilities associated with getting more from AI: a clear and communicated AI stance, healthy data ecosystems, internal data that AI can reach, strong version control, small batches, user-centric focus, and quality internal platforms. All seven belong to a team or an organization, and none is a property of the tool.

## Common misconceptions

- **"Thirty days will prove whether it works."** For a team of eight, 30 days can show a halving of merge time or a fivefold rise in reverts. Smaller effects need more changes, which means more teams or more months.
- **"No increase in reverts is a safe guardrail."** With 157 changes it fails a harmless pilot 44% to 45% of the time. It also gives false comfort, because a real doubling often looks fine for weeks.
- **"We saw 25% in month one, so it's real."** Seven public repos moved by that much in two-thirds of their month-to-month steps with no known pilot. Find out what else changed.
- **"If the test isn't significant, the pilot failed."** At this size, a real 25% gain is missed more often than it's found. That's a reason to hold or expand slightly and keep counting.
- **"Once the platform team finishes the setup, teams will follow."** Stripe's story calls education its biggest challenge, and Anthropic's engineers kept requesting reviews they no longer needed. Plan time for people as well as for tools.

## Key takeaways

- Give every role a name before day 1, including an owner for shared standards and a reader who isn't on the pilot team.
- Thirty days can rule out a disaster and show you where people get stuck. Let it do that.
- For one team of eight, seeing a 25% speedup takes two to five months, and seeing reverts double takes four and a half.
- Write a stop line as a count of reverts, check it weekly, and expand when half the hoped-for gain is visible.
- Expand in small steps and keep counting, because the extra teams supply the evidence the first month couldn't.
- Tell people what the numbers are for, and protect time for juniors to read, explain and debug.

## What's next

Every stage now has its files, its checks and an owner. Part 16 puts them together: change requests that no earlier part has touched go through the whole loop, from intent to incident and back, next to the same requests handed to an agent in one line. It counts quality, cost, time, and how many decisions a person had to make.

## Further reading

- [Set up Claude Code for your organization (Claude Code docs)](https://code.claude.com/docs/en/admin-setup): the decisions an administrator makes, in order.
- [Track team usage with analytics (Claude Code docs)](https://code.claude.com/docs/en/analytics): adoption and contribution metrics on Team and Enterprise plans, and how pull requests are attributed.
- [The path to an AI-native SDLC: where and how to start (Anthropic, 2026)](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start): prerequisites, owners, and fixing one bottleneck with one team.
- [Closing thoughts and resources, in The AI-native SDLC playbook (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/closing-thoughts-and-resources): the setup documentation in roughly the order to roll it out.
- [How to transform (DORA)](https://dora.dev/guides/how-to-transform/): setting goals, running team experiments and spreading what works.
- [Clear and communicated AI stance (DORA)](https://dora.dev/capabilities/clear-and-communicated-ai-stance/): what a usable AI policy says, and survey questions to test whether people know it.
- [How AI Impacts Skill Formation (Shen and Tamkin, 2026)](https://arxiv.org/abs/2601.20245): the trial behind the concern about junior developers.
- [AI Writes Faster Than Humans Can Review (He et al., 2026)](https://arxiv.org/abs/2607.01904): what a company-wide target did to throughput and to reviewers.
