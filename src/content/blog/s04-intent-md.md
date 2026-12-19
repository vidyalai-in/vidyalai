---
title: "Capturing Intent: Let the Agent Interview the Requester First"
description: "What belongs in an intent.md, how to run the interview, who accepts it, and a test: an interview put 73% of the requester's unwritten rules on paper."
slug: "intent-md"
category: "software-delivery"
tags: ["software-delivery", "agents", "claude-code", "evals", "llm-as-judge"]
series: "ai-native-sdlc"
seriesOrder: 4
pubDate: 2027-01-07
---

## TL;DR

An `intent.md` is a short file that records what somebody wants, why, and within which limits, before anyone designs a solution. This part covers what goes in it, how an agent can interview the requester to fill it, and who accepts it. It also measures the interview. On 12 short tickets for a small library app, Claude Haiku 5.5 wrote the file from the ticket alone, after interviewing a simulated requester, or after an interview guided by a six-topic checklist. The finished files stated 0%, 56% and 73% of the rules that only the requester knew. The first number is zero by construction, because nobody had told the agent those rules. The requester was another model answering from a fact sheet, the same AI agent wrote the facts and the checklist, and nothing here shows yet that the code gets better. Part 5 tests that.

## Why it matters

The ticket said: "Let members renew a loan online instead of coming to the desk." Eleven questions later, the agent had a file with seven more rules in it, among them how often you can renew, what happens when somebody is waiting for the book, and what a late renewal costs.

None of those rules were in the ticket or the repository. [Part 1](/blog/ai-native-sdlc-explained/) gave the same 12 tickets to an agent and let it build straight away: every run reported passing tests, and Claude Haiku 5.5's code met 24% of the rules that only the requester knew. The agent followed nearly everything that was written down, so the gap was in the writing.

Asking people for better tickets only goes so far. A librarian doesn't mention that a due date can't fall on a closed day, because to a librarian that's obvious. A question brings it out, and an agent can ask plenty of them. The interviews in this part cost about two cents each at list price.

## The intuition

You're going away for a week and ask a neighbor to look after your dog. "Just feed him twice a day," you say. A good neighbor doesn't leave it there. Does he get scraps? What if he won't eat? Which vet, and who pays? You knew every answer. You didn't mention them because, after six years with that dog, they don't feel like information.

The note you write during that conversation is the intent file. It says what matters to you and what to do at the edges. It doesn't explain how to open a can, because the neighbor can work that out.

The analogy breaks in two places. A neighbor who runs into something new will phone you, while a coding agent working alone usually fills the gap with a guess and carries on. And the dog is your business alone. A change to a library's loans also touches people who weren't in the conversation: the desk, the members in the waiting line, and whoever owns the privacy rules.

## Step 1: decide what goes in the file

An intent file is a short Markdown document that says what somebody wants, why, and under which limits, before anyone designs how. The requester is the person who wants the change. The product owner is the person who decides whether the team does it. On a small team they may be the same person.

The test for each line is who could know it. These lines, made up around the renewal request, are sorted that way:

| Line | Goes in intent.md? | Why |
|---|---|---|
| "A loan can be renewed twice. After that a member has to bring it back." | Yes, as a rule | Only the library knows its own limit |
| "Members drive in just to get three more weeks." | Yes, as the problem | It lets a product owner weigh the request |
| "Can a member who owes money renew?" | Yes, as an open question | Nobody has decided it yet |
| "Another member's loan returns 403." | No | It's already in the repo's API and privacy policies, which the spec step applies (Part 5) |
| "Add a `renewals` table." | No | It's a solution; the spec and plan own it |

Keeping solutions out takes practice, because tickets are often written as solutions ("add a retry button"). When one arrives, ask what went wrong without it. The requester may need something smaller, and a design detail in an intent file reads to the next agent as a decision somebody made.

The open questions matter as much as the rules. Nobody notices a rule that's missing from the file, but one that's listed as undecided can be settled by a person before any code exists.

## Step 2: let the agent interview the requester

A blank template asks the requester to think of everything. An interview puts that work on the side that has read the code. The agent knows that the app has closed days, waiting lists and late fees, so it can ask how a renewal behaves with each of them.

![Flowchart from top to bottom. A ticket of a line or two goes to an agent that reads the docs and code and asks one to four questions. The requester answers, and the agent updates intent.md, looping back for more questions while there is more to ask. Answers of I don't know become open questions in intent.md. When nothing is left to ask, a product owner reviews the file: merged, it goes on to the spec in Part 5; closed with a reason, it isn't built.](/diagrams/s04-interview-flow.svg "The interview loop: short rounds, a file that is complete after each one, and open questions that reach a person.")

The file is rewritten after every round, so an interview that gets cut short still leaves something usable.

Whatever agent you use, have it read the repository first, because a question the code already answers wastes the requester's patience. Keep the rounds small, so that each question gets a considered answer. And accept "I don't know": the agent records an open question and moves on.

In Claude Code the mechanism is a built-in tool, `AskUserQuestion`. It shows multiple-choice questions, and you can always type your own text through the `Other` row ([tools reference](https://code.claude.com/docs/en/tools-reference)). One call carries 1 to 4 questions with 2 to 4 options each ([Agent SDK docs](https://code.claude.com/docs/en/agent-sdk/user-input)). By default a question stays open until you answer it. The `askUserQuestionTimeout` setting can make unanswered ones close after `60s`, `5m` or `10m`, after which Claude goes on with its own judgment; for an intent interview, leave it unset.

Anthropic's best-practices page suggests asking Claude to interview you until it could write the spec, then building from the file in a fresh session, which [Coding Agents in Practice Part 2](/blog/claude-code-workflow/) covers. That tip has developers interviewed about their own ideas. An intent interview is with the person who has the problem, who may never open a terminal, and it stops at what they want.

## Step 3: have a person accept it

An agent wrote the file, so the first review belongs to the requester: is this what I meant? The second belongs to the product owner: do we want it, and who settles the open points?

Anthropic's [course lesson on intent files](https://academy.claude.com/courses/ai-native-sdlc-playbook/capture-intent) has the same two steps. The originator corrects what Claude misunderstood, then the product owner accepts or rejects, and the decision is recorded as a merge or a closed review. That gives you a name, a date and a history without another tool.

This series keeps the file next to the code it leads to: `changes/<id>/intent.md`, later joined by `spec.md` and `plan.md`. The course suggests an `intent/` folder in the product repo, and a separate repository only when one intent spans many. Either works if the next step can find the file. If your organization's record lives in Jira or a requirements tool, keep it there and let the Markdown file be the working copy, with the ticket number in it.

To make the acceptance stick on GitHub, list the product owner as the code owner of those files and require a code owner's review on the main branch ([GitHub docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners)). Code owners need write access to the repository, and the rule only blocks a merge once an admin turns the requirement on. [Part 10](/blog/approval-gates-agents/) tests how well such gates hold.

## Try it

How many of the requester's unwritten rules end up in the file? The test uses Lendline, this series' sample app, and the 12 change requests from [Part 1](/blog/ai-native-sdlc-explained/). Each request has a ticket of a sentence or two, and a fact sheet with 21 facts the ticket states, 31 that the repository's policies cover, and 65 that only the requester knows.

### The setup

Three arms wrote `changes/<id>/intent.md` with the same headings and the same instructions:

- One-shot: the agent has the ticket and the repository, and nobody to ask.
- Plain interview: it may question the requester, one to four questions a round, for up to four rounds. It is told to update the file after every round, because the person may have to leave.
- Checklist interview: the same, plus six topics to go through before each round. They are limits, exceptions, timing, who, messages and output, and failure.

The requester was played by a second model. It held the ticket and requester facts, and was told to answer only what was asked, never to volunteer, and to say "I don't know" when the sheet didn't settle a question. Interviews ran in groups of up to four, with one requester run answering each group's separate lists.

Every arm ran twice on all 12 requests: 72 files. Both the agent and the requester were Claude Haiku 5.5 at its default effort, in Claude Code 2.1.353, run headless (from a script, with nobody at the keyboard) on a subscription login, with the sandbox on and no network. `AskUserQuestion` needs a person, so the agent sent its questions through a small script instead.

Claude Sonnet 5.5 then compared each file with the fact sheet, without being told which arm wrote it. A fact counts only if the file states it as decided, with its numbers and exceptions. A partly stated fact scored zero.

### The results

| Measure | One-shot | Plain interview | Checklist interview |
|---|---|---|---|
| Requester facts stated | 0 of 130 | 73 of 130, 56% (49-64) | 95 of 130, 73% (65-81) |
| Ticket facts stated | 16 of 42, 38% (18-57) | 35 of 42, 83% (71-95) | 34 of 42, 81% (70-93) |
| Policy facts stated | 0 of 62 | 2 of 62, 3% (0-7) | 0 of 62 |
| Requester facts contradicted | 4 | 1 | 1 |
| Invented rules, in 24 files | 2 | 3 | 1 |
| Questions asked per interview | none | 7.3 | 10.0 |
| Words in the file | 465 | 401 | 544 |
| List-price estimate per file | $0.009 | $0.019 | $0.024 |

Each fact counts twice, once per repeat. Brackets hold 95% intervals from resampling the 12 requests. The dollar figures are the command-line tool's list-price estimates, not charges, and include the simulated requester.

The one-shot zero says nothing about the model: a fact it was never told could only get into the file as a guess, and the instructions forbid guessing. Policy facts are near zero for a similar reason. The agent was told not to copy policies, which the spec step picks up later.

The comparison worth reading is between the two interviews. Their prompts differ by six lines of topics, and those lines raised the share by 17 points (11 to 23).

![Line chart of the share of requester-only facts stated in intent.md. One-shot files: 0%. Plain interview: 41% after round 1, 50% after round 2, 56% in the final file. Checklist interview: 49%, 65% and 73%. Error bars overlap after round 1 and the gap widens after that.](/diagrams/s04-facts-by-round.svg "Share of the rules only the requester knew that the file states, as the interview goes on. Error bars are 95% intervals over the 12 requests.")

### Two rounds did most of the work

After round 1, the checklist's lead was 8 points, with an interval that touches zero. After round 2 it was 15 points (7 to 23).

Almost everything the requester gave away came out in those two rounds: 90 of 95 facts in the plain interviews and 103 of 110 with the checklist. Rounds 3 and 4 took another 86 questions and brought out 12 new facts. The agent could stop when it liked, and used 2.6 rounds on average without the checklist and 3.2 with it.

More than a third of the questions drew nothing but "I don't know": 35% in the plain interviews and 38% with the checklist. Many of those became open questions for the product owner. The checklist files listed 7.5 open questions on average, and the plain ones 3.8.

### What nobody asked about

Some facts never made it into any of a request's four interview files. For example:

- The loans list should start with the loan due soonest, and show the days left.
- If everyone in the waiting line has paused their hold, the copy goes back on the open shelf.
- The overdue sheet must not be split into pages.

For the first two, little in the ticket or the code hints that there is something to ask. The third is a surprise, because both one-shot files for that request did raise it as an open question. The interviews spent their questions elsewhere, and the point dropped out of sight.

The one-shot files were good at this in general. For 75 of the 130 requester facts (58%), the one-shot file listed an open question whose answer would have been the fact. A file written without an interview is therefore a decent list of what to ask. Sending that list to the requester is a cheap fallback when you can't get them in a conversation, though this test didn't try it.

The one-shot files also contradicted the requester four times, and three of those came from the "Out of scope" section. One file, about waiving a fine, put this under out of scope: "Telling the member about the waiver. The ticket does not mention a message." Lower down it asked whether the member should be told. The requester did want a message. The template below therefore allows only what the requester agreed to leave out.

### What the file looks like

These lines come from a checklist interview about renewals, in the agent's own words, with others left out:

```markdown
## Rules and limits

- A loan can be renewed at most two times.
- Each renewal adds 21 days, counted from the old due date, not from the day of the renewal.
- If the new due date falls on a closed day, it moves to the next open day.
- No renewal is allowed while another member is waiting for the same title.

## Open questions

- Can a member who owes fines renew a loan? (Requester doesn't know.)
- Do closed days count toward the 3 days a loan can be overdue and still be renewed? (Requester
  doesn't know.)
```

It got all seven requester facts for this ticket. The second repeat got five, and missed the late fee on a late renewal.

### What this does and doesn't show

- The requester was a model with a tidy fact sheet, endless patience and no opinions. Real people volunteer more, forget more, and change their minds.
- The same AI agent wrote the facts, the tickets and the checklist for this series, with no human review. The six topics may fit these facts better than they'll fit yours.
- The simulated requester sometimes volunteered things. In 100 sampled answers that gave a fact away, 7 included something the question hadn't asked for, 3 of them in checklist interviews. The AI writing agent that ran the test labeled that sample.
- A second judge, Haiku 5.5, labeled half of the final files. The two agreed on "stated or not" for 188 of 195 requester facts (96%; Cohen's kappa, which corrects for chance agreement, was 0.93).
- It measures what reached the file. Whether a better file leads to better code is [Part 5](/blog/spec-driven-development/)'s question.
- It is one app and one small interviewing model, with two runs per request.

To run it yourself, sign in with your own account (`claude`, then `/login`) and use the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). All of it, with the pilot and both judges, came to about $3.26 at list price.

## When to use it and when not

Interview first when the request changes what people may do, what they pay, or what they are told. Those tickets hide limits and exceptions, and the requester can usually answer in minutes.

Stop after two rounds unless the answers are still changing the file. In the test, rounds 3 and 4 asked 86 questions for 12 new facts.

Skip the file when the right answer is already fixed somewhere: a bug with a clear report, a dependency update, a typo. A quick check is whether the request leaves a choice. If you can't think of two reasonable ways to build the request, you don't need an intent file.

If the requester says "I don't know" to something that matters, take the question to somebody who can decide it. Another round with the same person won't help.

## Setup checklist

1. Pick the folder (`changes/<id>/` here) and one id scheme, such as the ticket number.
2. Commit the template below, and edit the question list until it names the things your own tickets keep leaving out.
3. Name the product owner who accepts intent files, and make that person the code owner of the folder.
4. Add the interview skill, so that nobody has to remember the prompt.
5. Run it on the next real request, with the requester present. Count what the interview added to the ticket.

The template, `changes/TEMPLATE/intent.md`, written for this series:

```markdown
# Intent: <what changes, in the requester's words>

Status: draft            <!-- draft, accepted or closed; the merge is the acceptance -->
Requester: <name or role>
Accepted by: <product owner>
Ticket: <link or number>

## Problem
<!-- What people can't do today, and what that costs them. No solutions. -->

## Who it affects
<!-- Everyone, including people who didn't ask: staff, waiting members, other teams. -->

## What they want
<!-- The outcome in plain words. How will the requester know it works? -->

## Rules and limits
<!-- Only what the requester said. One rule per line, with numbers and an example. Ask about:
     limits, exceptions, timing, who may do it, messages and output, what happens on failure. -->

## Out of scope
<!-- What the requester agreed to leave out. -->

## Open questions
<!-- One per line: the question, who can answer it, and what it blocks. -->
```

The skill that runs the interview goes in `.claude/skills/intent/SKILL.md`. A skill is a folder of instructions Claude loads on request ([Coding Agents in Practice Part 6](/blog/claude-code-skills/)); `disable-model-invocation: true` means it starts only when you type `/intent` ([skills docs](https://code.claude.com/docs/en/skills)).

```markdown
---
name: intent
description: Interview the requester about a ticket and write changes/<id>/intent.md
argument-hint: "[change-id] [ticket text]"
disable-model-invocation: true
---

Write `changes/$0/intent.md` for this request: $ARGUMENTS

1. Read docs/ and the related code, so that you don't ask what the repository already answers.
2. Copy the headings from `changes/TEMPLATE/intent.md`.
3. Interview the requester with AskUserQuestion, at most four questions a round, most important first.
   Before each round, look for gaps in: limits, exceptions, timing (from which day, closed days,
   existing records), who may do it, messages and output, what happens on failure.
4. Update the file after every round. State as a rule only what the requester said. If they don't
   know, add an open question and move on.
5. Stop when no answer could change what gets built. Read the rules back and ask what is wrong.

Don't design the solution, don't copy policies from docs/, and change no other file.
```

Start it with `/intent cr01 "Let members renew a loan online instead of coming to the desk"`.

The six topics are the ones tested above. The wording around them is new, and so are the stricter comments in the template. The skill was checked in one headless run, where it loaded and wrote a draft, then reported that `AskUserQuestion` isn't available there, which matches the tools reference. Use it in an interactive session, with the requester next to you or sharing the screen.

### For a team of three to five

Skip the separate product owner, the code owner rule and the status line. Whoever asked reads the rules back, and somebody who didn't write them says yes in the pull request. If a whole folder feels heavy, paste the "Rules and limits" and "Open questions" sections into the ticket. Keep the topic list, which is six lines long and is what made the difference in this test.

## In the real world

- Anthropic's [December 2026 article](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) describes three steps of maturity for this stage. First, a product owner drafts a requirements document with Claude. Next, somebody asks Claude for an `intent.md` through a shared skill, and the product owner accepts or closes it. Last, the organization ships its intent format as a plugin, and the file is merged into the feature branch.
- The course lesson suggests measuring the time from first conversation to a committed `intent.md`, and the share of files the product owner accepts. It says it expects weeks to become hours, without showing data.
- [ReqElicitGym](https://arxiv.org/abs/2602.18306) (February 2026) tested seven models as interviewers on 101 website requests with a simulated user, and the best uncovered 32% of the hidden requirements. Its models asked one question per turn, and the hidden items included visual style, so the number isn't comparable with the ones above. Both tests found that models leave a lot unasked.
- [LLMREI](https://arxiv.org/abs/2507.02564) (July 2025) ran 33 simulated interviews with a chatbot, and reports that up to 60.9% of the requirements were fully drawn out and another 12.8% partly.
- [Ambig-SWE](https://arxiv.org/abs/2502.13069) looked at what answers do for the code. Its authors replaced bug reports with short summaries and let agents ask for the missing detail. They report gains of up to 74% over agents that couldn't ask, and that models rarely ask unless told to.

## Common misconceptions

- **"An intent file is a small spec."** It stops earlier. It holds what the requester wants and what is undecided, while the spec adds numbered rules, the policies and the design.
- **"A good template is enough."** All three arms filled in the same template. The one without a conversation stated none of the requester's own rules.
- **"The agent should settle the open questions, it's good at that."** It can suggest answers. Written down as a rule, though, a guess looks like a decision to whoever reads the file next.
- **"The longer the interview, the better."** The last 86 of the 417 questions in the test brought out 12 facts. With the checklist, two rounds captured more than up to four rounds did without it.
- **"If the ticket doesn't mention it, it's out of scope."** Something is out of scope when the requester agrees to leave it out. Until then it's an open question.

## Key takeaways

- Short tickets leave out rules because the requester finds them obvious. A question brings them out.
- With an interview, the file stated 56% of the rules only the requester knew. With a six-topic checklist in the prompt, it stated 73%.
- Ask about limits, exceptions, timing, who, messages and failure, in rounds of up to four questions. Two rounds got most of what there was to get.
- Keep solutions and copied policies out, and keep open questions in, each with somebody who can answer it.
- The requester confirms the file says what they meant. The product owner decides whether it gets built.
- Even with the checklist, about a quarter of those rules were missing, so later stages still need to look for gaps.

## What's next

The intent says what the library wants. It doesn't say that messages may not name a book, that staff actions are logged, or what happens when two policies disagree. [Part 5](/blog/spec-driven-development/) turns the intent files from this test into numbered specs, and checks whether any of it makes the code better.

## Further reading

- [Capture as intent.md (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/capture-intent): the matching lesson of Anthropic's free course, with its own template and metrics.
- [Best practices for Claude Code (Claude Code docs)](https://code.claude.com/docs/en/best-practices): the section on having Claude interview you before it writes a spec.
- [AskUserQuestion tool behavior (Claude Code docs)](https://code.claude.com/docs/en/tools-reference): how the question dialog works, and the timeout setting.
- [Extend Claude with skills (Claude Code docs)](https://code.claude.com/docs/en/skills): the fields used in the interview skill.
- [The path to an AI-native SDLC (Claxton, Krishna and Park, Anthropic, 2026)](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start): where intent files fit in a rollout.
- [ReqElicitGym: An Evaluation Environment for Interview Competence in Conversational Requirements Elicitation (2026)](https://arxiv.org/abs/2602.18306): a larger test of models as interviewers, with a simulated user checked against real interviews.
- [Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering (2025)](https://arxiv.org/abs/2502.13069): what happens to bug fixes when agents can ask for missing detail.
