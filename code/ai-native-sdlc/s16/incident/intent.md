# Intent: A receipt from one till must not refuse a payment from another, and a true retry must still take nothing

## Problem

Since the deploy of 4f32e4c (live 2026-12-15 18:00, taken as UTC), payments are refused when a receipt number has the same digits as one already used, even when the two payments are different. The alert: at 2026-12-16 09:00 UTC, refused_share is 0.455 against a normal 0.0 for that hour. Before the deploy, refused_share was 0.0 in every hour from 2026-12-07 09:00 to 2026-12-15 17:00 (incident/metrics.csv).

In the alert hour there were 22 payment requests and 10 refusals, all `409 receipt_used` (incident/app.log). The 10 lines cover 8 distinct receipts, T1-03431 to T1-03438, for 8 members (6081, 6083, 6085, 6086, 6087, 6088, 6090, 6093). Members 6083 and 6088 each show one request twice within one second. Each refused receipt has the same digits as a T2 receipt that was taken in the same hour (T2-03431 to T2-03438). The first refusal is at 09:23:13Z. Nothing was taken for the 8 refused payments, so those members still owe $17.25 in total.

The metrics for 2026-12-15 18:00 to 2026-12-16 08:00 are not in metrics.csv, so this incident does not show whether refusals happened in that window.

## Who it affects

- Desk staff at the tills. A payment is refused and cannot be taken with the receipt number they hold.
- The 8 members above, who still owe $17.25 and were not sent a message, because refused payments send nothing.
- Anyone responsible for receipt numbering at the tills. Two tills can write the same digits with different prefixes.

## What they want

- Two receipts that differ only by till prefix (T1-03431 and T2-03431) are not treated as the same receipt, so both payments can be taken.
- A real retry of the same receipt still takes nothing and returns the same answer as the first payment.
- Whether the 8 refused payments are taken again, and with which receipt numbers, is for the owners to decide. It is not decided here.

## Rules and limits

From the repository documents:

- Every payment carries a receipt_no. A missing one is refused with 400, and nothing is taken (changes/cr14/spec.md, R2).
- If a receipt_no already used for a taken payment is sent again, nothing is taken and the answer is the same as the first payment's (changes/cr14/intent.md, "Rules and limits" bullet 9; spec R9).
- A refused payment takes nothing and writes no audit or outbox rows (intent bullet 7; spec, example at line 73).
- A library rule that refuses a valid request returns 409 (docs/policies/api.md, rule 2).

## Out of scope

- Choosing the fix. Designing it belongs to the spec.
- Commit 0f3fcc1 (open loans on the member page). Ruled out: it changes only `show_member`, and the failures are 409s from `payments.take`.
- Fine creation and fine amounts, and the existing per-fine payment (spec, "Existing per-fine payment").
- The till numbering scheme and the 8 members' balances. Correcting those is for the desk and the owners.

## Open questions

1. Is a receipt_no unique across all members, per till, or per member? This is spec open question 9. The code assumes "across all members" as a default, and that default decides whether T1-03431 and T2-03431 can both be taken.
2. If a different member sends a receipt number that is already used, is that a replay (same answer) or a refusal? The code refuses it today with `receipt_used`. Spec open question 9 asks the same thing.
3. Can a retry arrive altered (spaces, lower case, or without the till prefix)? Commit 4f32e4c assumes it can. No document says so.
4. Do T1 and T2 draw from one numbering sequence or from separate ones, and who owns that numbering?
5. Were there refusals between 2026-12-15 18:00 and 2026-12-16 08:00 UTC? The metrics do not cover those hours.
6. What happens to the 8 refused payments: taken again with new receipt numbers, or left as they are? Who decides, and what does each member get told?
7. Is the `receipt_used` error code and message what the desk should see (spec open question 12 covers error codes)?
8. Is `live_since` in deploys.json in UTC? The file does not say, so this assumes it is.
