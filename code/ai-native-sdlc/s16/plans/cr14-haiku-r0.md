# Plan: One payment for everything owed

Spec: changes/cr14/spec.md
Status: draft

Build waits for the spec's open questions to be answered or the defaults below accepted (see Risks). Requirement numbers (R1 to R15) refer to the spec; the spec's rules are not repeated here.

## Files
- `lendline/migrations/002_payments.sql` (new): table `payments` with an id, the receipt_no (unique across all members, default for open question 9), the member id, the amount taken, the balance after it, and the time taken. Nothing else in the schema changes.
- `lendline/payments.py` (new): the business module for payments. Holds the rules: amount and receipt checks, the member check, the replay lookup, the balance check, the oldest-first allocation, the payment row, the one audit entry and the one outbox message. Money text is built here as dollars with two decimals. It imports `fines`, `members`, `audit`, `outbox`, `clock` and `errors`, and does not import `app` or `web`.
- `lendline/fines.py` (change): add one read function that returns the member's fines that still have money owing, ordered by creation time and then id. Existing functions and `pay` are unchanged.
- `lendline/app.py` (change): add the route `POST /members/{id}/payments` and its handler `take_payment`, which checks the caller is staff, reads the body and returns the module's result. The result is the two fields only. No other route changes.
- `tests/test_payments.py` (new): one test per requirement R1 to R15, as named in Proof. It inserts fine rows directly (the loan id may be empty) so the test sets the creation time, and it uses the existing `Library` helper in `tests/conftest.py`. `conftest.py` itself is not changed.
- `docs/architecture.md` (change): add `payments.py` to the module table, as one table family with its own module.

## Order of work
1. Add the `payments` table in `002_payments.sql`, with the unique constraint on receipt_no. The migration applies at start and the existing tests still pass. (R9)
2. Add the oldest-first unpaid-fines read in `fines.py`. Nothing calls it yet, so the tests still pass. (R8)
3. Add `payments.py` with the take function. Order of checks: staff is checked in the handler (step 4); then the amount is a whole positive integer (400); then the receipt_no is a non-blank string (400); then the member exists (404); then a receipt_no already in `payments` returns the stored result, or a 409 if it belongs to another member; then the amount must not exceed the balance (409 `too_much`); then, if something is left owing, the amount must be at least 100 (409 `too_small`). Then allocate oldest first, insert the payment row, record one audit entry, queue one outbox message, and return the two fields. Nothing is written before the last check. The module does not start or commit a transaction, since `App.handle` does that. The module is not yet reachable, so the tests still pass. (R1, R5, R6, R7, R8, R9, R12, R13, R14, R15)
4. Add the route and `take_payment` handler in `app.py`, which requires staff before it reads the body. Add `tests/test_payments.py` with the tests named in Proof. The handler returns 200, like `POST /fines/{id}/pay`. Run the full suite. (R2, R3, R4, R10, R11, and the proofs for the rest)
5. Add the `payments.py` row to `docs/architecture.md`. (no requirement)

Defaults used by steps 3 and 4 for the spec's open questions (each one needs the answer confirmed):
- Open question 9: receipt_no is unique across all members. A replay by the same member returns the stored result; a receipt_no used by another member gets a 409 with code `receipt_used` and nothing is taken.
- Open question 10: a replay writes no audit entry and no outbox message.
- Open question 11: the audit entry has action `payment.take`, entity `payment`, and entity id = the new payment row's id. No reason.
- Open question 12: missing or blank receipt_no is 400 `bad_request`; a below-minimum amount is 409 `too_small`; an above-balance amount is 409 `too_much` (the code `fines.pay` uses); an unknown member is 404 `not_found`; success is 200.
- Open question 13: an amount of zero or less is 400 `bad_request`, as `fines.pay` does.
- Open question 14: "oldest" means `created_at`, with the fine id as the tie-break.
- Open question 15: the outbox kind is `payment.taken`, and the body reads: "Payment of $5.00 taken. You still owe $3.00." Dollars and cents are formatted as `$` then whole dollars, then `.`, then two digits of cents.

## Proof
- R1: tests/test_payments.py::test_payment_covers_every_fine
- R2: tests/test_payments.py::test_receipt_number_is_required (parametrized: missing and blank)
- R3: tests/test_payments.py::test_result_gives_paid_and_balance
- R4: tests/test_payments.py::test_only_staff_take_payments (member and signed-out caller)
- R5: tests/test_payments.py::test_partial_payment_under_100_is_refused
- R6: tests/test_payments.py::test_payment_clearing_balance_may_be_under_100
- R7: tests/test_payments.py::test_payment_above_balance_is_refused (includes a member owing nothing)
- R8: tests/test_payments.py::test_oldest_fine_is_paid_first (also a test where two fines share a creation time, ordered by id)
- R9: tests/test_payments.py::test_replayed_receipt_takes_nothing
- R10: tests/test_payments.py::test_member_gets_one_message_with_amounts
- R11: tests/test_payments.py::test_message_names_no_work (member has an open loan of work "W-42")
- R12: tests/test_payments.py::test_taken_payment_writes_one_audit_entry
- R13: tests/test_payments.py::test_refused_payment_changes_nothing (one refusal case each for 409 and 400, checking fines, audit, outbox and payments rows)
- R14: tests/test_payments.py::test_unknown_member_is_not_found
- R15: tests/test_payments.py::test_amount_must_be_whole_cents (parametrized: "500", 5.5, missing, true)

## Risks
- Open questions are unresolved in the spec. If the product owner answers differently, the defaults above change in `payments.py` and in the tests that check them: 9 (receipt scope), 11 (audit kind), 12 (codes and status), 13 (zero amount), 14 (ordering), 15 (message text and kind). Detect: the failing test named in Proof.
- Replay with a different amount. The spec does not say what happens if a replay sends a different amount. The default returns the stored result and ignores the new amount. Detect: add a test if the answer is different.
- Rollback on a mid-payment failure (spec open question 2). `App.handle` rolls back on any exception, so a failure after the fine updates undoes them. No requirement covers this. Before release, check it once by making the audit insert raise in a test and confirming the balance did not move.
- Race conditions. The server is `wsgiref` in `__main__.py`, which handles one request at a time on one connection, so the balance check and the updates cannot interleave. If the server ever becomes threaded, two payments could spend the same balance, and two requests with the same new receipt_no could hit the unique constraint and return 500. Detect: a 500 with a unique-constraint error in the log.
- Per-fine payments still exist. `POST /fines/{id}/pay` changes `paid_cents` without writing a `payments` row, so a receipt cannot be replayed through it. Detect: none in tests; this is the intended state until open question 1 is answered.
- Privacy. The message and the audit entry carry only amounts, a receipt_no and ids. No loan, copy, work id or title is read in `payments.py`. Detect: R11's test, and a review of the imports in `payments.py`.
- Clock. Times come from `clock.stamp(clock.now())`, as the other modules do. A test that uses `FixedClock` sets creation times for R8. Detect: a flaky ordering test.

## Not in this change
- `POST /fines/{id}/pay` and `fines.pay`, which stay as they are until open question 1 is answered.
- Member self-service payment, closed-day checks, payment limits and member-specific rules (open questions 1, 3, 5 and 6).
- Sending mail. The outbox row is queued only; the mail service sends it.
- Changes to how fines are created or how much they are.
- Catalogue calls. The payment does not read titles.
- `lendline/config.py`, `outbox.py`, `audit.py`, `errors.py`, `tests/conftest.py` and `pyproject.toml` (no version bump).
- The existing migration `001_init.sql`.
