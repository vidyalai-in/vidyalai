# Part 16: plan, written before any run on cr13 to cr16

Written by the AI writing agent on 2026-12-19, after a pilot on cr02 and before the first model run on a held-back request. Frozen in
FROZEN.sha256 together with the harness (lab/s16_loop.py, lab/s16_analyze.py, lab/s16_judge.py) and every module it imports.

## Question
On four change requests that no part of the series has used, what does each stage add over handing the agent the ticket?

## Arms (Claude Haiku 5.5, default effort, 4 requests x 3 repeats)
| Arm | Steps |
|---|---|
| oneshot | Ticket, build. Same prompt as Part 1 |
| intent | Part 4's checklist interview with the simulated requester, intent.md, build. Same prompts as Parts 4 and 5 |
| intent-review | The finished `intent` build, then verify.sh, a read-only reviewer (Part 9's REVIEW.md), and at most one fix round |
| full-build | intent.md, spec.md (Part 5's prompt), the requester answers the spec's open questions, plan.md (Part 6's prompt), build |
| full | The finished `full-build`, then verify.sh, plan_check.py, the reviewer, and at most one fix round |

All arms of one request and repeat share one intent.md. intent-review and full start from the finished builds of intent and full-build, so
those comparisons are paired. New against Parts 5 and 6: the spec's open questions get answers, because that is what a spec is for.
The fix round runs only if a check is red or the reviewer calls a finding important. Nits and questions aren't passed on.
Sonnet 5.5, 1 repeat: oneshot, intent, full-build, full. It starts from Haiku's interview files of repeat 0; the spec, plan, review and fix are its own.

Run cap: 150 Haiku, 30 Sonnet. If the cap gets close, intent-review repeat 2 is dropped first, request by request. Nothing else is dropped.

## Measures
1. Facts passed, by kind (5 ticket, 26 requester, 7 policy; 38 in all), per request and in total. Headline: all facts per change.
2. Runs with every fact passed; runs where the app's original tests still pass; facts lost between one stage and the next.
3. List-price estimate per change, with every file and review the arm needed. The simulated requester is included, as in Parts 4 and 5.
4. Asked of people, per change: questions the requester gets, files to accept, and words to read (intent, spec, plan) and changed lines.
5. Where each requester fact stood: stated in intent.md, given in an answer to the spec's questions, passed in the code (a Haiku judge with
   Part 4's rubric; the writing agent checks a sample).
6. What the checks and the reviewer flagged, and whether the fix round gained or lost facts.
7. Time is reported only roughly: other jobs share the subscription.

## Comparisons, in this order
1. intent minus oneshot   2. full minus intent   3. intent-review minus intent   4. full-build minus intent   5. full minus full-build   6. full minus intent-review

Per request the three repeats are averaged first. Intervals resample the four requests, and with four units they are rough: an exact
sign-flip test over four requests can't go below p = 0.125, so no comparison here can be called statistically significant. The
per-request numbers are always shown.

## What counts as worth it (decided now)
For a step from arm A to arm B, on facts passed per change (about 9.5 facts):
- WORTH IT here: at least +1.0 fact per change on average, higher in at least 3 of 4 requests, and no request lower by more than 0.5.
- NOTHING MEASURABLE: the average change is between -0.5 and +0.5.
- CAN'T SAY: anything else.
A step with "nothing measurable" may still be worth its cost for things this test can't see (a person reading the files, work split
over people). The article must say so and must also say what it cost.
Price: the extra list price and the extra words per additional fact, against the same number for the interview.

## Expectations
- intent beats oneshot on requester facts in all four requests.
- full minus intent: within 1 fact, at three or more times the cost. If the answered questions bring facts the interview missed, the gain should show there.
- The fix round changes code in about half of the runs and gains less than half a fact.
- At least one fact is lost somewhere in the longer chain.

## Hidden tests, read before any run
Facts, ticket interface and tests of cr13 to cr16 were compared. Nothing like cr05's copy_id: items are found by ids and fields that the ticket's
interface or the existing API gives. Two dependencies: every cr16 test reads the report through the API policy's list shape, so a bare list
would fail all nine facts; and cr16 F8 (a policy fact) lists titles with no copies, which is also requester fact F3. Calibration ran
each request once with the ticket only and once with all facts (CALIBRATION.md), and those numbers aren't used here. Tests won't be changed.

## Worked example
cr14 (one payment for everything owed), Haiku, repeat 0, full arm, whatever its score. Its branch goes to the throwaway repository as a pull
request with changes/cr14/*.md, through tests and the staged release, with scripted approval. Then a small later change with a planted
fault goes the same way, an hourly metric moves, Part 12's bands.py decides whether to alert, and one read-only Haiku run writes the diagnosis and a draft
intent.md. One example, not a measurement. If the fault never alerts or the diagnosis is wrong, the article says so.

## Scoring note
The same AI agent wrote the requests, facts, tests, prompts and this plan. No human review.
