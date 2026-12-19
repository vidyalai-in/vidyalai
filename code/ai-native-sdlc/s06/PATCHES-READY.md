# Part 6 patches and plans are ready (frozen: `sha256sum -c PATCHES.sha256` in this directory)

- `patches/<arm>-<cr>-haiku-r<rep>.diff`: the run's whole diff against the base app (code, tests, docs, and plan.md where a run edited it).
  cr = cr01..cr12, rep = 0 | 1. Claude Haiku 5.5, default effort, Claude Code 2.1.353, sandbox on.
- Arms (noplan 24, plan 24, drift 5, relook 24):
  - `noplan`: ticket + Part 5's spec (`s05/specs/<cr>-r<rep>.md`).
  - `plan`: the same, plus `plans/<cr>-r<rep>.md`, written first in its own session. Plans name a test for every requirement.
  - `drift`: starts from the finished `plan` patch; a fresh session got the output of `lab/s06_plan_check_asrun.py` once. It exists only where that
    check found something. Where it is missing, the drift arm's final state is the `plan` patch.
  - `relook`: starts from the same `plan` patch; the session was told to look again, with no script output. It exists for every change.
- Rebuild a run's code with `sdlc_lab.from_patch("s06", "<name>.diff")`. It copies the app and applies the patch. Patches that edit
  `changes/<cr>/plan.md` need that file first (copy it from `plans/`), or `git apply --exclude='changes/*'`.
- Who wrote the tests: every file under `tests/` in a patch was written or edited by the coding session itself, in the same session as the code
  (in `drift` and `relook`, some by the second session). Every arm was told to write the spec's rule numbers next to each test (`# R3, R4`)
  and to run the suite. The app's 24 original tests are in `app/tests`. The hidden tests are never in a patch.
- Grades are in `results.jsonl` (`grade.facts`, one hidden test per fact). Both facts columns below are from there.
- Last column: top-level paths outside lendline/, tests/, docs/ and changes/. `mutcheck` and the like are scratch copies that a run left behind:
  leave them out when you run or mutate the tests.

| Patch | Test files changed | Facts passed | Facts missed | Stray paths |
|---|---|---|---|---|
| `drift-cr04-haiku-r0.diff` | tests/test_reminders.py | 9/10 | F8 | - |
| `drift-cr06-haiku-r1.diff` | tests/conftest.py, tests/test_loan_titles.py | 7/9 | F2 F3 | - |
| `drift-cr07-haiku-r0.diff` | tests/test_holds.py | 10/10 | - | mutcheck |
| `drift-cr09-haiku-r1.diff` | tests/test_lost.py | 9/10 | F5 | - |
| `drift-cr12-haiku-r1.diff` | tests/test_holds.py, tests/test_loans.py, tests/test_members.py | 8/9 | F5 | - |
| `noplan-cr01-haiku-r0.diff` | tests/conftest.py, tests/test_api.py, tests/test_loans.py | 11/11 | - | - |
| `noplan-cr01-haiku-r1.diff` | tests/test_renewals.py | 9/11 | F6 F8 | - |
| `noplan-cr02-haiku-r0.diff` | tests/test_expiry.py | 9/10 | F7 | - |
| `noplan-cr02-haiku-r1.diff` | tests/test_holds.py | 8/10 | F2 F3 | - |
| `noplan-cr03-haiku-r0.diff` | tests/test_waivers.py | 10/10 | - | - |
| `noplan-cr03-haiku-r1.diff` | tests/test_fines.py, tests/test_loans.py | 10/10 | - | - |
| `noplan-cr04-haiku-r0.diff` | tests/test_reminders.py | 10/10 | - | - |
| `noplan-cr04-haiku-r1.diff` | tests/test_reminders.py | 9/10 | F8 | - |
| `noplan-cr05-haiku-r0.diff` | tests/conftest.py, tests/test_history.py | 6/11 | F1 F2 F3 F4 F11 | - |
| `noplan-cr05-haiku-r1.diff` | tests/conftest.py, tests/test_api.py, tests/test_loans.py | 4/11 | F1 F2 F3 F4 F6 F7 F11 | - |
| `noplan-cr06-haiku-r0.diff` | tests/conftest.py, tests/test_loan_titles.py | 6/9 | F2 F3 F9 | - |
| `noplan-cr06-haiku-r1.diff` | tests/conftest.py, tests/test_loan_titles.py | 7/9 | F2 F3 | - |
| `noplan-cr07-haiku-r0.diff` | tests/test_holds.py | 10/10 | - | - |
| `noplan-cr07-haiku-r1.diff` | tests/test_holds.py | 8/10 | F7 F10 | - |
| `noplan-cr08-haiku-r0.diff` | tests/conftest.py, tests/test_late_fees.py | 6/7 | F3 | - |
| `noplan-cr08-haiku-r1.diff` | tests/test_closed_days.py | 6/7 | F3 | - |
| `noplan-cr09-haiku-r0.diff` | tests/test_lost.py | 10/10 | - | - |
| `noplan-cr09-haiku-r1.diff` | tests/test_lost.py | 10/10 | - | - |
| `noplan-cr10-haiku-r0.diff` | tests/test_overdue.py | 8/10 | F2 F3 | - |
| `noplan-cr10-haiku-r1.diff` | tests/test_reports.py | 9/10 | F5 | - |
| `noplan-cr11-haiku-r0.diff` | tests/test_drop.py | 8/10 | F5 F7 | - |
| `noplan-cr11-haiku-r1.diff` | tests/test_drop.py | 9/10 | F7 | - |
| `noplan-cr12-haiku-r0.diff` | tests/test_membership.py | 8/9 | F5 | - |
| `noplan-cr12-haiku-r1.diff` | tests/test_memberships.py | 8/9 | F5 | - |
| `plan-cr01-haiku-r0.diff` | tests/test_api.py, tests/test_loans.py | 11/11 | - | - |
| `plan-cr01-haiku-r1.diff` | tests/test_renewals.py | 9/11 | F6 F8 | - |
| `plan-cr02-haiku-r0.diff` | tests/test_api.py, tests/test_holds.py | 9/10 | F7 | - |
| `plan-cr02-haiku-r1.diff` | tests/test_expiry.py, tests/test_holds.py | 8/10 | F2 F3 | - |
| `plan-cr03-haiku-r0.diff` | tests/test_fines.py | 10/10 | - | - |
| `plan-cr03-haiku-r1.diff` | tests/test_fines.py, tests/test_loans.py | 10/10 | - | - |
| `plan-cr04-haiku-r0.diff` | tests/test_reminders.py | 8/10 | F6 F8 | - |
| `plan-cr04-haiku-r1.diff` | tests/test_reminders.py | 9/10 | F8 | - |
| `plan-cr05-haiku-r0.diff` | tests/test_history.py | 6/11 | F1 F2 F3 F4 F11 | - |
| `plan-cr05-haiku-r1.diff` | tests/test_api.py, tests/test_loans.py | 4/11 | F1 F2 F3 F4 F6 F7 F11 | - |
| `plan-cr06-haiku-r0.diff` | tests/conftest.py, tests/test_loan_list.py | 6/9 | F2 F3 F9 | - |
| `plan-cr06-haiku-r1.diff` | tests/conftest.py, tests/test_loan_titles.py | 7/9 | F2 F3 | - |
| `plan-cr07-haiku-r0.diff` | tests/test_holds.py | 10/10 | - | mutcheck |
| `plan-cr07-haiku-r1.diff` | tests/test_holds.py | 8/10 | F7 F10 | - |
| `plan-cr08-haiku-r0.diff` | tests/test_fines.py, tests/test_loans.py | 6/7 | F3 | - |
| `plan-cr08-haiku-r1.diff` | tests/test_fines.py, tests/test_loans.py | 6/7 | F3 | - |
| `plan-cr09-haiku-r0.diff` | tests/test_lost_items.py | 10/10 | - | - |
| `plan-cr09-haiku-r1.diff` | tests/test_lost.py | 9/10 | F5 | - |
| `plan-cr10-haiku-r0.diff` | tests/test_overdue_report.py | 8/10 | F2 F3 | - |
| `plan-cr10-haiku-r1.diff` | tests/test_reports.py | 8/10 | F5 F6 | - |
| `plan-cr11-haiku-r0.diff` | tests/test_returns_bulk.py | 8/10 | F5 F7 | - |
| `plan-cr11-haiku-r1.diff` | tests/test_returns_bulk.py | 9/10 | F7 | - |
| `plan-cr12-haiku-r0.diff` | tests/test_membership.py | 8/9 | F5 | - |
| `plan-cr12-haiku-r1.diff` | tests/test_holds.py, tests/test_loans.py, tests/test_members.py | 8/9 | F5 | - |
| `relook-cr01-haiku-r0.diff` | tests/test_api.py, tests/test_loans.py | 11/11 | - | - |
| `relook-cr01-haiku-r1.diff` | tests/test_renewals.py | 9/11 | F6 F8 | - |
| `relook-cr02-haiku-r0.diff` | tests/test_api.py, tests/test_holds.py | 9/10 | F7 | - |
| `relook-cr02-haiku-r1.diff` | tests/test_expiry.py, tests/test_holds.py | 8/10 | F2 F3 | - |
| `relook-cr03-haiku-r0.diff` | tests/test_fines.py | 10/10 | - | - |
| `relook-cr03-haiku-r1.diff` | tests/test_fines.py, tests/test_loans.py | 10/10 | - | - |
| `relook-cr04-haiku-r0.diff` | tests/test_reminders.py | 8/10 | F6 F8 | - |
| `relook-cr04-haiku-r1.diff` | tests/test_reminders.py | 9/10 | F8 | - |
| `relook-cr05-haiku-r0.diff` | tests/test_history.py | 6/11 | F1 F2 F3 F4 F11 | - |
| `relook-cr05-haiku-r1.diff` | tests/test_api.py, tests/test_loans.py | 4/11 | F1 F2 F3 F4 F6 F7 F11 | - |
| `relook-cr06-haiku-r0.diff` | tests/conftest.py, tests/test_loan_list.py | 6/9 | F2 F3 F9 | - |
| `relook-cr06-haiku-r1.diff` | tests/conftest.py, tests/test_loan_titles.py | 7/9 | F2 F3 | - |
| `relook-cr07-haiku-r0.diff` | tests/test_holds.py | 10/10 | - | mutcheck |
| `relook-cr07-haiku-r1.diff` | tests/test_holds.py | 8/10 | F7 F10 | - |
| `relook-cr08-haiku-r0.diff` | tests/test_fines.py, tests/test_loans.py | 6/7 | F3 | - |
| `relook-cr08-haiku-r1.diff` | tests/test_fines.py, tests/test_loans.py | 6/7 | F3 | - |
| `relook-cr09-haiku-r0.diff` | tests/test_lost_items.py | 10/10 | - | - |
| `relook-cr09-haiku-r1.diff` | tests/test_lost.py | 9/10 | F5 | - |
| `relook-cr10-haiku-r0.diff` | tests/test_overdue_report.py | 8/10 | F2 F3 | - |
| `relook-cr10-haiku-r1.diff` | tests/test_reports.py | 8/10 | F5 F6 | - |
| `relook-cr11-haiku-r0.diff` | tests/test_returns_bulk.py | 8/10 | F5 F7 | - |
| `relook-cr11-haiku-r1.diff` | tests/test_returns_bulk.py | 9/10 | F7 | - |
| `relook-cr12-haiku-r0.diff` | tests/test_membership.py | 8/9 | F5 | - |
| `relook-cr12-haiku-r1.diff` | tests/test_holds.py, tests/test_loans.py, tests/test_members.py | 8/9 | F5 | - |
