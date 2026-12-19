# Plan: One payment for everything owed

Spec: changes/cr14/spec.md
Status: draft

## Files
- `lendline/migrations/002_payments.sql` (new): creates the `payments` table, with the member, the receipt number (unique across all members, see Risks), the amount, `paid_cents` and `balance_cents` as returned (stored so a repeat can return them), and the time. Nothing else in the migration.
- `lendline/fines.py` (change): adds two functions. One lists the member's fines that still have something owed, oldest first by creation time then by id. One adds an amount to one fine's `paid_cents`. `get`, `for_member`, `balance_cents`, `charge` and `pay` stay as they are.
- `lendline/payments.py` (new): the business function that takes a payment. It runs the checks, applies the amount across the fines, writes the payment row, the audit entry and the message, and builds the dollars-and-cents text. It does not import `app` or `web`.
- `lendline/app.py` (change): one new route, `POST /members/{id}/payments`, added in `routes()` next to `pay_fine`. The handler checks the caller is staff, reads the body, calls `payments.take` and returns `{"paid_cents", "balance_cents"}` with status 200. It writes no audit entry itself.
- `tests/test_payments.py` (new): one test per requirement, as listed under Proof. Uses the `Library` helper in `tests/conftest.py`. Fines of chosen amounts and times are made with `fines.charge` after `lib.clock.advance`.
- `docs/architecture.md` (change): adds a row for `payments.py` to the module table, with its job: one payment across all of a member's fines.

No other file changes. `outbox.py`, `audit.py`, `loans.py`, `tests/conftest.py`, `README.md`, the files in `docs/policies/`, and both the spec and the intent stay as they are.

## Order of work
1. Add `002_payments.sql` with the `payments` table. No code reads it yet, so the existing tests still pass. (R3, R10, R15)
2. Add the oldest-first list and the apply-amount functions to `fines.py`. Only existing tests run against them. (R1, R6)
3. Add the route and handler with the staff check and the member lookup, and nothing else. Write the tests for R4 and R5 first. (R4, R5)
4. Add the body checks: the amount must be a positive whole number, and the receipt number must be present and not blank. Both run before anything is written. (R2, R3)
5. Add the money rules and the apply: the 100-cent minimum for partial payments, the clears-the-balance exception, the refusal of an overpayment. Apply the amount across the fines oldest first, insert the payment row and return `paid_cents` and `balance_cents`. (R1, R6, R7, R8, R9, R11)
6. Add the repeat-receipt lookup. It runs after the body checks and before the money rules, because a repeat after the balance reached zero must still get the first answer. A repeat returns the stored answer and writes nothing. (R10)
7. Write the audit entry inside `payments.take`, after the fines are applied, so it shares the transaction. (R13)
8. Queue one outbox message for the member after a successful payment. The text is built in `payments.py` from whole cents, never from floats. It names no title or author. The kind is set as described under Risks. (R12)
9. Confirm that a failure in any later write rolls back the whole payment, and that no log line from this change carries a name, email or card number. Add no new log line. (R15, R17)
10. Add the error-body test across every refusal, and check that each refused request leaves the payments, fines, audit and outbox tables unchanged. (R14, R16)
11. Add the `payments.py` row to `docs/architecture.md`. (no requirement; the architecture requires one row per module)

## Proof
- R1: `tests/test_payments.py`, `test_one_amount_is_applied_across_fines`
- R2: `tests/test_payments.py`, `test_amount_must_be_a_positive_whole_number` (parametrized: "500", 0, -5, 5.5, true, missing)
- R3: `tests/test_payments.py`, `test_receipt_number_is_required` (parametrized: missing, blank)
- R4: `tests/test_payments.py`, `test_only_staff_take_a_payment` (a member caller and a caller with no sign-in both get 403)
- R5: `tests/test_payments.py`, `test_unknown_member_is_not_found`
- R6: `tests/test_payments.py`, `test_oldest_fine_is_paid_first` (fines made with `fines.charge` at different clock times, so the creation times differ)
- R7: `tests/test_payments.py`, `test_partial_payment_under_100_cents_is_refused`
- R8: `tests/test_payments.py`, `test_payment_that_clears_the_balance_may_be_under_100_cents`
- R9: `tests/test_payments.py`, `test_payment_above_the_balance_is_refused`
- R10: `tests/test_payments.py`, `test_repeated_receipt_returns_the_first_answer`, including the case where the balance has reached zero since the first payment
- R11: `tests/test_payments.py`, `test_result_shows_paid_and_balance`
- R12: `tests/test_payments.py`, `test_one_message_with_amounts_and_no_title`. Checks one outbox row, the amounts "$X.XX" in the text, and no title or author text from the fake catalogue.
- R13: `tests/test_payments.py`, `test_one_audit_entry_per_payment`
- R14: `tests/test_payments.py`, `test_refused_payments_write_nothing` (parametrized over the refusals of R2, R3, R4, R5, R7, R9, and a repeat under R10)
- R15: `tests/test_payments.py`, `test_failure_part_way_rolls_back_everything` (monkeypatches `outbox.send` to raise, then checks that fines, payments, audit and outbox are unchanged)
- R16: `tests/test_payments.py`, `test_refusals_use_the_standard_error_body` (parametrized over the statuses 400, 403, 404, 409)
- R17: `tests/test_payments.py`, `test_log_line_names_the_member_id_only` (caplog; monkeypatches a payments step to raise an error that names nothing, then checks the log has the path `/members/7/payments` and no member name)

## Risks
Open questions the plan settles by default. The requester has not answered these (see the spec's "Answers from the requester"), so the build uses these defaults and the requester should confirm them:
- Receipt uniqueness (open questions 2 and 17): `receipt_no` is unique across all members. A repeat with another member or another amount then returns the first answer, as R10 is written. The risk is that a desk typo on another member's receipt returns that member's balance with no error. Notice: the test for R10 and a review of the desk's use of receipt numbers.
- Meaning of the result (open question 4): `paid_cents` is what this payment took; `balance_cents` is the member's total owed after it, as R11 says.
- Zero and negative amounts (open question 13): refused with 400, as R2 is written.
- Receipt format (open question 14): any non-blank text is accepted. No character or length rule. The risk is an odd or very long receipt number reaching the table. Notice: none yet; needs an answer.
- Ties in creation time (open question 15): the id breaks the tie. Fines are stamped to the second, so fines made in the same second are paid in id order. Notice: the R6 test uses different clock times.
- Audit action and record (open question 16): the action is proposed as `payment.take`, the entity as `payment`, the entity id as the new payment row's id, and no reason. Changing the names later means changing one call in `payments.py`.
- Outbox kind (open question 19): proposed as `payment`. The wording beyond the two amounts is not decided, so R12 is built to the amounts only.
- Failed message (open questions 9 and 20): R15 rolls the payment back too, since everything is one transaction.
- Order of checks (open question 21): the design-note order. The handler reads the JSON body before the member lookup, so a bad JSON body for an unknown member gets 400, not 404. Notice: the R5 test uses a valid body.
- Concurrency (open question 22): nothing is added. Two requests with the same receipt at the same moment: the UNIQUE rule stops the second insert, and the app returns 500 instead of the replay. Notice: the 500 and its log line.
- Status 200 for the new route: the spec does not say. The fines payment route also returns 200.

Other risks:
- R3 and answer 14 differ. R3 says a receipt number "must include" one, while the answer says a blank one is also refused with 400. The plan tests blank as 400. The requester should update R3's wording; this plan does not change it.
- R4 and open question 3. R4 refuses members who pay for themselves. The answer does not confirm this. The plan follows R4 as written.
- Two ways to pay. The fine-by-fine route stays. Both check the fine's remaining amount, so they do not conflict, but a member can pay the same fine both ways. Notice: the existing tests in `tests/test_fines.py`.
- Log content. The app logs an unexpected error with the request path and the traceback. Any name or email that gets into an exception message from `payments.py` would reach the log. Keep the messages free of names; the R17 test checks this.
- Schema on deploy. `db.migrate` applies `002_payments.sql` when the app starts. Existing databases get the table on the next start.

## Not in this change
- `fines.pay` and `POST /fines/{id}/pay` stay as they are, as the spec's design notes say (open question 5).
- No record of which fine got how much in each payment. The design notes make it optional, and it is left out.
- No list or lookup endpoint for payments.
- No payment limits and no closed-day check (open questions 7 and 10).
- No change to `outbox.py`, `audit.py` or `loans.py`. The loan block reads `fines.balance_cents`, so paying the total down lifts the block with no change.
- Members paying for themselves stays refused (R4).
- No new log lines.
- No change to the spec, the intent, the policies or the README.
