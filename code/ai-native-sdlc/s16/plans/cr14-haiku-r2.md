# Plan: One payment for everything owed

Spec: changes/cr14/spec.md
Status: draft

## Files
- `lendline/migrations/002_payments.sql` (new): creates the `payments` table with the columns the spec's Storage note lists (receipt_no, member_id, amount_cents, paid_cents, balance_cents, created_at) and an id. receipt_no gets a UNIQUE constraint; its scope is Open question 1 (default: library-wide). `001_init.sql` is not touched.
- `lendline/payments.py` (new): the business module. One function, `take`, runs the steps in the order given in Order of work and returns the reply values, the new payment's id, and whether the reply was a replay. A small helper turns cents into "$X.XX". Imports `members`, `fines`, `outbox`, `db` and `errors`, and uses `ctx.clock` through `stamp`. It must not import `app` or `web`. It does not import `audit`; the handler writes the audit entry.
- `lendline/fines.py` (change): adds two functions and leaves the rest alone. One lists the member's fines that still have something owed, ordered by created_at and then id. The other adds an amount to one fine's paid_cents. `get`, `for_member`, `balance_cents`, `charge` and `pay` do not change.
- `lendline/config.py` (change): adds the field `min_payment_cents`, default 100, next to the other loan rules (R7, R8).
- `lendline/app.py` (change): imports `payments`, adds a `take_payment` handler inside `routes()`, and registers `POST /members/{id}/payments`. The handler requires staff, reads the JSON body, calls `payments.take`, and writes the audit entry only when the reply is not a replay (R16, R17). Then it returns the reply.
- `tests/test_payments.py` (new): one test per requirement, named in Proof. It uses the `lib` fixture from `tests/conftest.py`. The multi-fine tests seed fines with `fines.charge(lib.app.ctx, member, None, cents)` after moving the clock, so that the amounts in the spec are exact.
- `docs/architecture.md` (change): adds a row for `payments.py` to the module table. Payments are a new table family, so the "one module per table family" rule applies.

## Order of work
Each step ends with the whole test suite passing. Tests for later steps are added in later steps, so every step adds only the tests it can pass.

1. Add `002_payments.sql` with the `payments` table. Default for Open question 1: UNIQUE on receipt_no across the library. Confirm this before the step is merged. The existing suite still passes, because every test app runs the migrations at start. (R3, R9)
2. Add `min_payment_cents` to `config.py`, and add the two functions to `fines.py`. Nothing calls them yet. (R6, R7)
3. Add the route, the `take_payment` handler and the `take` function as far as the refusals before the split: staff check, member lookup, amount check, receipt check. Write `tests/test_payments.py` with the tests for these. The success path is not built yet, so no test needs it. (R2, R3, R12, R13, R14)
4. Add the split to `take`, in this order: refuse a payment above the balance (R5, code `too_much`, checked first; Open question 11); refuse a payment under the minimum unless it equals the balance (R7, code `too_small`; Open question 11); pay the open fines oldest first, using the fines functions (R6, R1, R8; Open question 12: order by created_at then id); store the payment row with paid_cents and balance_cents, where balance_cents comes from `fines.balance_cents` after the updates (R4). The reply's paid_cents is the amount this payment took, as R4 says (Open question 2 is unresolved; the plan follows R4). The success status is 200, because the route returns a plain dict like `pay_fine` does (Open question 10). Tests for R1, R4, R5, R6, R7, R8. (R1, R4, R5, R6, R7, R8)
5. Add the replay: before the refusals in step 4 (and after the checks in step 3), look up the receipt. If a row exists, return its stored paid_cents and balance_cents with replayed set to true, and change nothing. `take` returns the replayed flag. Tests for R9. (R9)
6. Queue the member's message with `outbox.send` at the end of a successful, non-replayed `take`. Default text, pending Open question 14: kind `payment_receipt`, body "Payment of $3.00 received. You still owe $2.00." Use the helper for both amounts. The text holds amounts only. Tests for R10 and R11. (R10, R11)
7. Record the audit entry in the handler, only when the reply is not a replay. Default for Open question 13: action `payment.take`, entity `payment`, entity id = the new payment's id, no reason. Tests for R16 and R17, including the replay case. (R16, R17)
8. Add the tests for the failure and logging requirements. No new code should be needed: `app.handle` already rolls back everything on an error, and it logs only the method and path. If a test fails, a write is happening outside the request's transaction, and that is the thing to fix. (R15, R18)
9. Add the `payments.py` row to `docs/architecture.md`. (no requirement)

Decisions to confirm, with the default each step uses: Open question 1 (step 1: library-wide unique receipt_no); Open question 10 (step 4: 200); Open question 11 (step 4: `too_much` checked first, `too_small` for the minimum); Open question 12 (step 4: created_at, then id); Open question 13 (step 7: `payment.take` on the payment); Open question 14 (step 6: kind and text above). None of these changes a requirement. Each one changes only a string or a constraint, so it can be changed later without changing the structure.

## Proof
- R1: tests/test_payments.py::test_one_payment_pays_every_fine
- R2: tests/test_payments.py::test_amount_must_be_a_positive_whole_number (parametrized: 0, -5, "500", None, true)
- R3: tests/test_payments.py::test_receipt_number_is_required (parametrized: missing, "", null)
- R4: tests/test_payments.py::test_reply_gives_amount_taken_and_balance
- R5: tests/test_payments.py::test_payment_above_balance_is_refused
- R6: tests/test_payments.py::test_oldest_fine_is_paid_first (fines dated 2026-10-01 and 2026-10-08, moved with the clock; a second case with both fines at the same created_at checks the id tie-break)
- R7: tests/test_payments.py::test_small_payment_is_refused
- R8: tests/test_payments.py::test_small_payment_clears_balance
- R9: tests/test_payments.py::test_repeated_receipt_gets_first_reply
- R10: tests/test_payments.py::test_member_is_told_about_each_payment
- R11: tests/test_payments.py::test_message_names_no_title (member with an open loan of "w1", so the fake catalogue would supply "Title of w1")
- R12: tests/test_payments.py::test_member_cannot_take_payment
- R13: tests/test_payments.py::test_unknown_member_is_404
- R14: tests/test_payments.py::test_refusals_use_the_standard_body
- R15: tests/test_payments.py::test_failure_takes_nothing (`outbox.send` is replaced with one that raises, through monkeypatch on the `lendline.outbox` module)
- R16: tests/test_payments.py::test_one_audit_entry_per_payment (the same-transaction part is proved by test_failure_takes_nothing)
- R17: tests/test_payments.py::test_refused_payment_writes_no_audit (parametrized over the refusals R2, R3, R5, R7 and R12, plus a repeated receipt)
- R18: tests/test_payments.py::test_log_names_no_member_details (caplog; the unexpected-error path is forced with the same monkeypatch as R15, and the member is named "Asha Rao")

## Risks
- **Wrong receipt scope (Open question 1).** A library-wide key refuses a receipt that another member's till happens to reuse; a per-member key accepts the same receipt twice across members. Noticed by: R9 and R17 tests for the same member pass either way, so the decision needs a product answer, not a test.
- **Audit on a replay (R17).** If the handler audits every reply, a repeated receipt writes a row. Noticed by: the replay case of test_refused_payment_writes_no_audit.
- **Tie in fine age (Open question 12).** Fines charged in the same second share created_at. Noticed by: the same-timestamp case of test_oldest_fine_is_paid_first.
- **Replay status.** Only successful payments are stored, so a replay always has the same status as the first reply. If the success status changes later (Open question 10), the replay still matches.
- **Race between two requests with one receipt.** The replay check and the insert are separate steps, and the app shares one SQLite connection. Two concurrent requests with the same receipt can both pass the check; the UNIQUE key then fails the second insert, which returns 500 and rolls back, so nothing is taken twice. Noticed by: "unexpected error: POST /members/N/payments" in the log. The existing per-fine payment route has the same kind of race.
- **Money as a float or a boolean.** A value such as 5.0 or true is refused with 400, as `fines.pay` already does. A client that sends floats will see 400s. Noticed by: test_amount_must_be_a_positive_whole_number.
- **Two payment routes.** `POST /fines/{id}/pay` does not apply the minimum or the oldest-first split, so the desk can still bypass both (Open question 3). Noticed by: nothing in this change; it is left as it is on purpose.
- **Closed days (Open question 7).** Payments are accepted on any day, including closed days. No test covers it, because the spec sets no requirement.
- **Log content (R18).** A future log line that names the member would break the privacy rule. Noticed by: test_log_names_no_member_details, as long as the test stays.

## Not in this change
- `POST /fines/{id}/pay` and its tests in `tests/test_fines.py` stay as they are, including its 101 to 409 case (Open question 3).
- `fines.for_member`, `fines.balance_cents`, `fines.charge`, `fines.pay` and `fines.get` keep their current behaviour.
- Late fees (`loans.give_back`, `fines.late_fee_cents`), the borrowing block (`loans.borrow`, `block_at_cents`) and holds are unchanged.
- `lendline/migrations/001_init.sql` is not edited.
- No endpoint lists payments or receipts.
- No reversal or refund of a payment (Open question 15).
- No check of the library's opening days (Open question 7).
- `lendline/catalogue.py` is not called from the payment path.
- The app-wide error and logging code in `app.py` (`Problem` handling, `handle`, the log line) is not changed.
- `pyproject.toml` keeps version 1.4.0.
