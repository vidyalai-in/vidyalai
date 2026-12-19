# Plan: Delete a member's data

Spec: changes/cr13/spec.md
Status: draft

## Files
- `changes/cr13/plan.md` (new): this plan.
- `lendline/migrations/002_erase_member.sql` (new): adds a nullable `erased_at TEXT` column to `members`. `001_init.sql` is not edited. The name, email and card number columns stay as they are, because they are `NOT NULL` and the card number is `UNIQUE`; they are cleared by writing placeholder values (see Risks).
- `lendline/erasure.py` (new): the erasure itself. In order: look up the member (404), refuse if the member has open loans (409, code `items_on_loan`) or owes money (409, code `fines_owed`), then cancel each open hold and write one `hold.cancel` audit entry per hold, delete the member's outbox rows, clear name, email and card number and set `erased_at`, and write one `member.erase` audit entry for the member. All writes go through the existing modules; the module does not open or commit a transaction of its own. Reads and writes the time only through the clock. (R2, R3, R4, R5, R6, R7, R8, R13, R14, R15, R16, R17, R18)
- `lendline/app.py` (change): add `POST /members/{id}/erase` to `routes()`. The handler calls `require_staff` on the caller first, then the erasure function with the member id and the staff id, and returns `{"erased": true}` with status 200. (R1, R12)
- `lendline/members.py` (change): `get()` treats a member with `erased_at` set as missing and raises `not_found`. This makes the member page, its loans, holds and fines lists, and borrowing and placing holds for that member all give 404. (R11; see Risks)
- `lendline/outbox.py` (change): add a function that deletes every outbox row addressed to one member. (R8)
- `docs/architecture.md` (change): add a row for `erasure.py` to the module table. (documentation of the new module)
- `tests/test_erasure.py` (new): one test per requirement in Proof, built on the `lib` fixture in `tests/conftest.py`. Fines for the R4 test come from a late return, as `test_loans.py::test_late_return_charges_a_fine` does it.

Not changed, reused as they are: `lendline/holds.py` (`for_member`, `cancel`), `lendline/loans.py` (`count_open`), `lendline/fines.py` (`balance_cents`), `lendline/audit.py` (`record`), `lendline/auth.py`, `lendline/clock.py`, `lendline/config.py`, `lendline/migrations/001_init.sql`, `lendline/db.py`, `docs/policies/*`, `tests/conftest.py`.

## Order of work
1. Add the migration that adds `erased_at`, and make `members.get` treat an erased member as missing. Nothing sets `erased_at` yet, so no behaviour changes and the existing tests still pass. (R11, R7)
2. Add the route and the erasure function with the checks only: staff only, member lookup, the open-loan and money-owed refusals, and nothing written on refusal. The success path is not reached yet. (R1, R2, R3, R4, R15)
3. Cancel open holds in the erasure, with one `hold.cancel` audit entry per hold, and return `{"erased": true}` on success. (R5, R6, R14, R12, R19)
4. Delete the member's outbox rows and clear the name, email and card number, and set `erased_at`. (R8, R7, R17)
5. Write the `member.erase` audit entry, and add the tests for the kept loan records and their protection and for the audit and log rules. Check that a failure in the middle keeps nothing. (R13, R9, R10, R16, R18)

## Proof
- R1: `tests/test_erasure.py::test_only_staff_can_erase` (a member erasing themselves gets 403, a request with no sign-in headers gets 403, and the record is unchanged)
- R2: `tests/test_erasure.py::test_unknown_member_is_not_found`
- R3: `tests/test_erasure.py::test_an_open_loan_refuses_the_erasure`
- R4: `tests/test_erasure.py::test_money_owed_refuses_the_erasure` (unpaid fine gives 409; the same fine paid in full does not)
- R5: `tests/test_erasure.py::test_a_waiting_hold_does_not_block`
- R6: `tests/test_erasure.py::test_open_holds_are_cancelled` (ready hold ends `cancelled` and its copy becomes `available`)
- R7: `tests/test_erasure.py::test_name_email_and_card_number_are_cleared`
- R8: `tests/test_erasure.py::test_outbox_rows_for_the_member_are_deleted` (rows for another member stay)
- R9: `tests/test_erasure.py::test_loan_records_are_kept`
- R10: `tests/test_erasure.py::test_kept_loan_is_readable_only_by_staff_and_the_member` (new test; `tests/test_loans.py::test_members_cant_see_each_others_loans` covers only live loans)
- R11: `tests/test_erasure.py::test_erased_member_page_is_not_found`
- R12: `tests/test_erasure.py::test_success_replies_erased_true`
- R13: `tests/test_erasure.py::test_erasure_writes_one_audit_entry_for_the_member`
- R14: `tests/test_erasure.py::test_each_cancelled_hold_is_audited`
- R15: `tests/test_erasure.py::test_a_refused_erasure_writes_nothing` (parametrised over the 403, 404 and 409 cases; checks rows and audit log)
- R16: `tests/test_erasure.py::test_a_failure_part_way_keeps_nothing` (a function that runs after the hold is cancelled is made to raise; the name, the hold and the audit log are unchanged)
- R17: `tests/test_erasure.py::test_no_personal_data_in_the_application_log` (uses `caplog`)
- R18: `tests/test_erasure.py::test_no_work_id_next_to_a_member_id_in_log_or_audit` (uses `caplog` and the audit rows)
- R19: `tests/test_erasure.py::test_queued_messages_say_counts_not_titles` (member 6 gets one row starting "1 item" with no work id)

## Risks
- **Erased members get 404 on more than the page (spec open question 14).** `members.get` is shared, so the member's loans, holds and fines lists, borrowing and placing holds also give 404 for an erased member. The spec requires only the page (R11). If the product owner wants the lists to keep working, move the check into the member page handler only, and borrowing must still refuse erased members. Noticed by the tests in Proof for R11, and by any existing test of those routes that starts failing.
- **Placeholder card number can collide.** Cleared card numbers are written as `erased-<id>`, because the column is `UNIQUE` and `NOT NULL`. If staff later type that exact card number for a new member, `POST /members` hits the unique constraint and returns 500 with the log line "unexpected error". Noticed by that 500 and the log line. The fix is to refuse that card form at add, which is a change outside this spec.
- **Choices the spec left to me.** The audit action for the erasure is `member.erase` (spec open question 15). The refusal codes are `items_on_loan` and `fines_owed`; the second reuses the code that loans already uses for money owed (spec open question 9). The success status is 200, as for the other action routes (open question 8). Each is one constant or one line; change them if the owners choose differently.
- **Rollback depends on the app's transaction.** The erasure must not call BEGIN or COMMIT itself. `App.handle` does both, so a failure in any step rolls back all of them. Noticed by the R16 test.
- **Ready holds of the erased member pass the copy on.** Cancelling a ready hold calls the existing shelve step, which queues a "1 item ... is ready" message for the next waiting member. That row is addressed to someone else and is kept. Noticed by the R19 test, which checks that message.
- **Time.** `erased_at` is set from the clock, not from `datetime.now`, so tests with `FixedClock` see a fixed value. Noticed by a test that compares the value.
- **Existing databases.** The migration runs when the app connects, so an existing database gets the new column on its next start. The change only adds a nullable column, so no data is touched.

## Not in this change
- Fine records stay as they are, with their member id and amounts (spec open question 1).
- Existing audit entries about the member stay as they are (open question 2).
- `joined_on` is kept (open question 10).
- Loan records keep their member id; they are not made anonymous (open question 13).
- Outbox rows for other members, and the mail service, are not changed; nothing is sent from here.
- No scheduled erasure, no `/jobs` entry, no undo, and no notice to the member (open questions 3, 4, 5).
- Repeating the erasure still gives 404, because the member is no longer found (open question 7).
- Sign-in headers and the gateway are not changed.
- The catalogue client and its policy are not used.
- No change to `docs/policies/*` or `README.md`.
