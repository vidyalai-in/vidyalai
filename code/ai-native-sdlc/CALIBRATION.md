# Calibration, 2026-12-19 (part label scal; not reported as results)

- 16 change requests, 155 facts: 26 ticket, 38 policy, 91 requester. One hidden test per fact. cr13-cr16 held back for Part 16.
- Base app: 3 facts pass before any change (cr06 F8, cr08 F6 and F7), because they say existing behavior must stay.
- Sonnet 5.5 with the full fact sheet: 155/155 on the first run of each, so every test can be satisfied.
- Haiku 5.5 with the ticket only, one run each: ticket 26/26, policy 38/38, requester 25/91. Original tests still passed in all 16.
- Tests and tickets fixed during calibration: cr01 F1, cr02 F6, cr08 F4, cr10 F1 (depended on a fact of another kind or passed before the
  change); cr10 F8 reclassified from policy to requester; cr05 and cr09 tickets now state what their ticket facts test; an action may answer
  200 or 201; one original test (test_too_much_owed) moved from 40 to 60 days late because cr08 could fairly break it. All runs regraded.
- Frozen after this: FROZEN.sha256 (`sha256sum -c FROZEN.sha256`). If you think a hidden test is wrong, report it, don't edit it.
- Same model and tests were used to calibrate and will be used to report, so report only fresh runs.
