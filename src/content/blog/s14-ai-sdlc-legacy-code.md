---
title: "Legacy Code and Monorepos: Do Repo Maps Help Coding Agents?"
description: "How to use coding agents in old, large codebases: maps, area notes, characterization tests and small slices, measured on 529,000 lines of SymPy."
slug: "ai-sdlc-legacy-code"
category: "software-delivery"
tags: ["software-delivery", "agents", "evals", "cost", "claude-code"]
series: "ai-native-sdlc"
seriesOrder: 14
pubDate: 2027-01-27
---

## TL;DR

Old and large codebases are hard for coding agents because the facts they need were never written down. This part covers how to start safely, with a map of the repository, notes in each folder, tests that record today's behavior, and small changes. It measures the map and the notes in 120 runs of Claude Haiku 5.5 on eight real bug fixes in SymPy, 529,000 lines of Python. On SymPy as it is, a map changed nothing, because the model already knew where everything was: its first tool call named a correct file in 72 of 72 runs. With the folders renamed to codes, a map cut the tool calls needed to reach a correct file from 4.8 to 2.2. It didn't resolve more issues (21 of 24 against 22 of 24). This is one repository and one small model, and the file names were left unchanged, so treat the sizes as a guide.

## Why it matters

Rename the folders of a famous codebase, and a coding agent looks for them anyway. In 24 runs out of 24, Claude Haiku 5.5 opened with a path it remembered, such as `sympy/simplify/cse_main.py`, in a copy where that folder no longer existed.

It recovered by searching, and it fixed most of the bugs. But public benchmarks and demos run on public repositories, which models have seen. A company's twelve-year-old billing system is not one of them, so the agent starts there with less than the demos suggest.

The standard advice is to write the agent a map. This part tests that advice. It also covers something no map can do, which is tell the agent whether strange behavior is a bug.

[Agentic AI Part 8](/blog/coding-agents/) tried a map on small libraries and saved about one step. [Coding Agents in Practice Part 3](/blog/claude-md-memory/) measured house rules in a 1,170-line project, and [Part 7](/blog/claude-code-subagents/) measured search subagents. This part uses code that is large, and then makes it unfamiliar.

## The intuition

Picture a courier on their first day in an old city. The streets were laid out over centuries, two of them share a name, and some doors are painted shut. A city map on the van's dashboard tells you which district to drive to. It doesn't tell you that this building's bell is broken and you should use the side gate.

A repo map is the city map, and notes kept inside each folder are the sticky notes by each door. Tests are how you find out that you delivered to the right flat. A courier who grew up in the city doesn't need the map at all, and the demo shows the same with a model.

The analogy breaks in one place. A courier has to look at a map or drive around, but a coding agent can search every street at once with `grep`. So a map saves an agent less than it saves a person.

## Why old and large code is harder

In a large codebase the right file is hard to find. In an old one, the reasons for the code may no longer be written anywhere.

| What makes it hard | What the agent does about it | What you can supply |
|---|---|---|
| Names repeat across areas | Greps, gets many hits, opens the wrong file | A map, or a language server |
| The full test suite is too slow | Runs everything and waits, or runs nothing | The exact command for each area |
| Strange behavior that customers rely on | "Fixes" it | Tests that record today's behavior |
| Two ways of doing one thing | Copies the nearest one | A line saying which is current |
| Generated or vendored files | Edits them, and the next build undoes it | Deny rules and the generator command |
| The reason for a rule left with its author | Guesses | An owner to ask |

### Choosing a safe first area

Anthropic's [path article](https://claude.com/resources/articles/the-path-to-an-ai-native-sdlc-where-and-how-to-start) calls decades-old code "the hardest case we see" and says not to start on your most fragile system. It suggests a small task: test coverage, on-call triage or one migration.

Four questions help you choose:

- Can you test this area alone in about two minutes? The same article uses two minutes as the point where you should look for a faster subset.
- How many other areas import it? Fewer callers means a mistake travels less far.
- Is someone on the team able to say what it should do?
- Can a bad change be reverted without touching data?

## Giving the agent its bearings

Anthropic's [large-codebase guide](https://code.claude.com/docs/en/large-codebases) has settings for this, and its [companion article](https://claude.com/resources/articles/how-claude-code-works-in-large-codebases-best-practices-and-where-to-start) from May 2026 describes the pattern: a lean root file, notes in each folder, test commands per folder, and search by symbol. [Coding Agents in Practice Part 3](/blog/claude-md-memory/) covers how CLAUDE.md files load.

### What goes in a repo map

A repo map is one page at the root that says what lives where. Four things earn a line:

- each top-level folder, with one sentence on what it is for;
- how many other folders use it, which tells you how far a change there can reach;
- the two or three files most code imports from it;
- the rule for finding and running the tests of one area.

Most of that can be computed, so a script should write it. A generated map can be rebuilt in CI and compared with the committed copy, so it can't go stale unnoticed. Leave out class lists and anything a search would answer in one step.

### Notes per area, and when they load

Each area then gets its own CLAUDE.md with what the code can't say by itself: which test file covers which module, how long it takes, which of two similar classes is current, and what not to touch. It loads only when the agent works there, so twenty areas don't cost twenty files of tokens on every request.

The loading rule has a catch. The docs say a folder's file loads when Claude reads, writes or edits a file there, and that a shell command counts as a read if it views one file with no pipes or redirects. A small probe for this article put a code word in `billing/CLAUDE.md` and asked Haiku 5.5 to look at `billing/` in seven ways, one session each:

| How the agent looked | Did the folder's notes load? |
|---|---|
| Read tool on one file | Yes |
| `sed -n '1,5p' billing/rates.py` | Yes |
| `grep -n 'def' billing/rates.py` | Yes |
| `grep -rn 'def' billing/` | No |
| `grep -n 'def' billing/rates.py \| head -5` | No |
| `cat billing/rates.py billing/tax.py` | No |
| `cd billing && grep -n 'def' rates.py; sed ...` | No |

That matches the docs, and it matters because agents like to chain commands. In the demo below, the notes arrived before the agent's first edit in only 11 of 24 runs. If a note must be seen early, put it in the root file.

### Generated and vendored code

Generated code is written by a tool, and vendored code is someone else's library copied into your repository. An edit to either is lost at the next build or upgrade. Deny rules keep Claude's file tools out of them, and the docs recommend committing those rules in `.claude/settings.json`. The guide also states the limit: a Bash search such as `grep -r` over a folder still prints matches from denied files. So the notes should also name the generator command, so the agent knows what to run instead.

### Search by symbol

`grep` finds text. A language server, the program behind "go to definition" in your editor, finds the symbol itself, which helps when many classes have a method with the same name. Claude Code gets this from [code intelligence plugins](https://code.claude.com/docs/en/plugins/code-intelligence): you install the server binary (for Python, `pyright-langserver`) and the plugin, `/plugin install pyright-lsp@claude-plugins-official`. The plugin also reports type errors after each edit. The docs note that it doesn't run in cloud sessions. This article's demo did not use one.

## Changing behavior nobody remembers

Once the agent has found the code, someone has to decide whether what it does today is a bug.

### Record first, then change

Michael Feathers calls the answer [characterization tests](https://michaelfeathers.silvrback.com/characterization-testing): tests that "document your system's actual behavior, not check for the behavior you wish your system had". You run the old code, write down what it returns, and fail any later change that returns something else.

This suits an agent, because the work is repetitive and easy to check. The test below records 244 cases of an old late-fee function, across a month end and including inputs nobody planned for:

```python
import itertools, json, os
from datetime import date, timedelta
from pathlib import Path
from old_fees import late_fee

SNAPSHOT = Path(__file__).with_name("fees_snapshot.json")
DUE = date(2026, 2, 27)                       # the range crosses a month end
CASES = itertools.product(range(-1, 60), ["book", "dvd", "", None])

def test_late_fee_matches_snapshot():
    got = {f"{days},{kind}": late_fee(DUE, DUE + timedelta(days), kind)
           for days, kind in CASES}
    if os.environ.get("RECORD"):
        SNAPSHOT.write_text(json.dumps(got, indent=0))
    want = json.loads(SNAPSHOT.read_text())
    assert {k: (want[k], got[k]) for k in want if want[k] != got[k]} == {}
```

Run it once with `RECORD=1` on the untouched code and commit the snapshot by itself. In the next pull request the agent may change `old_fees.py` and may not change the snapshot. If a difference is intended, it gets its own commit, approved by whoever owns the rule. [Part 7](/blog/verifying-agent-code/) covers how to protect test files from the agent that has to pass them.

### Replace it in slices

![Flowchart of one loop. Pick one small, tested area; map the repository and note the area; pin behavior with tests; change one slice. If old and new disagree, the owner decides whether it is a bug or behavior someone relies on, and the slice is changed again. If they agree, merge a small pull request and return to pinning behavior for the next slice.](/diagrams/s14-legacy-loop.svg "One slice at a time: the tests recorded in step three decide whether the new code may replace the old.")

Martin Fowler's [strangler fig](https://martinfowler.com/bliki/StranglerFigApplication.html) is the pattern for replacing a system this way: new code grows beside the old, behavior moves over a piece at a time, and the old part is removed when nothing calls it. The cost is temporary code that lets both run together, which Fowler argues is outweighed by lower risk and earlier value.

For a mechanical change in hundreds of places, split by owner. Google's [chapter on large-scale changes](https://abseil.io/resources/swe-book/html/ch22.html) gives the reason in one comparison: finding the cause of a failure in a 25-file change is straightforward, and in a 10,000-file change it is like looking for a needle in a haystack. Agents make the edits cheap, which leaves review as the limit. So sort the work for the reviewer: a hundred identical edits can share one explanation, and each odd one needs its own look.

### When the change crosses services

A change to a shared type or an API can't land everywhere at the same moment. [Parallel change](https://martinfowler.com/bliki/ParallelChange.html), also called expand and contract, does it in three steps: add the new form beside the old, move each caller, then remove the old. Each step is safe to deploy alone.

The docs advise giving the agent the shared edit and its call sites in one session, and planning before editing, so the decisions stay consistent. So plan once, in a session that can see every side (`claude --add-dir ../shared` adds a second folder or repository), then ship the plan as several pull requests.

## Try it

Does a map help an agent in a codebase too big to read? The demo, written for this article by the AI writing agent, uses [SymPy](https://github.com/sympy/sympy), a Python library for symbolic math: 529,000 lines of source in 875 files and 40 folders, plus its tests. It ran on Claude Code 2.1.353 with `claude-haiku-5-5` at default effort, headless on a subscription login, with the sandbox on and no network.

### The setup

Eight tasks, each a real SymPy fix from October to December 2026 that was undone, with the issue rewritten as a user report. Each touches a different area. Hidden tests decide: the ones the real fix made pass must pass, and the ones that passed before must not break. The tasks come from the harder set built for Coding Agents in Practice, and an AI agent wrote the issue texts, with no human review. For this article, three issues lost a line that named the test files to run, because finding them is part of what notes are for. One issue still imports a function by its full module path.

| Arm | What the agent gets |
|---|---|
| No map | The repository with its own agent instructions removed |
| Map | A 49-line CLAUDE.md at the root, written by the script in the checklist (its tie-breaking was made stable afterwards) |
| Map and area notes | The map, plus a CLAUDE.md in each of the 22 areas with 5,000 or more source lines |

The area notes were written by 22 Haiku sessions that were told only the folder's name, working on a copy with all eight fixes undone. The AI writing agent checked them for hints about the eight bugs and found none.

### A second round, with the street signs removed

The first transcripts showed a flaw in the plan. Asked about a bug in `cse()`, Haiku with no map opened `sympy/simplify/cse_main.py` in its first call. The model already knew where things were, which it wouldn't in a company's private code.

So the AI writing agent added a second round after seeing the first few runs. It renamed SymPy's 40 folders to codes (`simplify/` became `m20/`), fixed the imports, and removed the docs. File and function names stayed. The two arms were no map and map, with three runs of each task per arm, as in round one. Each renamed task was checked the same way: the hidden tests fail before the real fix and pass after it. This is the case Anthropic's large-codebase article recommends a map for: "when the directory structure doesn't do the work".

### Round one: a repository the model already knows

Intervals for success are 95% Wilson intervals. The others come from resampling the eight tasks.

| Measure (24 runs per arm) | No map | Map | Map and area notes |
|---|---|---|---|
| Issues resolved | 18 (75%, 55 to 88) | 20 (83%, 64 to 93) | 19 (79%, 60 to 91) |
| First tool call hit a file the real fix changed | 24 of 24 | 24 of 24 | 24 of 24 |
| Source files named per run | 2.5 | 2.4 | 2.4 |
| Tool calls per run | 20.4 | 18.2 | 14.5 |
| Input tokens per run | 956,000 | 851,000 | 630,000 |
| Runs stopped at the 20-minute limit | 2 | 1 | 0 |

The map had nothing to improve, because the first call was already right. Success didn't separate the arms either: the intervals overlap almost completely, and all 15 misses fell on three of the eight tasks.

The area notes did make a difference. Against no map, runs used 34% fewer input tokens (95% interval over tasks: 9% to 51%) and 29% fewer tool calls (12% to 42%). Leaving out any one task keeps the token saving between 25% and 40%. Against the map alone the saving was 26% (8% to 42%), so the map isn't the cause. Cost fell 20% (11% to 30%), leaving out the three timed-out runs, which report no cost.

The cheaper runs weren't better ones. On the two hardest tasks for wrong answers (`cse` and `Mod`), runs with notes resolved 1 of 6, against 2 of 6 with no map and 3 of 6 with the map alone. The notes also often came late. Applying the docs' loading rule to the logged commands, they loaded in 20 of 24 runs, but before the first edit in only 11, because Haiku often chained its searches into one command.

### Round two: the same code with the folder names removed

| Measure (24 runs per arm) | No map | Map |
|---|---|---|
| Issues resolved | 22 (92%, 74 to 98) | 21 (88%, 69 to 96) |
| First tool call used a folder that no longer exists | 24 of 24 | 6 of 24 |
| Tool calls to the first correct file | 4.8 (4.1 to 5.6) | 2.2 (2.0 to 2.4) |
| Source files named per run | 3.2 | 2.5 |
| Tool calls per run | 25.1 | 21.3 |
| Input tokens per run | 1,291,000 | 1,145,000 |

![Bar chart in two panels. Tool calls to the first correct file: in SymPy as it is, 1.0 for no map, map, and map plus area notes; with folders renamed, 4.8 without a map and 2.2 with one. Input tokens per run in thousands: in SymPy as it is, 956 without a map, 851 with a map and 630 with a map plus area notes; with folders renamed, 1,291 without a map and 1,145 with one. Error bars for tokens are wide and overlap.](/diagrams/s14-map-effect.svg "Both rounds, means over eight tasks with 95% intervals (Claude Haiku 5.5, 24 runs per bar).")

Here the map helped. Runs reached a correct file in 54% fewer tool calls (47% to 61%), and that figure stays between 51% and 56% whichever task is left out. Without a map, a typical run tried the remembered path, saw the error, listed the folder, then found the file by name.

That saved two or three calls out of about 25. Whole runs took 15% fewer calls (3% to 26%) and cost 11% less (5.5% to 16%, leaving out one run that timed out with no cost reported). The 11% drop in input tokens could be chance (27% fewer to 5% more), and success showed no clear difference.

Even with the map loaded, 6 of 24 runs opened with the old path.

### What this does and doesn't show

A map helped the agent find its way when neither its memory nor the folder names could. Notes about each area made runs cheaper, even in a repository the model knows. Neither made the fixes measurably more correct. All 20 unsolved runs across both rounds had edited the right file, and the change was wrong, incomplete or still too slow.

This is one Python library and one small model, with eight tasks that earlier calibration runs had mostly solved, so there was little room for success to rise. Renaming hid the folders but not the file names, and a model has seen neither in private code. The rounds ran one after the other, so compare arms within a round, not across them. Area notes were not tested in round two.

The 149 runs, including probes and note writing, had a combined list-price estimate of $4.39, not a charge, with nothing logged for the four runs that hit the time limit without finishing. The 22 notes files cost $0.57 of that. At about $0.006 saved per run, they pay for themselves after about 95 runs, so start with the areas you work in most. The tasks, scripts and results are in [the lab code for this series](https://github.com/vidyalai-in/vidyalai/tree/main/code/ai-native-sdlc); run them with your own login (`claude`, then `/login`) or your own API key, which is then billed.

## When to use it and when not

- Write a map when the folder names don't explain themselves, or when the code is private and large.
- Skip the map for a well-known open-source project, where round one found no benefit you could measure.
- Write area notes where work is frequent, and put the exact test command first. They gave the biggest saving in the demo, 34% fewer input tokens.
- For correctness, spend the effort on characterization tests and on an owner who can answer questions.
- Use a snapshot test before any change to code whose behavior nobody can explain. Fix times and random values first, or the snapshot will fail at random.
- In a migration, finish one slice first, including review and release, and use what it cost to plan the rest.
- Hold off on a system that has no tests, no owner and no way to undo a change. Fix one of those first.

Measure your own map before you trust it. [Part 8](/blog/agent-config-evals/) shows how to test a change to the agent's setup on a fixed set of tasks.

## Setup checklist

Flags and settings below were checked against the docs pages in Further reading, as of Claude Code 2.1.353 (December 2026).

1. Pick the first area with the four questions above, and write down who owns it.
2. Time its tests. If they take more than two minutes, find the subset that covers the files you plan to change.
3. Generate the map with the script below, and commit the result. Import it from the root CLAUDE.md with a line that says `@docs/repo-map.md`.
4. Write notes for the first area only. Ask the agent for a draft, then have the owner correct it.
5. Keep the file tools out of generated and vendored code, in `.claude/settings.json` at the repository root:

```json
{
  "permissions": {
    "deny": [
      "Read(./**/vendor/**/*)",
      "Edit(./**/*_generated.py)"
    ]
  }
}
```

6. Record a snapshot of the behavior you are about to touch, and commit it alone.
7. Check that the notes load, with `/context all` after Claude has opened a file in the folder.

The template for this part is the map generator. It uses only the standard library, and it wrote the map in the demo:

```python
"""Write a one-page map of a Python package in Markdown. Usage: python repo_map.py PACKAGE > docs/repo-map.md"""
import ast
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

pkg = Path(sys.argv[1])
name = pkg.name
lines, files, users, hits = Counter(), Counter(), defaultdict(set), Counter()


def area_of(path):
    parts = path.relative_to(pkg).parts
    return parts[0] if len(parts) > 1 else None


for path in sorted(pkg.rglob("*.py")):
    area, text = area_of(path), path.read_text(errors="replace")
    if area is None or "tests" in path.parts:
        continue
    files[area] += 1
    lines[area] += text.count("\n")
    for mod in set(re.findall(rf"^\s*(?:from|import) {name}\.([\w.]+)", text, re.M)):
        top = mod.split(".")[0]
        hits[mod] += 1
        if top != area:
            users[top].add(area)


def purpose(area):
    init = pkg / area / "__init__.py"
    doc = ast.get_docstring(ast.parse(init.read_text())) if init.exists() else None
    return " ".join((doc or "(no docstring)").split("\n\n")[0].split())[:110]


print(f"# Map of `{name}/` (generated by repo_map.py, don't edit)\n")
print(f"{sum(files.values())} source files, {sum(lines.values()):,} lines, {len(files)} areas.")
print(f"Tests sit next to the code: `{name}/<area>/tests/test_<module>.py`.")
print("Run only the test files for what you change: `python -m pytest -q <test file>`.")
print("The full suite is slow, so don't run it.\n")
print("| Area | Lines | Used by N areas | What it is | Most imported modules |\n|---|---|---|---|---|")
for area, n in sorted(lines.items(), key=lambda x: (-x[1], x[0])):
    mods = [m for m in sorted(hits, key=lambda m: (-hits[m], m))    # ties by name, so reruns match
            if m.startswith(area + ".") and (pkg / m.replace(".", "/")).with_suffix(".py").exists()]
    top = ", ".join(f"`{m.split('.', 1)[1].replace('.', '/')}.py`" for m in mods[:3]) or "-"
    print(f"| `{area}/` | {n:,} | {len(users[area])} | {purpose(area)} | {top} |")
```

Run it from the repository root, for example `python repo_map.py sympy > docs/repo-map.md`. In CI, `python repo_map.py sympy | diff docs/repo-map.md -` fails when the map is out of date. The script expects one Python package with a folder per area and tests in `tests/` folders, so change those two rules if yours differ.

### For a team of three to five

Skip plugins, skills per folder and central ownership of conventions, which solve problems that start with many teams. Do two things: write one notes file for the area you are changing, with its exact test command, and record a snapshot test before the first edit. Give both to one person.

## In the real world

SymPy, the library in this demo, already carries instructions for agents. Its [AGENTS.md](https://github.com/sympy/sympy/blob/master/AGENTS.md) (imported by a one-line CLAUDE.md) spends most of its length on pull requests: disclose AI use, have a person review all code, start an AI-opened title with a robot symbol. It has no map of the folders and no per-area test commands. The demo removed both files, so no arm had them.

Block describes much larger work. In an [interview published by Anthropic](https://claude.com/resources/articles/how-block-orchestrates-claude-fable-across-thousands-of-pull-requests), its head of AI capabilities, Bradley Axen, says one migration might merge a thousand pull requests, with a large model planning and smaller ones making the edits. He also says people decide every merge to main and every production deploy, and that two humans approve a deploy. These are the company's statements about itself, and it gives no failure or revert figures.

Anthropic's [modernization guide](https://claude.com/resources/articles/how-to-prepare-for-ai-driven-code-modernization-projects), written from its own customer projects, puts the preparation before the code: agree on the target, on a "certificate" (the checks each change must pass without a person in the loop), and on which changes get a light review. For a system that must stay up, it describes working from the leaves inward, one partition at a time, with CI stopping new commits from undoing a finished partition.

Independent evidence on maps is weaker than the advice suggests. [A 2026 study](https://arxiv.org/abs/2602.11988) ran several agents with and without context files such as AGENTS.md. The files did not generally improve success and raised cost by over 20% on average. The authors also measured how many steps an agent took to reach a file the real fix changed, and found that the files didn't meaningfully shorten it. Round one here agrees with that. When they deleted all other documentation, files written by a model raised success by 2.7% on average. A [smaller study](https://arxiv.org/abs/2601.20404) of 124 pull requests in 10 repositories points the other way on speed: having an AGENTS.md was associated with a 29% lower median run time.

## Common misconceptions

- **"A big repository always needs a map."** It depends on whether the agent already knows the layout. The map changed nothing in SymPy as it is, and more than halved the search once the folders were renamed.
- **"If it works on open source, it will work on our code."** The model had SymPy's paths memorized, and used them in all 24 no-map runs even when they were wrong. Test on your own repository.
- **"Notes in a folder are always read."** A search over the folder or a chain of commands doesn't load them. By the docs' rule, 4 of the demo's 24 runs never did.
- **"A passing snapshot test means the code is right."** It means the code does what it did yesterday, bugs included. An owner still has to say which behavior is correct.
- **"Agents make big-bang rewrites practical."** Review, testing and rollback still limit how much can land at once. Google's chapter describes one migration sent out as more than 700 separate changes a day.

## Key takeaways

- Models can know a famous repository's layout from training. On SymPy the agent named a correct file in its first call in 72 of 72 runs, so judge an agent on your own code.
- When the layout was unfamiliar, a one-page generated map cut the search from 4.8 tool calls to 2.2. It made runs a little cheaper and didn't fix more bugs.
- Notes inside each folder, with the exact test command, cut input tokens by about a third.
- Folder notes load only when the agent opens a single file there, so anything it must know early belongs in the root file.
- In old code, record what it does today before you change it, then replace it one small slice at a time.

## What's next

The practices in this series now need people to own them. [Part 15](/blog/ai-sdlc-rollout/) covers who does what, how to run a 30-day pilot with one team, and how many pull requests it takes before a change in your numbers means anything.

## Further reading

- [Set up Claude Code in a monorepo or large codebase (Claude Code docs)](https://code.claude.com/docs/en/large-codebases): per-folder CLAUDE.md files, read deny rules, sparse worktrees and cross-package changes.
- [How Claude remembers your project (Claude Code docs)](https://code.claude.com/docs/en/memory): when a subfolder's CLAUDE.md loads.
- [Edit tool behavior (Claude Code docs)](https://code.claude.com/docs/en/tools-reference#edit-tool-behavior): which shell commands count as viewing a file.
- [Code intelligence plugins (Claude Code docs)](https://code.claude.com/docs/en/plugins/code-intelligence): language servers by language, and how to install them.
- [How Claude Code works in large codebases (Anthropic, May 2026)](https://claude.com/resources/articles/how-claude-code-works-in-large-codebases-best-practices-and-where-to-start): the vendor's patterns, including codebase maps.
- [The CLAUDE.md (Claude Academy, The AI-native SDLC playbook)](https://academy.claude.com/courses/ai-native-sdlc-playbook/claude-md): the matching course lesson.
- [Evaluating AGENTS.md (2026)](https://arxiv.org/abs/2602.11988): the study of context files on SWE-bench and real repositories.
- [Characterization Testing (Michael Feathers, 2016)](https://michaelfeathers.silvrback.com/characterization-testing): tests that record what code does today.
- [Large-Scale Changes (Software Engineering at Google, chapter 22)](https://abseil.io/resources/swe-book/html/ch22.html): how to split one change into thousands of safe ones.
