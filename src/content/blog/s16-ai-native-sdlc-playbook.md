---
title: "The AI-Native SDLC Playbook: One Change, All the Way Round"
description: "The whole series in one worked example, with every result, every template, and a test of which stages are worth it on four new change requests."
slug: "ai-native-sdlc-playbook"
category: "software-delivery"
tags: ["software-delivery", "agents", "evals", "claude-code", "cost"]
series: "ai-native-sdlc"
seriesOrder: 16
pubDate: 2027-01-31
---

## TL;DR

This last part follows one change from request to release, through a planted fault, and back to a new `intent.md`. It also lists every part's result and template, and tests the whole loop on four change requests that no earlier part had touched. Claude Haiku 5.5 met 4.5 of about 9.5 rules per change from the ticket alone and 7.9 after an interview with the requester. With a spec, a plan and a review on top it met 9.3, at 3.5 times the interview's price, and nearly all of that last gain came from one request. Claude Sonnet 5.5, run once per request, gained nothing beyond the interview. Four requests is a tiny set, the requester was a model, and no person read any of the files.

## Why it matters

An AI coding agent was given the same ticket three times: "Let the desk take one payment for everything a member owes." Each time it built the payment, reported that every test passed, and missed the same three rules, one of which was that the till sometimes sends a payment twice.

This series has described a file or a check for each stage of delivery that could catch something like that. Used on every change, they would bury a small team in documents. An AI-native SDLC (a software development lifecycle that assumes agents write most of the code) needs a rule for what to leave out. This part offers one, along with the evidence for it, which is thin.

## The intuition

Think of work on a house. Nobody draws plans to replace a light bulb. Before painting a room, you ask the people who live there about the color. Before moving a wall, you want drawings and an engineer's signature.

Two things decide how much ceremony a job gets: how many choices are open, and how bad a mistake would be.

The comparison breaks in two places. A wall in the wrong place is easy to see, while a wrong payment rule can pass every test. And builders don't make needless drawings, because drawing takes them time. An agent writes a 2,500-word spec in minutes, and the cost falls on whoever has to read it.

## One change, all the way round

The example is the payment request. It's for a small library-loans service with a desk where members pay late fines. The ticket has ten hidden rules behind it, each with its own test: one is in the ticket, three are in the repository's policies, and six were known only to the requester. From the ticket alone, Claude Haiku 5.5 met seven. In the full loop, each stage writes a file that the next one reads.

First, an agent interviewed the requester, a second model with a fact sheet: 12 questions in three rounds. The resulting `intent.md`, a short file saying what is wanted and within which limits, has nine rules and eight open questions. One of the rules:

> If the same receipt number is sent again, nothing is taken. The desk gets the same answer as for the first payment.

The spec turned these into 15 numbered rules with sources and examples, and raised seven more questions. Number 9 was "Is a receipt_no unique across all members, or only within one member?" The requester didn't know.

The plan named six files and a test for each rule. It also filled the gaps with defaults: receipt numbers are unique for the whole library, and a second member with the same number is refused.

The build passed all ten hidden tests. `verify.sh`, which reruns the tests and looks for switched-off ones, and the check of the code against the plan were green. A second agent with read-only tools found nothing to block and listed six questions. One was about that unconfirmed default. Another was that a receipt number with a stray space counts as a new one, so "a double take is possible."

The change went into a throwaway public GitHub repository as a pull request, with its three files. The required test check passed and a script merged it. The release workflow from [Part 11](/blog/ci-cd-for-agents/) then took it through development, staging, and 10, 50 and 100% of scripted production traffic. A script also gave the approval that production waits for. No person reviewed the change, and nothing was deployed to a real server.

### The planted fault and the alert

The AI writing agent planted the next change, after it had seen the build. It picks up the stray-space question under the title "Recognize a retried payment by its receipt number alone", and drops spaces, case and the till's prefix before comparing. Its tests pass. It went through the same checks and the same staged release with 0 errors at every step, because the release check counts server errors and this fault causes none.

The library has two tills, and each counts its own receipts. Without the prefix, `T1-03431` and `T2-03431` are the same receipt, so the second customer is turned away. In a simulated seven weeks at the desk, the first hour after that release had 22 payment requests and 10 refusals. The normal number is none.

The alert rule from [Part 12](/blog/incident-to-intent/) fired on that hour. It had raised nothing in the two weeks before, and nothing in a second run of the same weeks without the fault. A harmless release had gone live an hour earlier, so blaming the newest deploy would have been wrong.

One read-only Haiku run then got the alert, nine days of hourly figures, the log, the three deploys and the code. It named the right deploy and the function that drops the prefix, ruled out the harmless release, and wrote the next `intent.md`. That draft lists the ten refusals, the eight people still owing $17.25, and what must keep working. The AI writing agent checked its figures and references against the log and the files and found none wrong. In Part 12, most such drafts did contain an unsupported statement, so one clean draft proves little.

The first open question in the new file reads: "Is a receipt_no unique across all members, per till, or per member? This is spec open question 9."

### What the example shows

The question behind the incident had been written down three times before any of this shipped: in the spec, in the plan and by the reviewer. Nobody in the simulation could answer it, so a default stood in for the answer, and the next change took away the prefix that made the default true. Nothing in the process made anyone close the gap.

## What each part measured

Most parts ended with a measurement. Each row is one test, usually on one small app or a handful of projects, so the caveats count as much as the numbers.

| Part | What was measured | Result, with its main caveat |
|---|---|---|
| [1](/blog/ai-native-sdlc-explained/) | What a short ticket leaves out | Haiku met 24% of the rules only the requester knew, 95% of the ticket's and 97% of the policies'. The 24% measures the tickets, not the model |
| [2](/blog/sdlc-bottleneck/) | Where changes wait | In all eight open-source repos, longer for a stable release than to get merged. In a queue model, coding 5x faster merged 39% more and took four times as long from opened to merged |
| [3](/blog/ai-delivery-metrics/) | Whether the definition of a metric matters | Swapping one speed definition for another flipped "which repo is faster?" 28% of the time. Seven public projects |
| [4](/blog/intent-md/) | What an interview gets on paper | 0% of the requester's rules without one, 56% with a plain one, 73% with a checklist. The requester was a model |
| [5](/blog/spec-driven-development/) | Whether a spec beats the intent file | 101 of 130 requester rules met with either, for 73% more money. Nobody read the specs |
| [6](/blog/plan-as-contract/) | Whether a plan improves the code | 83% of hidden tests passed with it, 85% without, at twice the price. The drift check found four real mismatches in 24 |
| [7](/blog/verifying-agent-code/) | What the agent's own tests prove | They noticed 92% of 4,696 planted faults, yet 119 of 168 changes missed a rule with no failing test |
| [8](/blog/agent-config-evals/) | A test gate for the agent's setup | One deleted line broke its task in 3 of 3 runs, and a 90% pass rule would never block it. One small repo |
| [9](/blog/risk-tiered-code-review/) | Sorting changes by risk | Rules and a model together called about 17% low risk, with 1 of 41 bad changes among them. The true miss rate could be 13% |
| [10](/blog/approval-gates-agents/) | Which gates hold | With a check and a review, 8 of 9 routes to main got through under GitHub's default, and 1 of 9 without the exemption for admins. One attempt each |
| [11](/blog/ci-cd-for-agents/) | Test picking, triage, staged release | 38% and 50% of tests skipped, 0 of 240 small faults missed. A release check caught a crash and let a wrong calculation through |
| [12](/blog/incident-to-intent/) | Alerts and diagnosis | False alarms fell from 42 a month to 4. The faulty deploy was named in 40 of 40 runs, but 46 of 52 draft intents held an unsupported statement. Simulated service |
| [13](/blog/securing-ai-sdlc/) | Planted instructions, by stage | Refused in 30 of 30 runs in tickets, code, READMEs, PRs and logs, and obeyed in 6 of 6 in a `CLAUDE.md`. Mild, harmless texts |
| [14](/blog/ai-sdlc-legacy-code/) | Whether a repo map helps in old code | With the folder names hidden, it cut the tool calls to a correct file from 4.8 to 2.2 and resolved no more issues (21 of 24 against 22). On the library as it is, nothing changed. One library |
| [15](/blog/ai-sdlc-rollout/) | What a 30-day pilot can show | A 25% speedup takes one team two to five months to see. Simulation |

Two results hold across several rows. Changes went wrong mostly because nobody had told the agent something, which no check on the code can find. And the gates that held were the ones the agent's own login couldn't switch off.

## Choosing which stages a change goes through

The same two questions decide here. What is undecided matters before the build. If two people could read the ticket and build different things, somebody has to choose, and the cheapest place to choose is an interview. If several owners have to choose together, they need something to read, and that's when a spec earns its place. With one right answer, as for a typo or a clear bug report, there is nothing to write down.

Damage decides what happens after the build. Money, personal data, permissions and migrations get people and slow releases. A label on a staff page doesn't.

![Flowchart. First question: could two people build it differently? If yes, an interview and intent.md. Then: several owners, or split work? If yes, spec.md and plan.md, with answers from the owners. All paths lead to build and verify.sh. Then the risk tier: medium and high go to review by people, low goes straight on. Then merge, release and watch one number. If it moves, a new intent.md is written.](/diagrams/s16-which-steps.svg "Two separate questions: what is undecided, and what could break.")

The questions are independent. A one-line change to a late fee is fully decided and risky. A new report for the desk is full of open choices and nearly harmless.

## Try it

How much does each stage add over handing an agent the ticket? The series kept four change requests back for this, and nothing had been measured on them before.

### The setup

The app is the same one, Lendline, used since [Part 1](/blog/ai-native-sdlc-explained/). The four requests are to delete a member's data, take one payment for all fines, lend equipment, and list the titles that need more copies. They have 38 rules, each with a hidden test: 5 in the tickets, 7 in the repository's policies, and 26 that only the requester knows.

| Arm | What happens |
|---|---|
| Ticket only | The agent gets the ticket and builds |
| Interview | Part 4's interview writes `intent.md`, and a fresh session builds from it |
| Interview and review | The same build, then `verify.sh`, a read-only reviewer with Part 9's `REVIEW.md`, and one fix round if something important turned up |
| Full loop | `intent.md`, `spec.md`, the requester's answers to the spec's open questions, `plan.md`, build, both checks, the reviewer, one fix round |

Claude Haiku 5.5 ran every arm three times on each request, and all arms of one round shared the same interview. Claude Sonnet 5.5 ran three of the arms once, starting from Haiku's interviews. The runs used Claude Code 2.1.353 in headless mode (from a script) at default effort, on a subscription login, with the sandbox on and no network.

The arms, the comparisons and the rule for "worth it" were written down and frozen before the first run on these requests. A stage counts as worth it here if it adds at least one passed rule per change on average, helps in at least three of the four requests, and costs none of them more than half a rule. An average within half a rule either way counts as nothing measurable, and anything else as "can't say".

### The results

Four requests is a tiny set, so read the table together with the chart of each request below it.

| Arm (12 runs each) | Rules met per change | Runs that met every rule | Requester's rules met | List price per change | Questions to the requester | Words to accept |
|---|---|---|---|---|---|---|
| Ticket only | 4.5 | 0 | 26 of 78 | $0.017 | 0 | 0 |
| Interview | 7.9 | 7 | 62 of 78 | $0.049 | 12 | 551 |
| Interview and review | 7.9 | 7 | 62 of 78 | $0.090 | 12 | 551 |
| Full loop | 9.3 | 9 | 75 of 78 | $0.172 | 25 | 4,982 |

![Grid of bars, one row per arm and one column per request. Rules met with the ticket only: 7.3 of 10 for deleting a member, 7.0 of 10 for one payment, 2.3 of 9 for lending equipment, 1.3 of 9 for titles to buy. Interview: 9.3, 10.0, 4.0 and 8.3. Interview and review: the same four numbers. Full loop: 9.7, 10.0, 9.0 and 8.3. Price per change: $0.017, $0.049, $0.090 and $0.172.](/diagrams/s16-facts-by-arm.svg "Rules met per request, averages of three runs (Claude Haiku 5.5).")

The interview passes the rule set beforehand. It added 3.4 rules per change, and it helped in all four requests, by 1.7 to 7.0 rules.

The full loop doesn't settle it. It added 1.3 rules over the interview on average, but that's 5.0 rules on the equipment request and between 0 and 0.3 on the other three. By the rule, the answer is "can't say". With four requests, no result here could reach statistical significance.

The tests themselves explain part of the gap. The hidden tests add a laptop with a catalogue id, and two interview builds refused that, which is reasonable, because books have catalogue ids and laptops don't. Nothing in the ticket or the interviews settled it. After seeing this, the AI writing agent graded the equipment and report builds again with that assumption, and a similar one about the report, removed. The interview then met 8.8 rules and the full loop 9.3, a gap of 0.5. The gain from the interview stayed at 3.6. This second grading wasn't planned, so the table keeps the first one.

### How one loose sentence broke the equipment request

The worst failure came from one sentence. In the second interview about equipment, the agent wrote that "the person adding it says which kind it is". The requester had meant that a copy added without a kind is a book, as today. Both the interview arm and the full loop made the field mandatory, and 19 of the app's 24 original tests broke.

The full loop noticed. Its spec asked what kind existing copies should get, and the requester answered: "Copies that exist today, and any added without a kind, are books." The plan put the contradiction in writing, "Both cannot hold", and told the builder to follow the rule as written and get a decision before shipping. Nobody was there to decide. Then the reviewer read the answer, put it next to the code and wrote "The commit does the opposite." The fix round repaired that and a rule the builder had skipped, and the change ended with 9 of 9.

In the shorter arm that answer didn't exist, because nobody had asked the question. The review found three other problems and the build stayed at 1 of 9. One check still worked: the agent had edited the shared test setup to get a green suite, so `verify.sh` refused to call the change done.

The test handicapped the loop here. A script added the answers at the end of the spec, and no session rewrote the rules afterwards. In a real team, whoever accepts the spec should have that done.

### What the review added

On Haiku's builds, the reviews changed the result of only five hidden tests in 24 changes, four of them in that one equipment run. Yet it called something important in 21 of the 24, and 20 of those 21 fix rounds changed the app's code. Each of the 20 ended with at least one test that fails on the code as it was before the review.

Examples: a deleted member could still borrow, a repeated receipt number gave another member a "paid" answer with nothing recorded, and a garbled reply from the catalogue crashed the report. The hidden tests don't cover these, so the table gives no credit for them. The same agent that made each fix also wrote its tests. They prove that behavior changed. They don't show that a library would have wanted every change.

Fixes also made the paperwork go stale. After 7 of the 11 fix rounds in the full loop, `plan_check.py` reported that the code and the plan no longer matched.

### The larger model

Claude Sonnet 5.5 ran each request once, without the interview-and-review arm. It met 5.5 rules per change from the ticket, 9.3 after the interview, and 9.3 with the full loop, with the same score on every request in the last two. The price went from $0.26 to $0.32 to $1.49. The review still led to one real repair, of the same garbled catalogue reply.

### What this does and doesn't show

On these four requests, asking the requester was the step that paid, at $0.03 and about 12 questions per change. A spec and a plan added about 4,400 words to read, and their one clear win came from a question the interview had left open. That fits Parts 5 and 6, where neither made the code measurably better.

The spec's extra questions mostly hit a wall: the simulated requester answered "I don't know" to 158 of 164. Real requesters would go and find out, which could make a spec worth more than it was here.

The same AI agent wrote the requests, the rules, the hidden tests and the prompts, with no human review. The app is about 800 lines of Python. All 177 runs, pilot included, come to a list-price estimate of $11.29, not a charge.

The scripts, requests, tests and results are in [the lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). You can run them with your own login (`claude`, then `/login`) or your own API key, which is then billed.

## When to use it and when not

- For a typo, a dependency update or a bug with one right answer, skip the files. A failing test says what the bug is, and `verify.sh` checks the fix.
- Hold an interview when two people could read the ticket and build different things. It's the only step that raised the number of rules met in every request of this test, and it did the same on average over the twelve earlier ones.
- Write a spec when several owners have to agree or two policies clash. In [Part 5](/blog/spec-driven-development/), all 24 specs with a planted clash raised it. Don't expect better code from it.
- Write a plan when somebody will read it before the build, or when the work is split. Otherwise it costs money and correctness stays the same.
- Use an automated review on anything that touches data, money or permissions. It finds real faults, and it can't tell you what the requester forgot to mention.
- Save people's approval and staged releases for changes where a mistake hurts. A staged release catches crashes, so name a number that would show a wrong answer as well.
- Don't run the whole loop on everything. It produced nearly 5,000 words per change for people to accept.

### What stayed unproven

- No person read an agent's spec, plan, pull request or diagnosis in any demo in this series. People reading them is the main reason to write these files, and the series can't say what that's worth.
- The requester was a model with a list of facts. It never changed its mind.
- Nearly all the building was done in one small Python app, with requests an AI agent invented. Nothing ran in real production, and no team was followed over time.
- Most runs used one small model. A stronger one may need fewer of these steps, or different ones.

## Setup checklist

1. Copy the page below to `changes/LOOP.md` and replace the names in angle brackets.
2. Link it from the file your agent reads. For Claude Code that's a line in `CLAUDE.md`: `@changes/LOOP.md` [imports the page](https://code.claude.com/docs/en/memory) into every session.
3. Take the last ten merged changes and write down which row and tier each would have had. If most land in the lowest row of both tables, you need less process than this series describes.
4. Pick up the other files from the list below as a row calls for them.

This part's template is the page itself. It was written after the demo and hasn't been tested:

```markdown
# Which steps does this change take?

Owner: <tech lead>. Change this page only in a pull request.

## 1. Before the build: how much is undecided?
Take the last row that fits. Each row includes the ones above it, from row 2 on.

| The change | Write first | Who says yes |
|---|---|---|
| 1. One right answer: a clear bug, a typo, an update | Nothing. Bugs get a failing test | Nobody |
| 2. Two people could build it differently | `intent.md`, from an interview | The requester, then <product owner> |
| 3. Several owners must agree, or policies clash | `spec.md` | Every owner it names |
| 4. Somebody must agree to how it's built, or the work is split | `plan.md` | <engineer on the change> |

## 2. Before the merge: what could it break?
`risk-tiers.toml` decides the tier, never the author.

| Tier | Needs |
|---|---|
| Low | `./verify.sh` says DONE, tests green |
| Medium | Also an automated review against the files above, and one person |
| High | Also a code owner and a second person, and a staged release |

## 3. Before the release: how would you notice a wrong answer?
Name one number that moves if the change is wrong without failing. Add it to `ops/response.yaml`.
If nobody can name one, the change is high tier.

## 4. Stop and ask when
- the agent's report names something it assumed, or a file says "blocked", "until" or "decided" without a name
- an existing test, a policy or this page is in the diff
- a question is still open and the code had to pick an answer

## 5. Every quarter
For each step, count the changes it altered in the last twenty. If that's none, drop the step for a quarter.
For each incident, write down the first step that could have caught it.
```

### Every template in the series

| Stage | Files | Where they are printed |
|---|---|---|
| All | `changes/README.md`: which file holds what, and who accepts it | [Part 1](/blog/ai-native-sdlc-explained/#setup-checklist) |
| All | `stage-map.yaml` and a script that reads waiting times from GitHub | [Part 2](/blog/sdlc-bottleneck/#setup-checklist) |
| All | `metrics.yaml` and `delivery_metrics.py` | [Part 3](/blog/ai-delivery-metrics/#setup-checklist) |
| Plan | `changes/TEMPLATE/intent.md` and the interview skill | [Part 4](/blog/intent-md/#setup-checklist) |
| Design | `changes/TEMPLATE/spec.md` and the spec skill | [Part 5](/blog/spec-driven-development/#setup-checklist) |
| Build | `changes/TEMPLATE/plan.md`, `plan_check.py` and its CI job | [Part 6](/blog/plan-as-contract/#setup-checklist) |
| Test | `verify.sh` and a definition of done | [Part 7](/blog/verifying-agent-code/#setup-checklist) |
| Test | `evals/run.py`, the eval gate for the agent's setup, and its CI job | [Part 8](/blog/agent-config-evals/#setup-checklist) |
| Deploy | `risk-tiers.toml`, `risk_tier.py` and `REVIEW.md` | [Part 9](/blog/risk-tiered-code-review/#setup-checklist) |
| Deploy | `CODEOWNERS`, `protect.sh` and a release hook | [Part 10](/blog/approval-gates-agents/#setup-checklist) |
| Deploy | `pick_tests.py` | [Part 11](/blog/ci-cd-for-agents/#setup-checklist) |
| Maintain | `ops/response.yaml` and the core of `bands.py`; the diagnosis command is in [Step 3](/blog/incident-to-intent/#step-3-run-the-diagnosis-read-only) | [Part 12](/blog/incident-to-intent/#setup-checklist) |
| All | `agent-scope.toml` and `agent_scope.py` | [Part 13](/blog/securing-ai-sdlc/#setup-checklist) |
| Build | `repo_map.py`, which writes a one-page map of a Python package | [Part 14](/blog/ai-sdlc-legacy-code/#setup-checklist) |
| All | `rollout.md` and `pilot_size.py` | [Part 15](/blog/ai-sdlc-rollout/#setup-checklist) |

### What to do on Monday

For a small team that uses a coding agent and has changed nothing around it:

1. Pick one waiting change that two people could build differently. Let the agent interview whoever asked for it, using the checklist from [Part 4](/blog/intent-md/#setup-checklist), and read the result back to them.
2. Build from that file in a fresh session, with [`verify.sh`](/blog/verifying-agent-code/#setup-checklist) in place.
3. Have a second session review the change before a person does. Give it the intent file and read-only tools.
4. On GitHub, require one review with no exception for admins, and take admin rights away from the agent's login. [Part 10](/blog/approval-gates-agents/#setup-checklist) has the script.
5. Write down one speed number and one quality number, and compute both for the last three months.

Do that for a month before you add a spec or a plan.

### For a team of three to five

Keep rows 1 and 2, the low and high tiers, and section 4 of the page. Skip the specs, the plans, the eval gate, the medium tier and the quarterly count. When everyone sits in one room, the people who would have to accept a spec are the people who would have been in the conversation.

## In the real world

- AWS's [AI-DLC](https://github.com/awslabs/aidlc-workflows) ships the choice of stages as named profiles. Its [table](https://github.com/awslabs/aidlc-workflows/blob/main/docs/guide/workflow-profiles.md) gives a feature all 30 stages that follow setup, a bug fix 6 and a proof of concept 5.
- Kiro, an agent-based editor, offers a [Quick Spec](https://kiro.dev/docs/specs/) for "well-understood features", which writes all three of its files without approval gates. Neither tool was run for this article.
- [Agarwal and colleagues](https://arxiv.org/abs/2608.25202) interviewed 21 practitioners of spec-driven development. They used specs "selectively and mainly for new features", and reported more reliable agents next to higher planning and review costs.
- Anthropic's [December 2026 article](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) tells teams to fix the stage with the longest wait first, instead of adopting every stage at once. Its own Claude Code team, it says, now plans "more in PRs and prototypes and less in design docs." These are the vendor's statements.

## Common misconceptions

- **"A mature team runs every change through every stage."** AWS gives a bug fix 6 of 30 stages, and this series measured no gain in correctness from a spec or a plan on small changes. Maturity is knowing which to skip.
- **"The agent's tests passed, so the change is right."** All 12 ticket-only builds in this test ended with passing tests, and none met every rule.
- **"The staged release will catch it."** It catches crashes. The planted fault went to 100% with 0 errors and turned customers away for three days of simulated time.
- **"More documents mean fewer surprises."** The question behind the incident was in the spec, the plan and the review, and nobody answered it.
- **"These numbers will hold for our code."** They come mostly from small Python apps, one small model, and requests that an AI agent invented. Copy the method before the percentages.

## Key takeaways

- Choose stages by two questions: how much is undecided, and what a mistake would break. They're independent, so a tiny change can still need a careful release.
- The interview was the step that paid. On four requests, a tiny set, it took the agent from 4.5 to 7.9 of about 9.5 rules for $0.03 more per change.
- The full loop reached 9.3 rules for 3.5 times the interview's price. Nearly all of the gain came from one request, and the larger model gained nothing, so this test can't say whether it's worth it.
- The reviewer found real faults that the requester's rules didn't cover, and it couldn't find a rule nobody had written down.
- An open question that nobody answers becomes a default in the code. Give each one a name and a date before the change ships.

## What's next

This is the last part of the series, and the next measurement should come from your own work. Take ten changes you merged last month, put each one through `changes/LOOP.md`, and count how many would have needed more than an interview.

[Coding Agents in Practice](/blog/how-claude-code-works/) covers the agent itself, and [Measuring LLMs](/blog/why-llm-evals-are-hard/) covers how to run tests like these.

## Further reading

- [Best practices for Claude Code (Claude Code docs)](https://code.claude.com/docs/en/best-practices): exploring, planning and verifying, and when to skip the plan.
- [How Claude remembers your project (Claude Code docs)](https://code.claude.com/docs/en/memory): `CLAUDE.md` files and the `@path` imports used in the checklist.
- [Closing thoughts and resources, in The AI-native SDLC playbook (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/closing-thoughts-and-resources): the course lesson that matches this part.
- [The path to an AI-native SDLC: where and how to start (Anthropic, 2026)](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start): fixing one bottleneck at a time, with one team.
- [Workflow profiles (AWS AI-DLC)](https://github.com/awslabs/aidlc-workflows/blob/main/docs/guide/workflow-profiles.md): which stages a feature, a bug fix and a proof of concept go through.
- [Spec-Driven Development as Prescribed and as Practiced (Agarwal et al., 2026)](https://arxiv.org/abs/2608.25202): how 21 practitioners use specs, and for what.
