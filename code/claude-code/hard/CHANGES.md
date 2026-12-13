# Hard task set: change log (harvest, issue rewrites, drops)

Written by the AI agent that built and calibrated this set (no human review). Dates: 2026-12-13.

## Method changes from the brief, and why

1. **Clean reverse-apply was not enough.** With the brief's filters (30-200 source lines, or 2-4 files with at
   least 15 lines), the 9 Agentic AI Part 8 repos have about 190 commits that touch source and tests, but only
   about 15 of them reverse-apply cleanly on HEAD (the libraries changed a lot since). The first harvest gave
   10 candidates. Changes:
   - `harvest.py` now undoes each source file with a 3-way merge (`git merge-file` of HEAD, the commit, its
     parent; like `git revert` restricted to source files) and falls back to `git apply -R --ignore-whitespace
     -C1`. A commit is skipped on any conflict, a renamed/added module, or an effective diff outside 12-220 lines.
     The size filter is applied to the commit's own diff, `gold_diff_lines` is the effective diff on HEAD.
   - Merge commits use the PR title for the subject filter; the fix-word filter was replaced by a skip list
     (refactor, docs, typing, packaging, release, Python-version compat, lint, coverage, typo, cleanup).
   - Part 8's own criteria (fix-word subject, <=2 files, <=40 lines) and its 28 commits are excluded.
   Even so, the 9 repos gave 23 usable candidates, short of 36-44.
2. **Repos added** (cloned into `hard/repos-extra/`, linked from `hard/repos/`; the a08 repos are symlinks,
   untouched): boltons, Python-Markdown, more-itertools, python-tabulate (0 candidates), jmespath.py (0),
   click, pyparsing, sqlglot, dateutil, attrs, rich, then astroid and sympy (shallow clone, 700 commits) in a
   second step when the first 15 repos turned out to be almost all solved (see below). Their tests run with
   `hard/venv-extra` (the a08 venv's packages plus hypothesis, six, markdown-it-py, mdurl, pytz, mpmath and
   the Markdown package metadata for extension entry points); the agent's venv (`/tmp/cc-lab-1000/venv-hard`)
   has the same packages. sympy needs a `sympy/_version.py` (written into every copy) because a git archive
   has no version metadata.
3. **Grader fix: failing subtests.** pytest 9 reports a failing `unittest.subTest` (and sqlglot's
   `validate_all`) as `SUBFAILED(...) <id>` while the parent id can still read PASSED. `tasklib.run_pytest` now
   counts any SUBFAILED id as FAILED. All tasks were rebuilt after this; three tasks gained F2P tests
   (more-itertools-random-range, sqlglot-sqlite-variadic-iif, markdown-attrlist-valueless-attrs). The Part 8
   grader in `a08/scripts/tasklib.py` has the same blind spot (not changed here; none of its 28 tasks was checked).
4. **Issue style, round 2 ("lean").** Round-1 issues (written to be fair) mostly listed every input/output the
   hidden tests check. Claude Haiku 5.5 resolved 40 of 41 round-1 runs. The issues were rewritten for 26 tasks in
   the style of a real report: symptom, one or two reproductions, the expected behaviour as a rule, plus every
   name, signature, exception, message or output format the tests pin that the rule cannot determine. The
   writer checked each F2P assertion against the new text (`tests_check` in issues/lean-*.json). Tasks for
   astroid and sympy were written in this style from the start. This is a deliberate move toward
   SWE-bench-like issues; it is also a choice made after seeing calibration results, which is noted in the report.
5. **Second runs skipped for easy round-1 tasks.** To save runs, the queued second runs of round-1 and lean
   tasks whose first run had passed were skipped (the task's base was hidden while the queue drained, so those
   jobs failed before starting a session; no Claude Code run was started or logged for them).

## Candidates dropped before calibration (with reason)

| candidate | reason |
|---|---|
| toolz 020161bd (peekn), e8989cfa (pipeline) | feature imported at module level by the test file: every test fails at base with ImportError, P2P empty |
| tomlkit ae1b6790 | performance change; the only F2P test fails by timing out |
| mistune bc1f7f3e | performance change; F2P test asserts parse time < 2 s |
| markdown 2eb1b9c4 | performance change; F2P test fails only by timeout |
| markdown b97b56cb (markdown-attrlist-valueless-attrs) | broken base: the 3-way revert left a later fenced_code module importing a constant the revert removed, so fenced_code fails to import (35 visible tests fail); kept the rewritten issue on file but dropped the task |
| attrs 5aa76a44 | `ne` validator imported at module level: 168 F2P, P2P empty |
| attrs 7369ad9f | performance change; F2P tests fail with NameError from the half-revert |
| sqlglot 0f60478b | broken base: the revert left the parser calling a helper that no longer exists, so every `x IN (...)` crashes in every dialect |
| sqlglot c6707fb4 | refactor; the only failing assertion requires removing working quoted-stage support |
| sqlglot 3cca3ea4 | 224 F2P with P2P empty (module-level breakage) |
| sqlglot 976ddf9a, 70c2a840 | per-repo cap of 8 (976ddf9a: most of the change already worked at base; 70c2a840: one assertion) |
| astroid 40e375f6 | broken base: NameError from a name introduced by a later commit |
| sympy 6d2ab111 | performance change, P2P empty |
| sympy 4d9b8994, a402ebfe | per-repo cap of 8 (two more geometry-distance tasks) |
| boltons 1216b467 | kept as one coherent subset (reverse_iter_lines); the other 8 F2P tests (unrelated fixes bundled in the same sweep commit) are in `drop_f2p` |

## F2P tests dropped from grading (kept tasks)

- boltons-reverse-lines-encoding: 8 tests from unrelated fixes in the same sweep commit (cache update, ThresholdCounter, bytes2human, URL password).
- markdown-backtick-unmatched-runs: `test_many_unmatched_openings` checks only speed.
- more-itertools-serialize-generator-methods: `test_serialize_generator_methods_locking` pins private `_lock`/`_iterator` attribute names.
- astroid-stdlib-ext-shadow: `test_can_load_extension_stdlib_name_without_location` pins the signature of the private manager method `_can_load_extension(modname, location)`; the sentence naming it was removed from the issue.
Dropped tests are removed from the visible files and not graded.

## Issue rewrites (other than the round-2 lean rewrites listed above)

- sqlglot-sqlite-variadic-iif: rewritten after the subtest fix made two more tests graded (quoted `"IF"`/`"IIF"` names, the `/* sqlglot.anonymous */` marker).
- markdown-attrlist-valueless-attrs: rewritten for 10 newly graded tests once Markdown entry points worked; then dropped (broken base, above).
- sympy-rsolve-hyper-divisors: the main agent removed the sentences describing the algorithm step and divisor pairs (implementation hints) before any run.
- astroid-stdlib-ext-shadow: removed the sentence naming the private method (see above) before any run.
- sympy-cse-bound-scopes (after calibration, classified unfair): all 4 lean-issue runs failed on the same
  assertion: `Derivative(f(x), i)` inside `Sum(..., (i, 1, 2))` must stay inside the sum. The issue said a
  subexpression that "contains" a bound variable is never replaced, but SymPy's own `free_symbols` says
  `Derivative(f(x), i)` does not contain `i` (`{x}`), so the requirement was ambiguous. The issue now states the
  derivative case; the task was rerun twice (arm `rev`).

## Runs that ended without a result

- sympy-subs-bound-free: both runs hit the runner's 1200 s wall limit (the agent kept running large sympy test
  suites); no result event, so the logged cost is $0 and the true list-price cost is unknown. Classified
  `timeout`; the task is not in the final set.

## Composite tasks (added after the cap was raised to 160 Haiku runs)

Two composites were built from related commits in one repo, with one merged issue (the lean issues of the
parts under a shared title) and the hidden tests of all parts (`build_tasks.py` undoes each commit in turn):
- `tomlkit-arrays-edit-composite` = 6b5f0790 (emptied array of tables) + 25ae63ab (out-of-order AoT fragments) + 832e8557 (array comments / item removal): Haiku 1/4.
- `markdown-inline-composite` = 11a4dd55 (unmatched backtick runs) + 0bf535bc (comment inside inline HTML): Haiku 2/2; not in the final set (its parts overlap a final-set candidate and it added no difficulty).

## Final selection (tasks_spec.json)

12 tasks, chosen after calibration from tasks whose final issue text has at least 2 Haiku runs:
the 5 tasks with genuine failures (sqlglot clickhouse/dollar/tsql/show-semantic, tomlkit composite) and 7
tasks Haiku solved 2/2 (sqlglot doris, sympy rsolve and cse, click pager, dateutil isoparse, toolz dissoc
factory, astroid callable narrowing), picked for repo and kind spread (2 features). Not included although
calibrated: every other round-1/lean task (all solved), sympy-subs-bound-free (timeouts),
markdown-inline-composite and the single tasks it and the tomlkit composite contain.
The selection uses the same runs it reports, so later parts must rerun the set rather than reuse these rates.
Non-final task dirs are kept in `tasks_unused/` (issue text in their task.json).

## Base sanity check (scripts/base_sanity.py)

For final-set tasks, the wider test suite was run on gold (HEAD) and on the base with hidden tests restored,
listing tests that pass on gold but fail on base without being F2P. Result: none for the 5 sqlglot tasks
(1390 tests in tests/dialects plus parser/tokens/transpile/generator/expressions), the tomlkit composite (523),
sympy rsolve (474, solvers tests) and cse (1206, simplify tests); toolz-dissoc-factory has one,
`test_curried_namespace` (dissoc's curried export, which the issue asks for; not graded). Not covered:
click (its suite has a collection error in this env), dateutil (same), astroid (full suite too slow; stopped).
Three dropped candidates were caught as broken bases by the issue writers instead (see above).

## After the Part 2 runs (2026-12-13, main session)

- sqlglot-doris-modify-comment: the hidden test calls `column.find(exp.CommentColumnConstraint)`, which the issue never named; both full_verify runs in c02h failed there. The issue now names the class. Runs before this change used the old text; re-calibrate before relying on this task.
