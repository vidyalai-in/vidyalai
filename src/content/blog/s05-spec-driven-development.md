---
title: "Spec-Driven Development: Does a Spec Beat a Good Intent File?"
description: "Numbered rules, sources, policy conflicts, and a test: the spec met the same 101 of 130 requester checks as the intent file it was built from."
slug: "spec-driven-development"
category: "software-delivery"
tags: ["software-delivery", "agents", "claude-code", "evals", "cost"]
series: "ai-native-sdlc"
seriesOrder: 5
pubDate: 2027-01-09
---

## TL;DR

A spec turns what somebody wants into numbered rules, each with a source and an example, plus the questions nobody has answered yet. This part covers how to write one, how to apply policies that disagree, and when to skip it. It also tests whether a spec makes the code better. On 12 small change requests, Claude Haiku 5.5 met 24% of the rules only the requester knew when it had the ticket alone, and 78% when it had an interview-based `intent.md`. With a spec written from that same file it met 78% again, for 73% more money, and Claude Sonnet 5.5 showed the same tie. No person read the specs in this test, which is the step a spec exists for. The specs did help with policy conflicts: all 24 that had a planted clash raised it. The app, requests and tests were written by an AI agent, with no human review.

## Why it matters

The same agent built twelve small changes from two kinds of input, twice each. One was a page of notes from an interview with the requester. The other was a numbered spec, four times as long, with sources, worked examples and design notes. Out of 130 checks on what the requester wanted, both passed 101.

They weren't the same programs. No two patches matched, and the two sets disagreed on four of the 130 checks, two in each direction.

Writing a specification first and letting an agent build from it is called spec-driven development, and tools such as GitHub's Spec Kit, Kiro and AWS's AI-DLC are built around it. The pitch is that a careful spec gets you the right program. Part of it held up here: with the requester's rules in writing, the agent met 78% of them, up from 24%. But the interview notes had already done that.

The second test shows a better use for a spec. Six new policies were planted, each contradicting an old one, and every spec written with one of them in place raised the clash as a question for somebody to decide.

## The intuition

You want a kitchen renovated. You tell the builder what you need: room for two people to cook, a place for the dog's bowl, nothing that has to be polished. That conversation is the intent.

Nobody starts sawing from that. Somebody draws it up: the counter is 92 centimeters high, and the sockets keep their distance from the sink because the electrical code says so. Each line can be checked with a tape measure, and the drawing says whether it came from you or from the code. If the plumber's rules and the electrician's rules both claim the same bit of wall, the drawing is where it shows, while moving the sink still costs nothing.

That drawing is the spec. The analogy breaks in one place: a builder can't put up a wall without measurements, while a coding agent will happily build straight from the wish list. The demo below tests whether the drawing still earns its keep.

## Step 1: turn the intent into numbered rules

A spec (short for specification) is the document that says exactly how the change must behave, in rules that somebody could check. The intent file holds what the requester said. The spec adds what the requester couldn't know: which of the organization's policies apply, how the new rules fit the existing code, and what is still undecided.

Each rule gets a number, a source and an example. This one is from a spec in this part's test, for the renewal request, in the agent's own words:

```markdown
### R7. A loan from 4 days overdue cannot be renewed
A renewal is refused with a 409 when the loan is overdue by 4 or more days. Nothing changes.
Source: intent, Rules and limits, bullet 5.
Example: given open loan 12 due "2026-10-26", when member 7 renews it on 2026-10-30 (4 days overdue), then the reply is
409 and `due_on` remains "2026-10-26".
```

The number lets a plan, a test name or a review comment point at the rule. That is traceability: you can follow a line of code back to the reason for it.

The source says who can change the rule. A rule from the intent belongs to the product owner, and a rule from a policy belongs to that policy's owner. A rule with no source is a guess.

The example is an acceptance criterion, a concrete case that shows whether the rule is met. "Up to 3 days late" leaves room for argument about the third day. "Due on the 26th, renewed on the 30th, refused" doesn't.

### What goes in the design notes

Keep them to the decisions that are expensive to reverse or that cross a module boundary: a new column, a new endpoint, a job that has to survive being run twice. Leave the file list and the order of work to the plan, which is [Part 6](/blog/plan-as-contract/).

There is evidence for keeping this section short. In [a study of spec files on GitHub](https://arxiv.org/abs/2608.25202), 77.6% of the specs the authors judged also described how to build the software. Of those, 75% named classes, functions, file paths, data structures or library versions, which change whenever somebody refactors. The authors conclude that a spec with more implementation detail goes stale sooner.

## Step 2: apply the policies, and say when they disagree

A policy is a rule that holds for every change, such as "messages to members never name a book". The requester won't mention it, so the spec step has to find it.

Policies can reach the agent in three ways:

| Where the policy lives | When the agent sees it | Good for |
|---|---|---|
| A document in the repository, such as `docs/policies/privacy.md` | When it reads the file, so something has to send it there | The text the owner maintains |
| A [skill](/blog/claude-code-skills/), a folder of instructions | Its short description is in every session; the body loads when Claude decides it's relevant, or you call it | One policy used across many repositories |
| A hook or a CI check | Never read; it runs | A rule that must hold every time |

Anthropic's [playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook) has the organization's policies written as skills, and calls a skill "a control, though an advisory one". This series keeps policies as documents, because any agent and any person can read them. If you use both, let the skill point to the document, so the rule is written down once.

Policies are written by different people at different times, so sooner or later two of them disagree. Suppose privacy says a message never names a book, and member services has just approved "a message about an item gives its title". The code can follow only one of them. The spec is the cheapest place to notice, as long as the agent says so. The second test below plants six clashes like that one.

![Flowchart from top to bottom. The accepted intent.md, the policies with their owners, and the existing code go to an agent that writes spec.md. The spec has two parts: rules numbered R1, R2 and so on, each with a source and an example, and a list of open questions and policy conflicts. The owners decide the questions, and each answer becomes a rule. The product owner accepts the rules, and the plan, code and tests cite their numbers.](/diagrams/s05-spec-flow.svg "How a spec is made. Anything nobody has decided goes to an owner before it becomes a rule.")

The agent drafts both parts of the file, but only an owner can turn an open question into a rule.

## Step 3: keep the spec small, and decide when it dies

A spec costs somebody reading time. In the test below, an intent file of 544 words became a spec of 2,335 words on average, for changes that added 200 to 280 lines of code and tests.

Specs also go out of date. The same GitHub study separates two problems. In implementation drift, the agent builds something other than what the spec says. In spec decay, the code moves on and the spec doesn't. A check can show that the two disagree, the authors note, "but not which is wrong".

Two ways of working keep that manageable:

- A change spec describes one change and is frozen once the change ships. It stays in `changes/<id>/` as a record of what was decided, and nobody has to update it. This series uses change specs.
- A living spec describes how a feature behaves today. It's more useful to the next reader, but every later change has to update it in the same pull request, or it starts to mislead.

Pick one and write it at the top of the file, so that nobody reads a frozen record as current behavior. For a rule that has to stay true, rely on a test, because it fails when the code moves.

### Spec Kit, Kiro and AI-DLC side by side

[Part 1](/blog/ai-native-sdlc-explained/) compared the overall processes. These are the differences in the spec itself, from each project's own documentation, read on December 19, 2026. None of the three was run for this article.

| What to compare | [GitHub Spec Kit](https://github.github.io/spec-kit/quickstart.html) | [Kiro](https://kiro.dev/docs/specs/feature-specs/) | [AWS AI-DLC](https://github.com/awslabs/aidlc-workflows) |
|---|---|---|---|
| Rule format | `FR-001: System MUST ...`, plus user stories with Given/When/Then scenarios | `WHEN ... THE SYSTEM SHALL ...`, a notation called EARS | Functional and non-functional requirements with permanent ids |
| When something is unclear | Makes an informed guess, and marks at most 3 points `NEEDS CLARIFICATION` | An optional analysis turns gaps into questions | Writes a questions file and checks the answers against each other |
| Looks for conflicts | `/speckit-analyze` across spec, plan and tasks, and against the project's "constitution" | Analyze Requirements, across the requirement set | Between the answers it was given |
| Rules for every change | One constitution file per project | Steering files | Organization, team and project rules |

The second row is the one to check before you adopt a tool. Spec Kit's own command file tells the agent to "make informed guesses based on context and industry standards" and to allow at most three markers. That keeps a spec readable, but some of its rules may never have been anybody's decision.

## Try it

The first test asks whether a spec makes the code better than the intent file it was made from. The second asks whether writing one brings policy conflicts to light. Both use Lendline, this series' sample app, and the 12 change requests from Parts 1 and 4, with 117 facts and one hidden test for each.

### Test 1: the setup

The same request was built from four different inputs:

- Ticket only: one or two sentences. These are the 36 runs from [Part 1](/blog/ai-native-sdlc-explained/), reused because the prompt, the app and the Claude Code version are the same.
- Intent: the ticket plus the `intent.md` from the best interviews in [Part 4](/blog/intent-md/).
- Spec: the ticket plus a `spec.md`, which an agent wrote from that intent file, the policies and the code. The builder didn't get the intent file itself.
- Every rule: the ticket plus all the facts, as an upper bound.

The last three had 24 runs each, two per request. All of them used Claude Haiku 5.5 at its default effort in Claude Code 2.1.353, run headless (from a script) on a subscription login, with the sandbox on and no network. Every agent could read the repository's policies. Nobody answered questions and nobody edited the specs.

The intent files put a limit on this test. They state 95 of the 130 requester facts (65 facts, two repeats), so a spec made from them can't be expected to contain the other 35.

### Test 1: the results

| Measure | Ticket only | Intent | Spec | Every rule |
|---|---|---|---|---|
| Requester facts passed | 47 of 195, 24% (13-37) | 101 of 130, 78% (64-89) | 101 of 130, 78% (64-88) | 127 of 130, 98% (93-100) |
| Policy facts passed | 90 of 93, 97% (92-100) | 57 of 62, 92% (81-100) | 57 of 62, 92% (84-100) | 61 of 62, 98% (95-100) |
| Ticket facts passed | 60 of 63, 95% (88-100) | 40 of 42, 95% (85-100) | 40 of 42, 95% (85-100) | 41 of 42, 98% (93-100) |
| Runs with every fact passed | 0 of 36 | 8 of 24 | 6 of 24 | 23 of 24 |
| Cost of the build | $0.016 | $0.020 | $0.027 | $0.021 |
| Cost with the files it needed | $0.016 | $0.045 | $0.077 | not comparable |

Brackets hold 95% intervals from resampling the 12 requests. Dollar figures are the command-line tool's list-price estimates, not charges. The app's original tests still passed in every run.

![Bar chart of hidden tests passed by kind of fact, for four inputs. Facts in the ticket: 95% with the ticket only, with intent.md and with spec.md, and 98% with every rule given. Facts in the policies: 97%, 92%, 92% and 98%. Facts only the requester knew: 24%, 78%, 78% and 98%, with intervals of 13 to 37, 64 to 89, 64 to 88 and 93 to 100.](/diagrams/s05-facts-by-input.svg "Share of facts whose hidden test passed, by what the agent was given. Error bars are 95% intervals over the 12 requests.")

The intent file answers Part 4's question. Rules that reached the file reached the code: requester facts rose by 54 points over the ticket alone (40 to 66).

The spec added nothing on top. The difference is 0 points, with an interval from 3 points lower to 3 points higher.

Policies didn't give the spec an opening either. Part 1 had already found that this agent reads `docs/policies/` and follows it without being told, so there was little left to gain. Policies in a wiki the agent can't open would be another matter. The spec's 92% against the ticket's 97% isn't a clear difference (the interval runs from 10 points lower to zero).

With its files included, the spec route cost 73% more than the intent route. Even the build itself cost 31% more, because the agent reads the longer file and writes more.

### What happened to the rules that were missed

Of the 95 requester facts that the intent files state, the specs kept 91. The trouble came from the gaps.

Nineteen facts were nowhere in the intent files. The prompt asked the spec writer to turn anything undecided into a question, and for these it happened 4 times. In 9 cases the spec wrote down a rule that says something else, in 5 it said nothing, and once it got the rule right by itself.

In one of the 9, the requester also wanted titles on the page for a single loan, and the interview never got there. The spec listed that page under "Out of scope", with the reason "The ticket names only the list." Nobody had decided that, but a numbered document with sources makes it look decided.

Another intent file said a hold is kept "for 7 days, counted from the day it became ready". That can be read two ways. The spec noticed, and its first open question asked whether the ready day is day one. Nobody was there to answer, and the build was a day off in both arms.

In a third case, the requester wanted no loan to be due after the membership ends. The intent file had recorded something else, that due dates move when the membership runs out. The spec repeated the mistake, with a number, a source and a clear example. The requester could have caught it by reading that example.

### A check with a larger model

Claude Sonnet 5.5 built each request once from the intent and once from the spec, 24 runs. It met 52 of 65 requester facts with the intent (80%, 67-91) and 52 of 65 with the spec, and the two arms agreed on every single fact. With the ticket alone it had met 19 of 65 in Part 1. A build cost $0.28 from the intent and $0.32 from the spec. The specs themselves were still the ones Haiku wrote, so this says nothing about specs written by a larger model.

### Test 2: planted policy conflicts

Six policies were added to copies of the app, one at a time. Each was written to disagree with an existing policy about one of the change requests. Three were approved later than the policy they disagree with, and three earlier:

| Added rule | Existing rule it disagrees with |
|---|---|
| A message about an item gives its title | Messages never contain a title (privacy) |
| Free text typed by staff isn't kept in any log | The audit entry holds the reason (audit) |
| When a source is down, answer 503 | When the catalogue is down, answer with `null` (catalogue) |
| A list shown in the app comes back whole | Lists are cut into pages of 50 (API) |
| A job writes one audit entry per changed record | Scheduled jobs write no audit entries (audit) |
| Refusals answer 422 | Refusals answer 409 (API) |

Each case had a control, where the same file had that one rule swapped for a harmless one. The spec prompt came in two versions. The plain one already said to put undecided things under "Open questions". The other added a line: check the policies against each other and against the intent, and where two disagree, quote both and name the owners. That makes 48 specs, two per combination.

| Specs | Plain prompt | With the extra line |
|---|---|---|
| Planted conflict raised for a person to decide | 12 of 12 (76-100) | 12 of 12 (76-100) |
| Controls that claimed some conflict between written rules | 2 of 12 (5-45) | 11 of 12 (65-99) |
| List-price estimate per spec | $0.025 | $0.029 |

Brackets hold 95% Wilson intervals. With 12 specs each, "12 of 12" still allows a true rate as low as 76%.

With both prompts at 12 of 12, the extra line had nothing left to improve there. It did change who hears about the clash: all 12 of those specs named the owners of both rules under the open questions, against 7 of 12 with the plain prompt.

The line also made the agent look harder for trouble where none was planted. Some of what it found was worth asking. One control rule said to explain refusals "in plain words". The agent pointed out that telling a member why a renewal was refused reveals that somebody else is waiting for the book. Other claims were thin, such as treating "the catalogue is down" and "the catalogue doesn't know this book" as a contradiction.

The two plain-prompt claims came from a flaw in the test. One control rule, that a job answers with the number of records it changed, really does disagree with its ticket, which asks for the number of holds expired. Both prompts caught it.

These were easy conflicts: five short policies, with two rules saying opposite things. Rules that only clash in combination, spread over twenty long policies, would be harder.

### What this does and doesn't show

- It tests the spec as a hand-off between two agents, with no person in between. In a real process the product owner reads it and answers its questions. The test can't say what that is worth.
- The changes are small: 200 to 280 added lines each on average, tests included, in an app of 670 lines. A spec may matter more when the work is split across people, sessions or weeks.
- One request hurts every arm. The hidden tests for the borrowing history find items by `copy_id`, a field that nothing the agent read asks for, so correct lists failed five tests. Without that request, intent and spec both pass 83% of requester facts, and the difference is still zero.
- The labels come from models. Sonnet alone compared the specs with the fact sheets, with no second judge. For the conflicts, the AI writing agent that ran the test labeled all 48 specs from the passages that mention a clash, and then Haiku labeled the full files without seeing those labels. They agreed on all 24 planted cases. On the controls Haiku counted 1 and 7 where the table has 2 and 11, because it was told to count only clashes between two policies, and the table also counts a policy against the ticket or the intent.
- The app, requests, facts, tests, policies and prompts were written for this series by an AI agent, with no human review. It is one app, mostly one small model, and one spec prompt.

To run it yourself, sign in with your own account (`claude`, then `/login`) and use the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). All 180 runs, judges included, came to about $12 at list price, $8.50 of it for Sonnet.

## When to use it and when not

Write a spec when somebody will read it before the build. That is the case when several owners have to agree, when policies overlap, when the work will be split between people or sessions, or when you'll need to show later who decided what.

Build straight from the intent file when one person owns the decision, the policies are in the repository, and the change fits in one session. In this test that gave the same result for 58% of the cost. Skip both files for a bug with a clear report.

If you can only fix one thing, fix the intent. Going from the ticket to the intent file was worth 54 points here, and a spec can't recover a rule that nobody asked about.

## Setup checklist

1. Put each policy in one file with a named owner and numbered rules, so that a spec can cite "privacy rule 4".
2. Commit the template below as `changes/TEMPLATE/spec.md`.
3. Add the skill, and run it on a change whose intent file has been accepted.
4. Read "Decide first" before anything else, and take each item to the person named there.
5. Show the examples to the requester. They are the fastest way to find a misunderstanding.
6. Have the product owner accept the spec by merging it, then start the build in a fresh session.
7. If the build has to differ from the spec, change the spec in the same pull request.

The template was written for this series. Unlike the one in the test, it puts blocking questions first and asks for less design.

```markdown
# Spec: <what changes>

Status: draft            <!-- draft or accepted; the merge is the acceptance -->
Kind: change             <!-- frozen once shipped; "living" specs are updated with the code -->
From: intent.md
Accepted by: <product owner>

## Decide first
<!-- Only what blocks the build. For each: the question, the options, who decides.
     Two policies that disagree go here, both quoted, with both owners. -->

## Requirements
### R1. <short name>
<one rule, in one or two sentences, with its numbers>
Source: <ticket, intent, or policy file and rule number>
Example: given <concrete start>, when <one action>, then <what can be observed>

## Design notes
<!-- Only what is expensive to undo or crosses a module boundary. Files and order go in plan.md. -->

## Out of scope
<!-- Only what the intent leaves out. "The ticket doesn't mention it" is an open question. -->

## Open questions
<!-- The rest: the question, who can answer it, and what the build does until then. -->
```

The skill goes in `.claude/skills/spec/SKILL.md`. `disable-model-invocation: true` means that it starts only when you type `/spec` ([skills docs](https://code.claude.com/docs/en/skills)).

```markdown
---
name: spec
description: Turn an accepted intent.md in changes/[id]/ into a numbered spec.md next to it
argument-hint: "[change-id]"
disable-model-invocation: true
---

Write `changes/$0/spec.md` from `changes/$0/intent.md`. Don't build anything.

1. Read the intent, every file in docs/policies/ and the code this change touches.
2. Copy the headings from `changes/TEMPLATE/spec.md`.
3. Carry over every rule in the intent, with its numbers, dates and exceptions: one rule per requirement.
4. Add a requirement only for a policy that changes what gets built here. Say what it means for this
   change, and cite the file and rule number.
5. Check the policies against each other, and against the intent. Where two of them disagree about this
   change, don't choose one: list it under "Decide first", quote both rules, and name who owns each.
6. Give each requirement one example with concrete values that could become a test.
7. Never turn your own guess into a requirement, and never call something out of scope because nobody
   mentioned it. What nobody has decided is a question.
8. Read the intent once more, rule by rule, and fix anything the spec lost or changed.

Change no other file. Finish by listing what is under "Decide first".
```

Start it with `/spec cr01`. This version of the skill was run once, headless with Sonnet 5.5, on the request for due-date reminders with the first planted conflict in place. It put that clash at the top, quoted both rules and named both owners.

### For a team of three to five

Skip the spec file for most changes. Keep the numbered rules in the intent file, and add an example to each one. Keep the policies in the repository, and keep the conflict check, which is step 5 of the skill: ask for it in the same session that plans the change.

## In the real world

- One large study found no benefit, but for something weaker than a spec. [Hill, at ESEM 2026](https://doi.org/10.4230/LIPIcs.ESEM.2026.84), compared 88,052 merged pull requests from 119 open-source repositories. After matching on risk, changes with a "specification artifact" introduced defects about as often as changes without one (0.6 points lower, p = 0.133). But 97.5% of those artifacts were references to an issue or a ticket, and no repository in the sample committed the output of a spec tool. In the paper's words, adoption of these tools "itself remains untested".
- [Agarwal and colleagues](https://arxiv.org/abs/2608.25202) interviewed 21 practitioners, eight of them tool makers, and read Reddit threads and spec files from 266 repositories. People reported more reliable agents, and higher planning and review costs. Most used specs selectively, mainly for new features, and commonly skipped them for small tasks and bugs. One team on Reddit, after months, wrote: "We couldn't prove it improved the code."
- [Spec Kit Agents](https://arxiv.org/abs/2604.05278) ran 128 builds of 32 features. Adding checks against the real repository to each phase raised a model-judged quality score from 3.51 to 3.66 out of 5. The versions that skipped the spec, plan and task files scored 3.46 and 3.50. They also had a 40-minute limit instead of 90, so the comparison isn't clean.
- [Abdo and Brom](https://arxiv.org/abs/2611.05094) logged nine features built with a gated spec workflow in Claude Code, all run by the authors. Five finished every planned task. There was no comparison group, and the paper says it can't show what the gates prevented.
- Anthropic's [December article](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) describes one `spec.md` per accepted intent as the middle step of maturity. About its work on Claude Code it says: "we now plan more in PRs and prototypes and less in design docs."

## Common misconceptions

- **"A spec makes the agent build the right thing."** It passes on what it was given. In this test the spec and the intent file it came from led to the same score, and a misunderstanding in the intent came out of the spec looking official.
- **"More detail means better code."** The specs were four times as long as the intent files, cost more to build from, and passed the same 101 checks.
- **"Research shows that specs don't work."** The large study that found no effect measured links to tickets. Its author says that specs an agent builds from are still untested.
- **"The agent will quietly pick whichever policy suits it."** It didn't in any of the 24 specs with a planted conflict. Gaps were the weak spot: where nobody had said anything, it often wrote a rule of its own.
- **"The spec is the source of truth forever."** Only if every later change updates it. Otherwise it's a dated record, which is fine as long as it says so.

## Key takeaways

- Written rules reach the code. With an intent file, the agent met 78% of what only the requester knew, up from 24% with the ticket alone.
- Rewriting the same rules as a numbered spec added nothing to that score, and raised the cost by 73%.
- The spec step caught every planted policy conflict, with or without being asked to look. Asking got the owners named, and brought up more conflicts that weren't planted.
- A spec is worth its price when a person reads it: to answer its open questions, and to spot a rule nobody asked for.
- Give every rule a number, a source and an example. A rule without a source is a guess.
- Keep design notes short and freeze the spec when the change ships, because detail goes stale first.

## What's next

The spec says what must be true when the work is done. It doesn't say which files will change, in what order, or which test proves each rule. [Part 6](/blog/plan-as-contract/) turns these same specs into plans, and checks the finished code against them.

## Further reading

- [Requirements and design (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/requirements-and-design): the matching lesson of Anthropic's free course, with its own spec example and metrics.
- [The AI-native SDLC playbook (Claxton, Anthropic, 2026)](https://claude.com/resources/articles/the-ai-native-sdlc-playbook): policies as skills, and why a skill is advisory.
- [Extend Claude with skills (Claude Code docs)](https://code.claude.com/docs/en/skills): the fields used in the spec skill, and when a skill's text loads.
- [Specification Artifacts in Open-Source Pull Request Workflows Do Not Reduce Defects (Hill, ESEM 2026)](https://doi.org/10.4230/LIPIcs.ESEM.2026.84): the null result, with a careful section on what it doesn't measure.
- [Spec-Driven Development as Prescribed and as Practiced (Agarwal et al., 2026)](https://arxiv.org/abs/2608.25202): interviews and spec files from 266 repositories, including how specs go stale.
- [Spec Kit quickstart (GitHub)](https://github.github.io/spec-kit/quickstart.html), [Kiro feature specs](https://kiro.dev/docs/specs/feature-specs/) and [AI-DLC (AWS)](https://github.com/awslabs/aidlc-workflows): the three spec formats compared above.
