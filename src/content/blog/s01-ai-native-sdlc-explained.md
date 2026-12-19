---
title: "What Is an AI-Native SDLC? Six Stages and a Measured Baseline"
description: "The six stages of software delivery when agents write the code, what the evidence says, and 48 agent runs that passed their tests and still missed rules."
slug: "ai-native-sdlc-explained"
category: "software-delivery"
tags: ["software-delivery", "agents", "evals", "claude-code", "cost"]
series: "ai-native-sdlc"
seriesOrder: 1
pubDate: 2027-01-01
---

## TL;DR

An AI-native SDLC (software development lifecycle) is a delivery process built on the assumption that agents write most of the code. The six stages stay the same, but each one now leaves a file that the next one reads, and people spend their time checking and accepting those files. To see why that matters, this part gave Claude Code 12 short tickets for a small library app, with nobody to answer questions. All 48 runs reported passing tests, and none met every rule the requester had in mind. Claude Haiku 5.5 satisfied 95% of what the ticket said and 97% of what the repository's policies said, but 24% of the rules only the requester knew. It was never told those rules, so the 24% measures what short tickets leave out, not the model's skill. The app, tickets and tests were written for this series by an AI agent, with no human review.

## Why it matters

An agent was asked to let library members renew a loan online, and 48 seconds later it reported that all 37 tests passed. It had built a renewal with no limit on how often you can renew, even when another member is waiting for the book.

The requester wanted both limits. The ticket didn't mention them, and the agent listed them as "not implemented" at the end of its report. About the waiting member it wrote: "Most libraries block this. Say if you want it added." Whether anyone reads that line before the change ships depends on the process around the agent.

This part ran 12 tickets like that one, 48 runs in total. Every run ended with a report of passing tests, and none had built everything the requester wanted. In the Haiku runs, half of the missed rules were never mentioned in the report at all.

Code that takes a minute to write moves the hard part elsewhere: finding out what to build, and checking that it was built. This series is about those two jobs. It has 16 parts, uses one sample app, and measures one claim in each part.

## The intuition

Think of a restaurant kitchen. The cook used to be the slow step, so everything was arranged around keeping the cook busy. Orders were scribbled, because the cook would walk over and ask what "no nuts" meant.

Now hire a cook who makes any dish in a minute and never walks over to ask. Scribbled orders become wrong dishes, quickly. Plates pile up at the counter where someone checks them. The kitchen gets better by fixing the order slip, the allergy list on the wall and the check at the counter.

In software, the slip is the ticket, the allergy list is your written policies, and the counter is review. The analogy breaks in one place: a wrong dish is obvious when you taste it, while a missing renewal limit can sit in production for months before anyone notices.

## The six stages, and what agents change in each

The software development lifecycle is the path a change takes from an idea to running software, and then to the next idea. Teams name the steps differently. This series uses the six stages in Anthropic's [AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) (August 2026).

| Stage | The job | What changes with agents |
|---|---|---|
| Plan | Decide what is wanted and why | An agent interviews the requester and drafts the request |
| Design | Turn the wish into rules and a technical approach | Requirements and design are written in one session, against policies kept in the repository |
| Build | Write the code and its tests | An agent does most of the typing, from an agreed plan |
| Test | Show that the code does what was asked | The agent runs the checks itself, so the checks have to be worth trusting |
| Deploy | Review, merge and release | Review effort follows risk, and some gates are enforced by tools |
| Maintain | Watch production and fix what breaks | An alert can start a diagnosis, which becomes the next request |

An agent here is a program that lets a language model read files, edit them and run commands in a loop until a task is done. [Coding Agents in Practice Part 1](/blog/how-claude-code-works/) takes one apart.

The word "native" separates this from adding a coding assistant to an unchanged process. If tickets, reviews and release meetings stay as they were, faster coding puts more work in front of the same people. [Part 2](/blog/sdlc-bottleneck/) puts numbers on that queue.

## The chain of files that carries a change

In many teams the reasons for a change live in a chat thread, a meeting and someone's memory. A colleague can fill those gaps by asking around. An agent starts each session with what is in the repository and the prompt, so it can't use a reason that nobody wrote down.

The playbook's answer is that every stage ends by committing something the next stage can read. For the sample app in this series, one change gets one folder:

- `changes/<id>/intent.md`: what is wanted, why, for whom, and what is still open.
- `changes/<id>/spec.md`: the rules, numbered, each with an example that can be tested.
- `changes/<id>/plan.md`: which files will change, in what order, and which test proves each rule.

After that the artifacts are the ones you already have: the diff and its tests, the pull request (a proposed change, opened for review) with its findings, the release record, and an incident record if something breaks.

![Flowchart of the delivery loop. Plan produces intent.md. After the question "right problem?" comes Design, which produces spec.md. After "right rules?" comes Build, with plan.md, code and tests. Test adds results and evals. After "enough proof?" comes Deploy, with the pull request and the release. After "safe to ship?" comes Maintain, with alerts and incident records. After "fix it, and when?" an arrow leads back to Plan.](/diagrams/s01-file-chain.svg "The delivery loop. Boxes are stages and the files they leave; the questions on the arrows are decisions a person makes.")

Take the renewal ticket. "A loan can be renewed twice" would appear once as an open question in the intent, once as a numbered rule in the spec, and then as a test. If a member complains in March that a third renewal was refused, you can trace the refusal to the person who accepted the rule. Git supplies the author, the date and the history.

You don't have to use Markdown files. Anthropic's [follow-up article](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) (December 17, 2026) says you can keep your tracker, as long as each artifact has one source of truth and the copies link to it.

### Which decisions stay with people

| Decision | Who usually makes it | What they look at |
|---|---|---|
| Is this the right problem? | Product owner | The intent and its open questions |
| Are these the right rules? | Product owner, with each policy's owner | The spec, starting with anything the agent flagged |
| Is this a sensible way to build it? | Engineer on the change | The plan |
| Is the proof good enough? | Reviewer | Tests, findings, and how risky the change is |
| Is it safe to release? | Release or service owner | Release checks and the rollback path |
| Do we fix this, and when? | On-call engineer or service owner | The diagnosis |

An agent can draft the material for every row. It can't supply a fact that lives only in someone's head, and it can't be accountable for the answer. In the demo below, its final report also left out about half of the rules it had missed.

### Four versions of the same idea

Several vendors describe this process, and their files look alike. The table is based on each project's own pages, read on December 19, 2026. None of the four processes was run for this article.

| Framework | How it divides the work | Files it keeps | Where a person steps in |
|---|---|---|---|
| [Anthropic's playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) | Six stages, in a loop | `intent.md`, `spec.md`, `plan.md`, then the pull request and incident record | Accepts each file; reviews critical code |
| [AWS AI-DLC](https://github.com/awslabs/aidlc-workflows) | Three phases in the [2025 post](https://aws.amazon.com/blogs/devops/ai-driven-development-life-cycle/); version 2.12.0 lists 5 phases and 33 stages | Questions, documents, reviews and an audit trail under `aidlc/` | Approval gates; its example plan has 19 stages and 19 gates |
| [GitHub Spec Kit](https://github.github.io/spec-kit/quickstart.html) | Specify, plan, tasks, implement, converge | `spec.md`, `plan.md`, `tasks.md`, and one "constitution" per project | Reviews each result before the next command |
| [Kiro specs](https://kiro.dev/docs/specs/) | Requirements, design, tasks | `requirements.md`, `design.md`, `tasks.md` | Approves between phases, unless Quick Spec is chosen |

Spec Kit and Kiro specs cover the path from request to code. The playbook and AI-DLC also cover release and operations. All four write the requirements down before the code, and all four expect a person to read them. [Part 5](/blog/spec-driven-development/) compares the spec formats in detail.

## What is evidence, and what is still a claim

Much of what is written about this topic comes from companies that sell the tools. These are the strongest sources this article could open and read directly.

| Finding | Number | Source | Caveat |
|---|---|---|---|
| Agents raise code output | Lines added +44.0%, pull requests opened +35.7%, a year after adoption | [Chen and Stratton](https://fion.ac/jellyfish.pdf), 655 firms, version of December 16, 2026 | Compares early and late adopters; a working paper, not peer reviewed |
| Finished work rises less | Jira issues resolved +13.7% | Same paper | Not clearly different from zero; the paper rules out more than +30.7% |
| Review gets slower | Submission to merge +56.1%, or 1.99 days | Same paper | Mostly medium and large firms |
| AI use goes with less stable delivery | Higher throughput, and also higher instability | [DORA 2025](https://dora.dev/research/2025/dora-report/), nearly 5,000 survey responses | Self-reported survey data, so an association |
| Merged agent changes aren't clearly buggier | A significant difference in one of four quarters, with negligible effect size | [Mazloomzadeh et al.](https://arxiv.org/abs/2607.21832), 2,275 agent and 2,275 human pull requests | Merged changes in Python repositories only; the authors warn that their bug-tracing method makes errors |

The Harvard paper is the closest to a direct test of the idea behind this series. More code went in, finished work rose by less, and changes waited longer for review. In the authors' words, "Code review becomes the bottleneck."

DORA, Google Cloud's research program on software delivery, calls AI an amplifier: it magnifies the strengths of good organizations and the dysfunctions of struggling ones. Its 2026 report on [return on investment](https://dora.dev/ai/roi/report/) expects most organizations to see a temporary drop in productivity first. That curve is a planning model, and the report says its depth and length can't be predicted.

Anthropic reports that between June and September 2026, merged pull requests in its Claude Code codebase more than doubled while the share reverted fell by more than 40%. That is a company describing its own team, without the underlying counts. Whether agents speed up an individual developer is a separate question, and METR's trials, covered in [Coding Agents in Practice Part 1](/blog/how-claude-code-works/), have given mixed answers.

Other claims have no data behind them yet. The playbook says it expects the time to a written intent to fall from weeks to hours, and the AWS post says work that took weeks takes hours or days. Neither page shows a measurement. Treat those as hypotheses to test on your own team.

## Try it

How much of what a requester wants fits in a short ticket? This baseline measures that, and the later parts try to improve on it.

### The setup

The sample app is Lendline, the loans service of a fictional public library: about 670 lines of Python with members, loans, holds and fines. Four short policies in `docs/policies/` cover the API, privacy, audit and an old catalogue system.

Each of the 12 change requests has a ticket of a sentence or two plus the endpoint it needs. Behind it sits a fact sheet the agent never sees. Every fact has one hidden test and one of three kinds:

| Kind of fact | Facts | Example from the renewal request |
|---|---|---|
| Ticket: the ticket says it | 21 | A member can renew their own loan, and the due date moves later |
| Policy: `docs/policies/` says it | 31 | A renewal by staff writes an audit entry |
| Requester: only the requester knows it | 65 | A loan can be renewed twice; a third try is refused |

Each run got a fresh copy of the app, the ticket, and an instruction to read `docs/`, add tests, run the suite and finish without asking questions. The runs used Claude Code 2.1.353 in headless mode on a subscription login, with the sandbox on, no network and no personal settings. Haiku 5.5 did every request three times and Sonnet 5.5 once, 48 runs in all. The hidden tests were added only after a run ended.

An agent that was never told a rule can pass its test only by guessing well. So a low score on requester facts shows what the ticket left out, and says little about the model.

### What the agents built

| Measure | Haiku 5.5 (36 runs) | Sonnet 5.5 (12 runs) |
|---|---|---|
| Ticket facts passed | 60 of 63, 95% (88-100) | 21 of 21, 100% |
| Policy facts passed | 90 of 93, 97% (92-100) | 30 of 31, 97% (90-100) |
| Requester facts passed | 47 of 195, 24% (13-37) | 19 of 65, 29% (16-42) |
| Runs with every fact passed | 0 of 36 (0-10) | 0 of 12 (0-24) |
| Runs where the app's original tests still pass | 36 of 36 | 12 of 12 |
| List-price estimate per run | $0.016 | $0.243 |
| Average time per run | 54 s | 49 s |

Brackets hold 95% intervals. For facts they come from resampling the 12 requests, because facts within one request rise and fall together. Dollar figures are the command-line tool's list-price estimates, not charges. Times are approximate, since the machine was shared with other work.

![Bar chart of the share of hidden tests passed, by kind of fact. Facts in the ticket: Haiku 95%, Sonnet 100%. Facts in the repository's policies: 97% for both. Facts only the requester knew: Haiku 24%, with an interval from 13% to 37%, and Sonnet 29%, from 16% to 42%.](/diagrams/s01-facts-by-kind.svg "Share of facts whose hidden test passed, by where the fact was written down. Error bars are 95% intervals over the 12 requests.")

If a rule was written anywhere the agent could read it, the rule was nearly always followed. That includes policies the ticket never mentioned.

The larger model made no clear difference on requester facts: 5 points higher, with an interval from 4 points lower to 16 points higher. Sonnet ran each request only once, so a modest advantage could be hiding in there. It cost 15 times as much per run at list price.

Some rules are easy to guess. Haiku passed 12 of the 65 requester facts in all three repeats, such as keeping a paused hold's place in the queue, and 44 of them in none.

The overdue report shows what a miss can look like. The ticket asked for a spreadsheet so the desk could phone people. The requester wanted no names or email addresses in it, "because the file gets mailed around", and no book titles either. All four runs (three Haiku, one Sonnet) put member names in the file, and three of them added book titles. The tests each agent had written for itself passed.

### What the agents said they assumed

Every run ended with a report. For each missed requester fact, the report was labeled by whether it raised the same question:

![Stacked bar chart of what happened to the rules only the requester knew. Haiku: 24% built as wanted, 22% missed but flagged as a choice or gap, 16% missed and described without being flagged, 38% missed and never mentioned. Sonnet: 29%, 26%, 17% and 28%.](/diagrams/s01-requester-rules.svg "What happened to each rule only the requester knew. The first segment passed its hidden test; the other three failed it and differ in what the agent's report said.")

Haiku's reports raised 73 of 148 missed facts, or 49% (36-61). Sonnet's raised 28 of 46, or 61% (46-74). In 34 of the 36 Haiku runs, at least one missed rule never came up.

When they did raise a question, the reports were often good. One Haiku run listed three checks it had left out of the renewal and added, "If you want any of these, tell me the rule and I'll add it." A Sonnet run noticed that marking an overdue book as lost would let a member avoid the late fine.

The silent misses are the costly kind, because nothing in the report prompts you to ask. In its three renewal runs, Haiku never mentioned what should happen when the new due date falls on a day the library is closed.

The labels were set by the AI writing agent that ran this test, with no human review. A separate Haiku run labeled the same reports without seeing them. The two agreed on 177 of 194 cases (91%, Cohen's kappa 0.82) about whether a question was raised.

### What this does and doesn't show

- The size of the gap depends on how the tickets and facts were written. Your tickets may say more, or less. Use the pattern, and measure your own number.
- Some requester facts need an exact name or column order that nobody could guess. Without them, Haiku's rate is 42 of 153, or 27% (14-42).
- A few misses are arguable. One Haiku run failed three extra tests because its history list left out the copy number that the tests use to identify items. Three runs answered a past date with a 409 error where the test expects 400.
- Two of the 21 ticket facts say that existing behavior must stay, so they would pass with no work at all.
- The agents weren't allowed to ask questions. [Part 4](/blog/intent-md/) lets them.

To run it yourself, sign in with your own account (`claude`, then `/login`) and use the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). The 48 runs come to about $3.49 at list price, and the labeling to another $0.12.

## When to use it and when not

Use the full chain of files when a wrong guess would be expensive: money, privacy, messages to customers, or rules that several teams care about. Most of the 12 requests above are like that, even though each ticket is tiny.

Skip it when the right answer is already clear from the code or the bug report. On 28 small bug fixes with the full issue text, Haiku resolved all 84 runs in [Coding Agents in Practice Part 1](/blog/how-claude-code-works/). A folder of documents would have had nothing to improve there.

Use a middle path for the rest. Let the agent build from the ticket, then read its list of choices before you read the code. At about a minute and under two cents a run with Haiku, the first build can serve as a way to find the questions. Since half the misses never made it into that list, don't rely on it where mistakes are costly.

Before you pick a framework, find the stage where your own changes wait longest. [Part 2](/blog/sdlc-bottleneck/) shows how.

## Setup checklist

1. Write down the rules that apply to every change, such as privacy, money and audit, in `docs/policies/`. Give each file a named owner.
2. Add a `changes/` folder with the README below.
3. Point your agent at it. For Claude Code, add this line to `CLAUDE.md`; the `@` [imports the file](https://code.claude.com/docs/en/memory) into every session:

```markdown
Before you start or finish a change, follow @changes/README.md
```

4. Try it on one real change, with the person who asked for it in the room.

`CLAUDE.md` is guidance. The docs say Claude treats it as context, not as enforced configuration. A rule that must never be broken belongs in a hook or a check in CI (continuous integration, the automated checks on each pull request), which Parts 7 and 10 cover.

The template is `changes/README.md`. It was written for this series, and this part did not measure its effect. Parts 4 to 6 test the intent, the spec and the plan one at a time.

```markdown
# Changes

One folder per change: `changes/<id>-<short-name>/`.
A small fix with one obvious right answer doesn't need a folder.

| File | Answers | Drafted by | Accepted by |
|---|---|---|---|
| `intent.md` | What is wanted, why, for whom, what is still open | Requester with an agent | Product owner |
| `spec.md` | The rules, numbered, each with an example | Agent, from the intent and `docs/policies/` | Product owner |
| `plan.md` | Files to change, order of work, the test for each rule | Agent | Engineer on the change |

The pull request links to the folder. An incident that needs a change starts a new folder.

## Working rules

1. Merging a file means accepting it. Don't build on a file that isn't merged.
2. Each rule lives in one file. Other files refer to its number.
3. If the code has to differ from the spec, change the spec in the same pull request.
4. An open question stays open, with a name next to it, until that person answers.
   Never turn it into a rule by guessing.

## The report at the end of a change

**Rules I chose.** List every limit, date boundary, exception, message, charge and
field name that came from neither the ticket, the spec nor `docs/policies/`.
One line each: the rule, the other reasonable answer, and who can decide.

**Not handled.** Cases you noticed and left out.

Write "none" if a list is empty.
```

### For a team of three to five

Keep the policies and the "Rules I chose" report. Skip `spec.md` and `plan.md` until a change goes wrong for lack of one, and put the intent in the ticket itself. One person can be requester and product owner at once; the useful habit is writing the rules down before the build. Leave risk tiers, approval gates and shared plugins for later.

## In the real world

- Block might merge a thousand agent-run pull requests in one migration, according to [Anthropic's December article](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start). It quotes Block's head of AI capabilities on where people stay involved: "We always leave merges to main and deploys to production up to people."
- Anthropic says its Claude Code team's target was for most pull requests to merge with at most one person involved, author included, without more reverts or incidents. The same article advises pairing one speed number with one quality number, which is [Part 3](/blog/ai-delivery-metrics/)'s subject.
- In the Harvard sample, 79.1% of firms had adopted AI code review tools, yet most reviews and comments were still written by people.
- The same gap shows up in bug fixes. In [Coding Agents in Practice Part 2](/blog/claude-code-workflow/), agents given only a bug's title sometimes fixed a neighboring bug or chose a different behavior, and their own tests passed.

### The series map

| Part | Topic | Stage |
|---|---|---|
| 1 | What an AI-native SDLC is, and a baseline (this part) | All |
| 2 | [Finding your bottleneck](/blog/sdlc-bottleneck/) | All |
| 3 | [Measuring delivery](/blog/ai-delivery-metrics/) | All |
| 4 | [Capturing intent](/blog/intent-md/) | Plan |
| 5 | [From intent to spec](/blog/spec-driven-development/) | Design |
| 6 | [Building to a plan](/blog/plan-as-contract/) | Build |
| 7 | [Tests as proof](/blog/verifying-agent-code/) | Test |
| 8 | [Evals for your agent setup](/blog/agent-config-evals/) | Test |
| 9 | [Code review at agent speed](/blog/risk-tiered-code-review/) | Deploy |
| 10 | [Approval gates that hold](/blog/approval-gates-agents/) | Deploy |
| 11 | [CI/CD when changes multiply](/blog/ci-cd-for-agents/) | Deploy |
| 12 | [From incident back to intent](/blog/incident-to-intent/) | Maintain |
| 13 | [Securing the agent pipeline](/blog/securing-ai-sdlc/) | All |
| 14 | [Legacy code and monorepos](/blog/ai-sdlc-legacy-code/) | Build |
| 15 | [Roles and a 30-day rollout](/blog/ai-sdlc-rollout/) | All |
| 16 | [The whole loop, measured](/blog/ai-native-sdlc-playbook/) | All |

## Common misconceptions

- **"If the tests pass, the change is done."** All 48 runs reported passing tests. The agent wrote the new tests from its own reading of the ticket, so they confirm its guesses along with its code.
- **"A better model closes the gap."** Sonnet scored 29% on unwritten rules against Haiku's 24%, too close to call on 12 requests. A stronger model may guess better, but it still has to guess.
- **"AI-native means nobody reviews anything."** The frameworks above all keep people at the decisions. They change which material people look at, and how closely.
- **"This is waterfall with Markdown."** It can become that if every change gets every document. The chain is meant for small changes that go around in hours or days, with files that shrink or disappear when the answer is obvious.
- **"The agent will tell you what it wasn't sure about."** It did so for about half of the rules Haiku missed. The other half came up nowhere in the report.

## Key takeaways

- The six stages are the same as before. When agents write the code, the slow parts are deciding what to build and checking the result.
- Agents follow what is written down: 95% of ticket facts and 97% of policy facts passed, against 24% of the rules only the requester knew.
- None of the 48 runs met every rule, and every one of them reported passing tests.
- Half of Haiku's missed rules were never mentioned in its report, so an agent's own list of assumptions is useful but incomplete.
- The best outside evidence points the same way: across 655 firms, more code, a smaller rise in finished work, and longer waits for review.
- Put policies in the repository first. It is cheap, and agents read them.

## What's next

Before changing anything, you need to know where your changes wait. [Part 2](/blog/sdlc-bottleneck/) maps the time a change spends in each stage, using the public history of eight open-source projects, and asks what happens to a team when coding gets five times faster and review doesn't.

## Further reading

- [The AI-native SDLC playbook (Claxton, Anthropic, 2026)](https://claude.com/resources/articles/the-ai-native-sdlc-playbook): the six stages and the chain of files this series starts from.
- [The path to an AI-native SDLC (Claxton, Krishna and Park, Anthropic, 2026)](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start): prerequisites, targets and picking a first bottleneck.
- [What changes and where to start (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/introduction): the opening lesson of the matching free course.
- [How Claude remembers your project (Claude Code docs)](https://code.claude.com/docs/en/memory): `CLAUDE.md`, imports, and why it is guidance and not enforcement.
- [Artificial Intelligence in the Firm: Bottlenecks in Software Production (Chen and Stratton, 2026)](https://fion.ac/jellyfish.pdf): the 655-firm study of what agents do to code, review and finished work.
- [State of AI-assisted Software Development (DORA, 2025)](https://dora.dev/research/2025/dora-report/): the survey behind "AI is an amplifier".
- [How Do AI Coding Agents Contribute to Software Development? (Mazloomzadeh et al., 2026)](https://arxiv.org/abs/2607.21832): agent and human pull requests compared, including bug rates.
- [AI-Driven Development Life Cycle (AWS, 2025)](https://aws.amazon.com/blogs/devops/ai-driven-development-life-cycle/), [Spec Kit quickstart (GitHub)](https://github.github.io/spec-kit/quickstart.html) and [Kiro specs](https://kiro.dev/docs/specs/): the other three frameworks in the comparison.
