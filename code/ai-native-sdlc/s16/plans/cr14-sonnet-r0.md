# Plan: One payment for everything a member owes

Spec: changes/cr14/spec.md
Status: draft

## Files
- `lendline/migrations/002_payments.sql` (new): a `payments` table, one row for each payment taken: id, `receipt_no` (text, required, unique), `member_id` (required, references members), `amount_cents`, `balance_cents` (owed after this payment) and `created_at`, all required.
- `lendline/fines.py` (change): a new function, `pay_all`, that takes a member id, amount and receipt number and applies the rules; a small helper that writes cents as dollars. `pay` and `balance_cents` stay as they are.
- `lendline/app.py` (change): the route `POST /members/{id}/payments` and its handler.
- `tests/test_payments.py` (new): the tests listed under Proof.

How the parts fit:

- The handler requires staff before it reads the body or looks up the member. It then passes `amount_cents` and `receipt_no` to `pay_all`, writes the audit entries and returns `paid_cents` and `balance_cents` with status 200.
- `pay_all` returns those two amounts and the ids of the fines it changed. The list is empty for a repeat, so the handler writes no audit entry for one. The fine ids are not part of the response.
- The handler writes one audit entry for each fine changed, with action `fine.pay`, kind `fine` and the fine's id, as the single-fine payment does (assumption A1 under Risks).
- `pay_all` works in this order, and the first failure wins:
  1. The member exists (`members.get`).
  2. `receipt_no` is a string that isn't blank, else 400 `bad_request`.
  3. `amount_cents` is an integer, not a boolean, and above 0, else 400 `bad_request`.
  4. A `payments` row with this receipt number exists: return its `amount_cents` and `balance_cents` as the answer, and stop.
  5. The amount is more than the balance: 409 `too_much`.
  6. The amount is less than the balance and under 100: 409 `below_minimum`.
  7. Apply the money to unpaid fines, ordered by `created_at` and then id.
  8. Insert the `payments` row.
  9. Queue the message with `outbox.send`, kind `payment_received`.
- The message reads: "We received $5.00. You still owe $2.50." It mentions no items. Dollars are worked out from whole cents, without floating point.
- The 100-cent minimum is a constant in `fines.py`, not a new setting in `config.py`.
- `outbox.py`, `audit.py` and `errors.py` are used as they are. The request's transaction in `app.py` already undoes a failed payment.

## Order of work
1. Add the migration. It is applied at start, and nothing uses it yet. (R11)
2. Add `pay_all` without the repeat check or the message, the route, the audit entries and their tests. This step records each payment in `payments`. (R1–R10, R14, R15, R17)
3. Add the repeat check, ahead of the balance checks, with its tests. (R11)
4. Add the dollar helper and the message, with their tests. (R12, R13)
5. Add the failure and logging tests, then run the whole suite with `python -m pytest -q`. (R16, R18, R19)

## Proof

All tests are in `tests/test_payments.py` and use the `lib` fixture from `tests/conftest.py`. Fines with a set amount and date can be inserted directly into `fines` with no loan. R13 and R19 need a real late loan of `w1`: borrow it, move the clock on 25 days and return it, which gives a fine of 100.

- R1: `tests/test_payments.py`, `test_one_payment_clears_all_fines`
- R2: `tests/test_payments.py`, `test_reply_gives_paid_and_remaining`
- R3: `tests/test_payments.py`, `test_only_staff_take_a_payment` (the member who owes, another member and an unsigned caller; fines unchanged)
- R4: `tests/test_payments.py`, `test_unknown_member_is_404`
- R5: `tests/test_payments.py`, `test_receipt_number_is_required` (missing, empty, only spaces, not a string)
- R6: `tests/test_payments.py`, `test_amount_must_be_positive_whole_cents` (missing, string, decimal, boolean, 0, negative)
- R7: `tests/test_payments.py`, `test_smallest_part_payment` (99 refused, then 100 taken with the same receipt number)
- R8: `tests/test_payments.py`, `test_small_payment_that_clears_the_balance`
- R9: `tests/test_payments.py`, `test_overpayment_is_refused` (501 against 500, and 100 against nothing owed)
- R10: `tests/test_payments.py`, `test_oldest_fine_is_paid_first` (insert the newer fine first, so id order can't pass it) and `test_same_time_fines_are_paid_in_id_order`
- R11: `tests/test_payments.py`, `test_repeated_receipt_returns_first_answer` (after full payment, and after the balance has changed; no new fine change, message, audit entry or `payments` row)
- R12: `tests/test_payments.py`, `test_member_gets_one_message` (part and full payment) and `test_refused_payment_sends_no_message`
- R13: `tests/test_payments.py`, `test_message_has_no_title_or_author`
- R14: `tests/test_payments.py`, `test_payment_is_audited` (one fine, then two fines giving two entries)
- R15: `tests/test_payments.py`, `test_refused_payment_is_not_audited`
- R16: `tests/test_payments.py`, `test_failed_message_undoes_the_payment` and `test_failed_audit_undoes_the_payment` (the second audit call fails, after the fines, `payments` row and message are written). Both check all four are undone and that the same receipt number then works.
- R17: `tests/test_payments.py`, `test_errors_use_the_standard_body` (one case each of 400, 403, 404, both 409s and 500)
- R18: `tests/test_payments.py`, `test_log_has_no_personal_details` (force an unexpected failure and read `caplog`)
- R19: `tests/test_payments.py`, `test_no_borrowing_details_in_logs_or_audit` (read the `audit_log` rows after a success, and `caplog` after a forced failure)

## Risks

Assumptions to confirm. The spec's open questions have no answers yet, so this plan picks one for each that the build depends on:

- A1 (question 1): one audit entry per fine changed. If the head of lending wants one per payment, the handler, the action, the record kind (the `payments` row) and the R14 and R16 tests change.
- A2 (question 2): `POST /fines/{id}/pay` stays, without the minimum, receipt number or message. Staff can therefore still take a part payment under 100 cents that way. You would notice `fine.pay` audit entries with no matching `payments` row or message.
- A3 (question 3): a reused receipt number gets the first answer even for a different amount or member, as R11 reads. This is the largest risk: a mistyped or restarted number looks like success, but the money taken at the desk is not recorded. The desk would see it only if `paid_cents` differs from what was handed over, or later in a cash count that doesn't match. Confirm this before release.
- A4 (question 4): a refused request does not use up its receipt number.
- A5 (question 5): 0 or less is a 400, as for a single fine.
- A6 (question 6): success is 200.
- A7 (question 7): any non-blank string, stored and compared exactly as sent, with no length or format limit, unique for all time. A number is a 400. If the desk's numbering starts again, A3 applies to every reused number.
- A8 (question 8): for fines created at the same moment, the lower id is older.
- A9 (question 9): the message wording and the codes `too_much` and `below_minimum` are as above.
- A10 (questions 10 and 12–14): payments are taken on closed days; there is no upper limit, no per-member rule and nobody else is told.
- Question 11 (the desk's screen) has no part in this service, and question 15 changes nothing in the build.

Other risks:

- A payment can bring a member under the borrowing block at 1000 cents, so they can borrow again straight away. This follows from `fines.balance_cents`; `tests/test_loans.py` should keep passing.
- The migration runs on the live database at start. A failure stops the app from starting, so try it on a copy first.
- If more than one process serves the same database, two payments at once could collide and one would get a 500. The unique receipt number stops a double record. Watch the log for "unexpected error" on this route. `python -m lendline serve` handles one request at a time.

## Not in this change
- `POST /fines/{id}/pay` and `fines.pay`.
- How fines are created and how much they are.
- A way to list, look up or reverse payments.
- A screen for the desk.
- Sending the message: the mail service picks it up from the outbox.
- The legacy catalogue, the scheduled jobs and `docs/`: no module or policy changes.
