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

## Extension v2 (cal2), 2026-12-14/15

Written by the AI agent that built and calibrated the extension (no human review). Goal (brief
`prompt-hard-set-2.md`): add 6-10 tasks from at least 3 non-sqlglot repos on which Claude Haiku 5.5 genuinely
fails some runs. **Result: short of the goal.** Only 3 tasks, from 2 repos (sympy, packaging), had a genuine
Haiku failure with their final issue text. The extended set `tasks_spec_v2.json` holds the 12 originals unchanged
plus those 3. Load it with `hard_tasks.load_tasks(spec="v2")` or `HARD_SPEC=v2`; the default still loads the 12.

**Selection used these same calibration runs**, so Part 16 must rerun the set fresh and not reuse these rates.

### Method
- Same harvest/build/validation as v1 (`scripts/build_v2.py` = `build_tasks.build` with 3 workers, a spec file
  `spec_v2_cands.json`, and dangling symlinks dropped from copies). Gold passes F2P and P2P twice, base (hidden
  tests restored) fails every F2P and passes every P2P, F2P tests are removed from the visible files, and
  AGENTS.md/CLAUDE.md are removed.
- New repos cloned into `repos-extra/` and linked from `repos/`: parso, lark (0 candidates), packaging, jinja
  (1 weak candidate), arrow (locale-data commits only), pyflakes (0 usable), icalendar (harvest crashed on a decode
  error; partial list only), mpmath (0), networkx (last 800 commits). `harvest.py` gained CFG entries for them, and
  the `networkx/*/tests/` pattern is handled like sympy's. Existing entries are unchanged.
- Test dependencies added to `venv-extra` and the agent venv `/tmp/cc-lab-1000/venv-hard`: pretend, tomli_w,
  markupsafe, trio, simplejson, pytz, time-machine, tzdata. `hard_tasks.PKGS` was not changed, so these must be
  reinstalled if `/tmp` is wiped, together with the packages v1 already needed beyond `PKGS` (mpmath, hypothesis
  etc.).
- Issues are in the lean v1 style. Composites merge the existing lean issues of their parts
  (`issues/v2-composites.json`). Issues for new singles were written by issue-writer subagents
  (`issues/v2-singles.json`, `issues/v2-packaging.json`) or by the main agent (parso and networkx, in
  `issues/v2-composites.json`). Every SymPy issue names the test files to run (the full suite outlasts 1200 s).
- Calibration: `scripts/calib_v2.py`, running `hard_tasks.run_task` unchanged with:
  - part `cal2`;
  - results in `calibration_v2.jsonl` (raw) and `calibration_v2.json` (per run, with failure class);
  - git `user.name lab` / `user.email lab@example.invalid` set in every work dir;
  - at most 2 sessions at a time;
  - its own caps (100 Haiku / 10 Sonnet).

  This is the Part 1 setup: acceptEdits, sandbox on, default effort.
- Hand fixes to two bases, each a single line where the 3-way revert called a helper that HEAD no longer imports
  (NameError). The line was rewritten to HEAD's API and the task revalidated (`scripts/revalidate_v2.py`; F2P tests
  that then passed at base moved to P2P):
  - parso-starred-expr-errors: `search_ancestor(node, ...)` -> `node.search_ancestor(...)`; 34 of 55 F2P moved to P2P.
  - networkx-is-aperiodic: `arbitrary_element(G)` -> `nx.utils.arbitrary_element(G)`. Only the undirected-input
    exception was left, so the task was dropped.

### Candidates (26 built, 1 failed to build). Haiku k/n with the old and final issue text; Sonnet with the final text

| candidate | repo | commits | kind | gold diff lines | Haiku (old text) | Haiku (final text) | Sonnet |
|---|---|---|---|---|---|---|---|
| astroid-partial-descriptor-bind | astroid | 4e184204 | fix | 70 | - | 2/2 | - |
| astroid-typing-syntax-composite | astroid | b6fa6050+a0e65c71 | fix | 82 | - | 2/2 | - |
| astroid-module-loading-composite | astroid | 4e44fbad+1a057891 | fix | 45 | - | 2/2 | - |
| astroid-class-attrs-composite | astroid | 21993091+3ddff2ed | fix | 88 | - | 2/2 | - |
| astroid-inference-composite-4 | astroid | b6fa6050+a0e65c71+21993091+3ddff2ed | fix | 170 | - | 2/2 | - |
| **sympy-subs-bound-free-2** (kept) | sympy | 18a7d317 | fix | 135 | - | 0/2 | 0/1 |
| **sympy-mod-float-args** (kept) | sympy | 95154e4f | fix | 76 | 0/2 | 1/2 | 0/1 |
| sympy-sympify-literal-fractions | sympy | 8d955e7e | fix | 94 | - | 2/2 | - |
| sympy-ineq-lost-singularities | sympy | c59b9b67 | fix | 184 | 1/2 | 2/2 | - |
| sympy-imageset-critical-points | sympy | d6b9c9ce | fix | 46 | - | 2/2 | - |
| markdown-inline-composite-3 | markdown | 11a4dd55+0bf535bc+97233efa | fix | 199 | - | 2/2 | - |
| more-itertools-range-composite | more-itertools | bc8be101+141f38bc | feature | 97 | - | 2/2 | - |
| click-help-composite | click | a46a95c7+b67832c2 | fix | 159 | - | 2/2 | - |
| sqlparse-format-composite | sqlparse | 519e4169+fa7def01 | fix | 201 | - | 2/2 | - |
| rich-render-options-composite | rich | 51889e2e+25b89761 | fix | 58 | - | 2/2 | - |
| parso-starred-expr-errors | parso | 14c88c1f | fix | 110 | 1/2 | 2/2 | - |
| parso-cr-line-endings | parso | ed47650f | fix | 26 | 1/2 | 2/2 | - |
| **packaging-marker-extras-set** (kept) | packaging | 7d0611d4 | feature | 68 | - | 1/2 | 1/1 |
| packaging-pylock-filename-check | packaging | f0469a6f | fix | 52 | - | 2/2 | - |
| packaging-specifier-relations | packaging | ba0188d4 | feature | 64 | - | 2/2 | - |
| packaging-range-from-bounds | packaging | 14323fc1 | feature | 60 | - | 2/2 | - |
| networkx-approx-connectivity-digraph | networkx | 084e8148 | fix | 51 | - | 2/2 | - |
| networkx-ismags-incoming-edges | networkx | 675034ad | fix | 53 | - | 2/2 | - |
| networkx-k-components-cutsets | networkx | d8081795 | fix | 77 | - | 2/2 | - |
| networkx-isomorphism-composite | networkx | 675034ad+2aecdbdd | fix | 100 | - | 2/2 | - |
| networkx-is-aperiodic | networkx | 7c35210a | fix | 46 | - | dropped before calibration | - |
| marshmallow-load-composite | marshmallow | 256f0aab+5a8fa1a9 | feature | - | - | not built: reverse diffs overlap in types.py | - |

The brief asked for 14-20 candidates. 20 were calibrated before the third-repo requirement was clearly out of reach,
and 6 more (networkx x4, astroid-inference-composite-4, the dropped aperiodic) were added to look for a third
repo. None of the 6 produced a failure. Non-kept task dirs are in `tasks_unused/`.

### Issue rewrites (each rewritten task rerun twice, arm `rev`; these runs count against the cap)
- sympy-ineq-lost-singularities: r0 failed only on the inexact case. The test pins `x < 2.0` (Float) together with
  the Integer pole `0`, which the sentence "excluded point is reported as a Float" did not determine. The exact
  result is now stated. Rev runs 2/2: not kept.
- sympy-mod-float-args: both baseline runs reduced coefficients only inside sums, while the test also covers a
  dividend that is a single `c*t` term. The issue's "a term of the dividend" arguably covers that, but it is now
  explicit (with an example). Both runs also had genuine failures; see below.
- parso-cr-line-endings: r1 failed on `'asdf = 1\r\n'` getting code 292. The issue had implied CRLF already worked
  there; it now says that CRLF is affected too. Rev runs 2/2: not kept.
- parso-starred-expr-errors: r0 used CPython 3.12's "cannot use starred expression here", but the tests map it to
  parso's "can't ..." spelling. The issue had said "the message CPython gives" and now states the spelling. Rev runs
  2/2: not kept.
- networkx-k-components-cutsets: a sentence that hinted at the cause was removed before any run. Two F2P tests
  that call the private helpers `_generate_partition` and `_reconstruct_k_components` are in `drop_f2p`.

### Genuine failures (kept tasks)
- sympy-subs-bound-free-2, Haiku 0/2 (r0 also hit the 1200 s wall). r0: `as_dummy()` raises "The following
  expressions appear more than once", and sequential `Subs` still compare equal. r1: wrong `as_dummy().doit()`
  inside an Integral, `has_free` wrong inside a Lambda, and PurePoly's generator renamed from `_0` to `_1` (base
  already gave `_0`). Sonnet 0/1: it ran into the 1200 s wall, and its change makes the graded files exceed the
  grader's 300 s limit.
- sympy-mod-float-args, Haiku 1/2 with the final text (0/2 with the old text). Three of the four Haiku failures
  regressed `Mod(5.0*sqrt(2), sqrt(5))` (both numbers, evaluated at base, and the issue says it must still
  evaluate). Sonnet 0/1, the same regression.
- packaging-marker-extras-set, Haiku 1/2: an empty set passed to `evaluate_prepared` is not treated like
  `extra=""`, although the issue states that rule. Sonnet 1/1.

Timeouts with a usable result: sympy-imageset r0, networkx-k-components r1 and astroid-inference-composite-4 r0
were graded resolved after the agent idled on a background job until the 1200 s wall. Two of them have no result
event, so their logged cost is $0 and the true cost is unknown.

### Base sanity (`scripts/base_sanity_v2.py` -> `base_sanity_v2.json`)
- No extra failures for:
  - all 4 astroid tasks (task test files + tests/brain);
  - the 5 sympy tasks (test dirs of the touched modules);
  - sqlparse, rich and more-itertools (full suite; an earlier more-itertools hit on
    `TestSerialize::test_concurrent_calls` did not recur);
  - parso (full suite, 1986 tests).
- markdown: 4 "extra" failures, which are the same comment-in-inline-HTML tests inherited by the md_in_html test
  classes (the issue covers md_in_html).
- Not covered:
  - click: the full suite timed out.
  - packaging: the full suite, and a rerun on the marker/requirement/specifier/version/metadata test files,
    produced no results under the sanity script (timeouts). Not covered.
  - networkx: not run.

### Runs, cost and versions
`cc_run.py cal2`: 58 Haiku runs (cap 100) and 3 Sonnet runs (cap 10). List-price estimate $5.07 ($3.42 Haiku,
$1.65 Sonnet), not a charge: the machine runs on a subscription. Two Haiku runs were lost during the 2026-12-14
memory pause; they were not logged or counted. Claude Code version: 17 Haiku runs on 2.1.346, then the CLI
auto-updated to 2.1.347 for the remaining 41 Haiku and all 3 Sonnet runs. `sandbox_enabled` was true and
`apiKeySource` none on all 61 runs.
