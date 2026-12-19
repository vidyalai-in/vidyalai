---
title: "Building to a Plan: plan.md as a Contract You Can Check"
description: "What a plan adds to a spec, how to check a branch against it in CI, and a test: the plan kept changes on track, met no more rules, and doubled the cost."
slug: "plan-as-contract"
category: "software-delivery"
tags: ["software-delivery", "agents", "claude-code", "evals", "cost"]
series: "ai-native-sdlc"
seriesOrder: 6
pubDate: 2027-01-11
---

## TL;DR

A `plan.md` says how a change will be built: which files, in what order, and which test proves each rule of the spec. Because it names files and rules, a short script can compare it with the finished branch. This article prints one, and measures what the plan and the check are worth. Claude Haiku 5.5 built 12 changes to a small library app twice, from the same detailed specs, with and without a plan. The plan bought no correctness: 83% of hidden tests passed with it and 85% without, which is no clear difference, and it doubled the list price. The specs left little to gain, since outside one request the builds without a plan already met 161 of the 163 rules their specs stated. The plan did make changes predictable. 19 of 24 branches matched theirs, and the script flagged the other five: four real mismatches and one false alarm. It also missed a half-built rule whose test was skipped. No engineer corrected these plans, so the value of that review isn't measured.

## Why it matters

A coding agent finished a change to a library app and reported that all 42 tests passed. The branch also held a second copy of the whole application: 25 files in a folder called `mutcheck`, left over from an experiment the agent had run on its own tests.

The agent did mention it, in the last lines of a long report. A 60-line script found it in under a second, because none of those files were in the plan.

So a written plan gives you something to hold the result against. A spec can't do that job, since it says nothing about files. Whether a plan also makes an agent build better code is a separate claim, and this part tests both.

## The intuition

You hire a contractor to redo the kitchen while you're at work. You've agreed what you want: an island, more sockets, the sink under the window. Before anyone picks up a hammer, the contractor hands you one page. It says which walls get opened, in what order, and how each thing will be tested. The pipes get a pressure test on Wednesday, before the wall is closed.

In the evening you walk through with the page in your hand. The hallway floor is up, and the hallway isn't on the page. There may be a good reason, such as a pipe that ran the wrong way, but you know to ask before there are tiles on top.

The analogy breaks in two places. A code change comes with an exact list of every line that was touched, so a script can do the walk for you. And your contractor still remembers Monday on Thursday, while a coding agent may start each session knowing only what's in the files.

## Step 1: write down how, separately from what

[Part 5](/blog/spec-driven-development/)'s spec says how the library should behave. The plan says how this change gets there in this codebase. They have different readers and different lifetimes:

| Question | `spec.md` | `plan.md` |
|---|---|---|
| Answers | What must be true afterwards | Which files change, in what order, and what proves each rule |
| Accepted by | Product owner | Engineer on the change |
| Wrong when | It isn't what the requester meant | The code turns out to work differently than expected |
| Useful until | The behavior changes again | The change is merged; after that it's a record |

A plan has five short sections: the files, the order of work, the proof, the risks, and what is deliberately left alone. These lines are from a plan in this part's test, for the renewal request, in the agent's own words:

```markdown
## Files
- `lendline/migrations/002_renewals.sql` (new): adds the renewal count column to `loans` (R4). It is the
  only schema change.

## Order of work
1. Add the migration and the three `Config` fields, with nothing yet using them. Existing tests still pass.
   (R2, R3, R4, R6, R7)
2. Add the waiting-hold query in `holds.py`. Existing tests still pass. (R5)

## Proof
- R4: tests/test_loans.py `test_a_member_cannot_renew_a_loan_a_third_time`
- R16: no new test. The R2 test compares `due_on` with the string "2026-11-16", which proves the format.

## Not in this change
- No message is sent to the member after a renewal (open question 6).
```

The numbers in brackets are the spec's rules. The plan points at them and never restates them. If "21 days" is written in both files, sooner or later only one gets corrected, and an agent that reads both has to pick. One file per fact is the same rule [Part 1](/blog/ai-native-sdlc-explained/)'s `changes/README.md` sets out. It holds for trackers too. If your tasks live in Jira, keep the order of work in one of the two places and link to it from the other.

Leave code out of the plan, because the real code will exist an hour later and a draft only invites copying. Leave new rules out too. If planning shows that the spec forgot a case, that goes back to the spec, where the product owner will see it.

### Let the order of work set the batch size

A batch is the amount of change that gets reviewed and merged in one go. DORA's [page on small batches](https://dora.dev/capabilities/working-in-small-batches/) asks for pieces that take hours to a couple of days, and says large changes are "difficult to review, test, and integrate safely".

An agent has no reason of its own to stop after 100 lines, so use the order of work to set the stops. Write each step so that the tests pass at the end of it, and read the list looking for a step that could ship by itself. In the renewal plan, the new column and the settings do nothing until something uses them, so they could go out on Monday. If a step can stand alone and the whole is too big to review in one sitting, give it its own change folder and its own plan.

## Step 2: compare the branch with the plan

Plan drift is any difference between what the plan says and what the branch contains. Some of it can be found without understanding the code at all:

- A file changed that the plan doesn't name.
- The plan names a file that nobody touched.
- A numbered rule has no line in the plan's proof section.
- A numbered rule has no new test that mentions it.

The first two need only the list of changed files. The last two need a convention: whoever writes a test puts the rule's number next to it, such as `# R4`. With that, 60 lines of Python can do the whole comparison, in well under a second.

![Flowchart from top to bottom. A spec with numbered rules leads to an agent that drafts plan.md. An engineer agrees or sends it back. Once merged, a fresh session builds the code and tests. A drift check compares the branch with the plan. If they match, the change goes to review. If the code is wrong, the branch is fixed; if the plan is wrong, plan.md is edited in the same change. Both lead back to the check.](/diagrams/s06-plan-loop.svg "The plan as a contract: agreed before the build, compared after it, and corrected in the open when it was wrong.")

A mismatch tells you that the two disagree, and someone still has to say which one is wrong. The check can't see behavior either. Code that does the wrong thing in the right file passes. So does a test that says `# R4` and proves nothing about R4. [Part 7](/blog/verifying-agent-code/) looks at what the agent's tests are worth.

## Step 3: decide whether the code or the plan is wrong

A plan is written before anyone has tried it, so some plans will be wrong, and following a wrong plan to the letter is worse than leaving it.

| The check says | Fix the branch when | Edit the plan when |
|---|---|---|
| A changed file isn't in the plan | It's a cleanup nobody asked for; move it to its own change | The work needed it, such as a helper that had to change too |
| A planned file wasn't touched | A step was skipped | The step turned out to be unnecessary |
| A rule has no new test | Nobody tested it | An existing test covers it; name that test in the plan |
| A rule isn't in the proof section | Never, the plan is incomplete | Always: add the line, then look for the test |

Edit the plan in the same pull request, with the reason next to the change, so the reviewer sees both in one place. [Anthropic's course](https://academy.claude.com/courses/ai-native-sdlc-playbook/plan-mode) gives similar advice: when the implementation departs from the plan, update `plan.md` in the same commit.

Editing the plan is also the cheap way to silence the check, for a person and for an agent. The script below prints a note whenever a branch edits a plan that was already agreed. If the departure changes a rule and not only the route, it's the spec that has to change, and the product owner decides.

## Try it

Does a plan improve what gets built? Does the check find anything, and does telling the agent about it help? The test uses Lendline, this series' sample app, and the same 12 change requests as [Part 1](/blog/ai-native-sdlc-explained/).

### The setup

Each request has a hidden fact sheet with one hidden test per fact: 21 facts that the ticket states, 31 from the repository's policies, and 65 that only the requester knows. [Part 5](/blog/spec-driven-development/) turned the interview files from [Part 4](/blog/intent-md/) into two specs per request, 24 in all, with 16 numbered rules each on average. Every arm here starts from those same specs:

- No plan: the agent gets the ticket and the spec, and builds.
- Plan: one session reads the spec and the code and writes `plan.md`. A fresh session then gets the ticket, the spec and the plan, and is told to follow them, or to update the plan and say why.
- Plan and check: the plan build, then the drift check. If it finds something, another fresh session gets its output, once.
- Plan and second look: the same plan build, then a fresh session that is only told to compare the commit with the spec and the plan again. This arm is a control, because any gain from the check could simply come from one more pass.

All arms were told to write rule numbers next to their tests. That makes 24 builds per arm, all by Claude Haiku 5.5 at its default effort in Claude Code 2.1.353, run headless (from a script) on a subscription login with the sandbox on and no network. Plans were written by an ordinary session told not to build, not in plan mode, which [works differently in headless runs](/blog/claude-code-workflow/). Nobody corrected the plans, so this measures a plan without its engineer.

### The results

| Measure | No plan | Plan | Plan and check | Plan and second look |
|---|---|---|---|---|
| Ticket facts passed | 40 of 42 | 40 of 42 | 40 of 42 | 40 of 42 |
| Policy facts passed | 58 of 62, 94% (87-100) | 57 of 62, 92% (84-100) | 57 of 62 | 57 of 62 |
| Requester facts passed | 101 of 130, 78% (64-88) | 98 of 130, 75% (62-85) | 99 of 130, 76% (63-87) | 98 of 130 |
| All facts passed | 199 of 234, 85% (75-92) | 195 of 234, 83% (74-90) | 196 of 234, 84% (74-91) | 195 of 234, 83% (74-90) |
| Builds with every fact passed | 7 of 24 | 5 of 24 | 5 of 24 | 5 of 24 |
| Builds where the app's original tests pass | 24 of 24 | 24 of 24 | 24 of 24 | 24 of 24 |
| Branches that match the plan | 4 of 24 | 19 of 24 | 20 of 24 | 19 of 24 |
| List-price estimate per change | $0.028 (0.025-0.030) | $0.057 (0.054-0.060) | $0.064 (0.058-0.072) | $0.094 (0.086-0.102) |

Brackets hold 95% intervals from resampling the 12 requests. Dollar figures are the command-line tool's list-price estimates, not charges, and include writing the plan but not the spec.

![Chart of the share of hidden tests passed against list price per change. No plan: 85% at $0.028. Plan: 83% at $0.057. Plan and check: 84% at $0.064. Plan and second look: 83% at $0.094. The four intervals overlap almost completely.](/diagrams/s06-cost-vs-rules.svg "Each step after the spec added cost and no measurable correctness. Error bars are 95% intervals over the 12 requests. The vertical axis starts at 50%.")

From the first arm to the last, the cost more than tripled.

A requester fact that never reached the spec could only be passed by luck, so the 78% says more about the spec than about the model. A separate Claude Sonnet 5.5 run labeled which facts each spec stated as a numbered rule: 182 of 234. The AI writing agent that ran this test compared 24 of those labels with the specs and found none to change.

### The plan had almost nothing left to add

Without a plan, the builds passed 170 of the 182 facts their specs stated. Ten of the 12 misses came from one request, the borrowing history, whose specs never asked for the copy number that the hidden tests use to tell items apart. Leave that request out and the score is 161 of 163.

With a plan, the builds passed no fact that the others missed, and lost four. All four have the same cause. The spec had open questions, the plan turned them into conditions, and the build obeyed. One plan read: "**Blocked on Open question 1.** Add the 'someone is waiting' check." The fresh session left that rule out and said so. Without a plan, the agent met the same question, made a guess, listed it in its report, and happened to guess what the requester wanted.

Which of the two you prefer depends on the cost of a wrong guess. The plan put the question where a person could answer it, and in this test nobody was there.

### The plan did keep the change where it said

Of the branches built with a plan, 19 of 24 matched it. The builds without a plan were compared with the plan they had never seen, and 4 of 24 matched. In 12 of the 20 that didn't, only test or doc files differed, often just by name. Leaving out tests and docs, 8 of the 24 differed without a plan and 3 with one. The amount of application code was about the same, 58 and 56 changed lines per build, leaving out the stray folder.

With a plan you know before the build which files will change, and you can hold the finished branch to it.

### What the check found

It flagged five of the 24 plan builds:

| What it printed | What was going on | After one round of feedback |
|---|---|---|
| A rule with no new test | The rule was blocked on an open question and never built | The agent built it, on a guess that matched the hidden test |
| 25 files not in the plan | A copy of the app, left from the agent's own test experiment | Still there: the agent asked a person to decide |
| A planned file not touched | The step that needed it was blocked, so a rule wasn't built | Still blocked, and the agent fixed a different bug it noticed |
| A rule with no new test | Built, but deliberately not tested until a question is answered | Still untested, with the reason now in the plan |
| Two planned paths not touched | A false alarm: the plan said "no change" next to them | Nothing to fix |

In the stray-folder case, the first agent had tried to delete the copy, and this test's permission setup refused the command.

Feeding the output back added one passed fact in 234. That one came with a catch, because the script's line pushed the agent into answering a question that belonged to the product owner. It wrote the guess into the plan and asked for confirmation.

The second look cost more and added no passed fact. It did change application code in 5 of 24 builds. One of them had treated an amount of `null` as "waive everything". The hidden tests don't cover those cases, so this test can't credit the fixes.

### What the check missed

The plan builds failed 15 facts that their specs stated, ten of them in the borrowing history. The check pointed at two of the 15.

The worst miss is a build whose overdue list leaves out the late fees that are still building up. The agent wrote a test for that rule, marked it as skipped, and put the rule's number beside it. The script saw the number and reported that the branch matched its plan. If you adopt the check, have your test run list skipped tests too (`python -m pytest -rs` does), and treat each one as an open item.

### Agents edit the plan a lot

In 18 of 24 builds the agent changed `plan.md`, as it had been told to if it departed from it. None of those edits removed a mismatch that the script would otherwise have found. In 14 of the 18, according to the AI writing agent's labels, the edit recorded an answer to an open question that no person had given. Read those lines first in review.

Two builds also edited `spec.md`, one of them to add a rule of its own. The published script prints a note for both files. The version used in the test printed it only for the plan.

### What this does and doesn't show

- The specs were detailed, about 2,300 words for a small change. A plan may do more where the spec is thin, or where the codebase is too big to take in at once. This app has about 670 lines of code.
- Nobody reviewed or corrected the plans. Anthropic's course has the engineer do exactly that, and this test says nothing about what it's worth.
- It's one small model with two builds per request, so a gain or loss of a few points could hide in these intervals.
- The app, requests, facts, tests and script were written for this series by an AI agent, with no human review.
- The script changed twice. Before the feedback runs it learned to skip files marked "(no change)", after one plan listed six such lines. After the runs it learned the spelling that caused the false alarm. On all 77 saved branches, the published version differs from the tested one only for that plan.

To run it yourself, sign in with your own account (`claude`, then `/login`) and use the [lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc). All 113 runs, with the pilot and the labeling, came to $3.97 at list price.

## When to use it and when not

Write a plan when the change touches several files and somebody other than its author has to approve it, when the work will be split over sessions or people, or when an auditor may ask who agreed to what.

Don't write one to get better code out of a spec that's already detailed. In this test it bought none, and it doubled the cost. The extra three cents matter less than the extra reading: the plans averaged 1,233 words, on top of specs of about 2,300.

Skip it for a fix you could describe in a sentence. [Coding Agents in Practice Part 2](/blog/claude-code-workflow/) found that planning first added 62% to the cost of small bug fixes, with no clear gain.

Before you approve a plan, search it for "blocked" and "until". Every hit is a question that somebody has to answer before the build starts. With nobody there to answer, the agent will either leave the step out or make up an answer.

## Setup checklist

1. Commit the template below as `changes/TEMPLATE/plan.md`, next to the one for the intent.
2. Add the script as `tools/plan_check.py`. It needs Python and git, nothing else (tested on Python 3.12).
3. Tell your agent about the one convention the script relies on. For Claude Code, that's a line in `CLAUDE.md`:

```markdown
When you build a change from `changes/<id>/`, follow its `plan.md`. Put the numbers of the spec rules a test proves in a
comment next to it (`# R3, R4`). If you have to depart from the plan, edit `plan.md` in the same change and say why.
```

4. If you plan in Claude Code's [plan mode](/blog/claude-code-workflow/), ask Claude to save the approved plan in the change folder. As of version 2.1.353, plan mode keeps its own file in `~/.claude/plans`, or in the one folder you set with [`plansDirectory`](https://code.claude.com/docs/en/settings-reference).
5. Run the script on your next change, before you open the pull request. Commit first, because it compares commits.
6. Add the CI job once the script has been right a few times.

The template, written for this series:

```markdown
# Plan: <title>

Spec: changes/<id>/spec.md
Status: draft            <!-- draft or agreed; the merge is the agreement -->

## Files
<!-- Every file that will be changed, added or deleted. One per line, path first, in backticks.
     A rename is two lines. A path that ends in / covers the folder. -->
- `<path>` (<change, new or delete>): <what changes in it>

## Order of work
<!-- Each step leaves the tests passing. Could one of them ship by itself? Then give it its own plan. -->
1. <step> (<rule numbers>)

## Proof
<!-- Every rule in the spec, one per line. If a rule needs no new test, write "no new test" and the reason. -->
- <rule number>: <test file and test name>

## Risks
- <what could break, and how you would notice>

## Not in this change
- <something nearby that stays as it is>
```

The drift check, `tools/plan_check.py`:

```python
"""Compare a branch with its plan: python3 tools/plan_check.py changes/<id> [base branch]"""
import re
import subprocess
import sys
from pathlib import Path

TEST_FILE = re.compile(r"(^|[/._-])tests?[/._-]|[._-]spec\.", re.I)
ID = re.compile(r"(?<![A-Za-z0-9])R\d+(?![A-Za-z0-9])")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout.decode(errors="replace")


def section(text, name):
    found = re.search(rf"^## {name}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found[1] if found else ""


def main(folder, base="origin/main"):
    own = Path(folder).as_posix() + "/"
    plan, spec = (Path(folder, name).read_text(encoding="utf-8") for name in ("plan.md", "spec.md"))
    listed = re.findall(r"^\s*[-*] +`([^`]+)`(.*)", section(plan, "Files"), re.M)
    proof = section(plan, "Proof")
    planned = {p for p, note in listed if not p.startswith(own) and not re.match(r"[^:]*:?\s*no change", note)}
    required = set(re.findall(r"^#+ +(R\d+)\b", spec, re.M))
    if not planned or not required:
        sys.exit("Nothing to check: no files listed in plan.md, or no R1, R2... headings in spec.md.")
    diff = ["diff", "--no-color", "--no-ext-diff", f"{base}...HEAD"]
    names = git(*diff, "--no-renames", "--name-only", "-z").split("\0")       # a rename is two paths
    changed = {p for p in names if p and not p.startswith(own)}
    folders = tuple(p for p in planned if p.endswith("/"))      # "docs/api/" covers everything below it

    tested, in_test = set(), False                              # ids on lines this branch adds to test files
    for line in git(*diff, "-M", "-U0").split("\n"):
        if line.startswith("+++ "):
            in_test = bool(TEST_FILE.search(line[4:]))
        elif line.startswith("+") and in_test:
            tested |= set(ID.findall(line))
    excused = {i for line in proof.splitlines() if "no new test" in line.lower() for i in ID.findall(line)}
    report = {
        "Changed, but not in the plan": {p for p in changed - planned if not p.startswith(folders)},
        "In the plan, but not changed": {p for p in planned - changed
                                         if not (p in folders and any(c.startswith(p) for c in changed))},
        "Requirement not in the plan's Proof section": required - set(ID.findall(proof)),
        "Requirement that no new test names": required - tested - excused,
    }
    edited = set(git(*diff, "--diff-filter=M", "--name-only", "-z").split("\0"))
    for name in sorted(edited & {own + "plan.md", own + "spec.md"}):
        print(f"Note: this branch edits {name}. Review that edit too.")
    for title, items in report.items():
        for item in sorted(items, key=lambda i: (len(i) * title.startswith("Req"), i)):     # R2 before R10
            print(f"{title}: {item}")
    if any(report.values()):
        sys.exit(1)
    print("The branch matches its plan.")


if __name__ == "__main__":
    main(*sys.argv[1:])
```

Run it from the top of the repository:

```bash
python3 tools/plan_check.py changes/cr01 main
```

It exits with 0 when the branch matches and 1 when it doesn't. The listing was tested exactly as printed on 35 small repositories, with renamed, deleted and nested files, names with spaces, an empty diff, and this template filled in and left blank.

This GitHub Actions job runs it on each pull request, as part of CI (continuous integration, the automated checks before a merge). It assumes that the branch is named after the change folder (`cr01`), and it passes with a notice when there is no plan, so treat it as a reminder. [Part 10](/blog/approval-gates-agents/) covers gates that hold. Its shell step was tested in a local clone; the workflow itself wasn't run on GitHub.

```yaml
name: plan check
on: pull_request
permissions:
  contents: read
jobs:
  plan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0      # the script needs the branch point, not only the last commit
      - name: Compare the branch with its plan
        env:
          CHANGE: ${{ github.head_ref }}
          BASE: ${{ github.base_ref }}
        run: |
          if [ ! -f "changes/$CHANGE/plan.md" ]; then
            echo "::notice::No changes/$CHANGE/plan.md, so there is nothing to compare."
            exit 0
          fi
          python3 tools/plan_check.py "changes/$CHANGE" "origin/$BASE"
```

### For a team of three to five

Skip the separate merge for the plan, the CI job and the status line. Let the agent write `plan.md` on the branch, read its "Files" list and its risks before you let it build, and run the script once before you open the pull request. If even that feels like too much, keep the list of files and compare it with `git diff --stat` yourself. That would have caught the stray folder above.

## In the real world

- The [course lesson on plans](https://academy.claude.com/courses/ai-native-sdlc-playbook/plan-mode) has an engineer give Claude the spec, correct the plan, and commit it as `plan.md`, so that the review can check the diff against it. It suggests tracking how often the merged diff still matches the committed plan, and gives no figures.
- [GitHub Spec Kit](https://github.com/github/spec-kit) splits the job in two: `plan.md` for the technical approach and `tasks.md` for the steps. Its [converge command](https://github.com/github/spec-kit/blob/main/templates/commands/converge.md) asks the agent to compare the code with the spec, the plan and the tasks, and one of its four labels is `unrequested`. A model makes that comparison, so it can judge behavior, which a script can't, and it can also be wrong. Spec Kit was not run for this article.
- [From Plan to Action](https://arxiv.org/abs/2604.12147) (2026) studied 21,120 bug-fixing runs by four models in one agent, under eight settings: a standard plan, no plan, and six variations of the standard plan. Its plans are generic instructions (find the bug, reproduce it, patch, validate), so they're closer to a checklist than to a `plan.md`. Success dropped for all four models without the plan, though only slightly for two of them, and an incomplete plan did more harm than none.
- [Plans They Abandon, Reports They Author](https://arxiv.org/abs/2609.12205) (September 2026) looked at 2,646 real developer sessions in which the agent had stated a plan. On average the agent dropped 27.7% of its stated steps. How far it strayed had no measurable link with whether the developer later corrected its code (odds ratio 1.00, 95% interval 0.74 to 1.35). Drift is a reason to look, then, and no proof of a defect.

## Common misconceptions

- **"A plan makes the agent write better code."** Here the builds with a plan met no rule that the builds without one missed. The spec had already settled what could be settled.
- **"If the branch matches the plan, the change is right."** The check compares names and numbers. Two builds skipped the test for a rule they hadn't finished, and the check counted both rules as tested, because the skipped tests still carried their numbers.
- **"Drift means the agent did something wrong."** Sometimes the plan was wrong. In a study of 2,646 sessions, how far the agent strayed said nothing about whether its code needed correcting.
- **"The agent shouldn't be allowed to edit the plan."** Then every departure becomes a silent one. Let it edit, in the same change, and have a person read the edit.

## Key takeaways

- A spec says what must be true. A plan says which files change, in what order, and what proves each rule.
- With a detailed spec, a plan added no correctness in this test and doubled the cost: 83% of hidden tests passed against 85% without one.
- A plan makes the result checkable. 19 of 24 branches matched theirs, and a 60-line script found the rest in well under a second each.
- The script compares names and numbers. It can't tell whether the code is right, and a skipped test gets past it.
- Look for "blocked" in a plan before you approve it. An open question left there becomes a missing rule or a guess.
- When the branch and the plan disagree, decide which one is wrong, and fix it in the same pull request.

## What's next

The check in this part counts a rule as covered when a test carries its number, which says nothing about the test. [Part 7](/blog/verifying-agent-code/) takes the tests from these same branches, breaks the code underneath them on purpose, and counts how many notice.

## Further reading

- [Claude Code plan mode as the default starting point (Claude Academy)](https://academy.claude.com/courses/ai-native-sdlc-playbook/plan-mode): the matching lesson of Anthropic's free course, with its own sample plan.
- [Choose a permission mode (Claude Code docs)](https://code.claude.com/docs/en/permission-modes): how plan mode works and how you approve a plan.
- [Settings reference (Claude Code docs)](https://code.claude.com/docs/en/settings-reference): `plansDirectory`, which decides where plan mode saves its files.
- [git diff (Git documentation)](https://git-scm.com/docs/git-diff): what `base...HEAD`, `--no-renames` and `-z` do in the script.
- [Working in small batches (DORA)](https://dora.dev/capabilities/working-in-small-batches/): why size matters, and how to split work.
- [From Plan to Action: How Well Do Agents Follow the Plan? (Liu et al., 2026)](https://arxiv.org/abs/2604.12147): eight plan variants over 21,120 runs.
- [Plans They Abandon, Reports They Author (Kraishan and Jitkajornwanich, 2026)](https://arxiv.org/abs/2609.12205): how real sessions depart from what the agent said it would do.
