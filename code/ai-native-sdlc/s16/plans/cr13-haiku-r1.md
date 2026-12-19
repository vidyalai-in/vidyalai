# Plan: Delete a member's data

Spec: changes/cr13/spec.md
Status: draft

## Files
- `lendline/app.py` (change): add the route `POST /members/{id}/erase` in `routes()`, and the sequence it runs: staff check, 404 check, the two 409 checks, cancel the open holds with one `hold.cancel` audit entry each, delete the member's outbox rows, blank the member row, write one `member.erase` audit entry, answer `{"erased": true}`. The sequence stays in the route, not in `members.py`: `loans.py` and `holds.py` already import `members.py`, so `members.py` cannot import them back without a cycle.
- `lendline/members.py` (change): add `erase(ctx, id_)`, which sets `name`, `email` and `card_number` to NULL on the member row and leaves `id` and `joined_on` alone (R4).
- `lendline/outbox.py` (change): add `delete_for_member(ctx, member_id)`, which removes the outbox rows for that member id and no others (R5).
- `lendline/migrations/002_erase.sql` (new): rebuilds `members` so that `name`, `email` and `card_number` accept NULL, keeps `card_number` UNIQUE, `joined_on` NOT NULL and every existing id (R4). See Risks for how to do the rebuild.
- `tests/test_erase.py` (new): one test per requirement in Proof, and the migration test named in Risks. Uses the `Library` helper in `tests/conftest.py` as it is.

## Order of work
1. Add the route with the staff check (403) and then the not-found check (404), in that order, and nothing else. Only refusals are tested at this step; a valid request is not released until step 5. (R1, R2)
2. Add the two 409 checks before any write: open loans through `loans.count_open` above 0, and balance through `fines.balance_cents` above 0. The error codes are blocked on spec question 12. (R3, R10)
3. Cancel the open holds: `holds.for_member` lists them, `holds.cancel` cancels each, and the route writes one `hold.cancel` audit entry per hold. Holds already closed are not listed, so they are not touched. The copy kept for a cancelled ready hold passes on through the existing `shelve`. (R6, R7, R12)
4. Delete the member's outbox rows with `outbox.delete_for_member`. The hold-ready messages from step 3 go to other members and are not deleted. (R5, R16)
5. Add migration 002 and `members.erase`. Then the route writes the `member.erase` audit entry and answers 200 `{"erased": true}`. Before this step, spec question 5 (NULL or placeholder) must be settled. (R4, R8, R9, R11)
6. Privacy checks. No code: the tests check that no log line and no audit row carries personal data or a work id beside a member id, and that loans stay closed to other members. (R14, R15, R17)
7. All-or-nothing check. No code: `handle()` in `app.py` already rolls back on an error. The test shows that the changes from steps 3 to 5 roll back together. (R13)

## Proof
- R1: `tests/test_erase.py` `test_only_staff_can_erase`
- R2: `tests/test_erase.py` `test_unknown_member_is_not_found`
- R3: `tests/test_erase.py` `test_open_loan_refuses_erasure` and `test_any_amount_owed_refuses_erasure` (100 cents owed, below the 1000-cent borrowing threshold)
- R4: `tests/test_erase.py` `test_name_email_and_card_number_are_removed`
- R5: `tests/test_erase.py` `test_member_messages_are_deleted_and_others_kept`
- R6: `tests/test_erase.py` `test_open_holds_are_cancelled_and_closed_ones_are_not`
- R7: `tests/test_erase.py` `test_kept_copy_passes_to_next_waiting_member`
- R8: `tests/test_erase.py` `test_loan_records_are_kept`
- R9: `tests/test_erase.py` `test_success_answers_erased_true`
- R10: `tests/test_erase.py` `test_refused_erasure_changes_nothing` (403, 404 and 409 cases; compares the rows and `audit_log` before and after)
- R11: `tests/test_erase.py` `test_erasure_writes_one_audit_entry`
- R12: `tests/test_erase.py` `test_each_cancelled_hold_is_audited`
- R13: `tests/test_erase.py` `test_failure_part_way_keeps_everything` (an error is raised after hold 1 is cancelled; the hold stays `waiting` and the name stays)
- R14: `tests/test_erase.py` `test_no_personal_data_in_logs` (uses pytest `caplog`)
- R15: `tests/test_erase.py` `test_no_work_id_beside_member_id` (checks `audit_log` and `caplog`)
- R16: `tests/test_erase.py` `test_hold_ready_message_names_no_title`
- R17: `tests/test_erase.py` `test_kept_loans_stay_private_after_erasure` (existing behaviour in `require_self_or_staff`; the test covers the erased member's loans)

## Risks
- **Blank values (spec question 5, unresolved).** The spec's design uses NULL, which needs a table rebuild, because SQLite cannot drop NOT NULL in place. NULL is safe for `card_number` UNIQUE, since SQLite allows several NULLs in a UNIQUE column. The alternative is a unique placeholder such as `erased-<id>`, which needs no migration. Settle this before step 5. Noticed by: R4 fails.
- **The rebuild can break the foreign keys.** `db.connect` turns foreign keys on. `ALTER TABLE ... RENAME` on the old `members` before the drop would rewrite the references in `loans`, `holds`, `fines` and `outbox` to point at the old table. The migration must create `members_new`, copy every row with its id, drop `members`, rename `members_new` to `members`, and switch foreign keys off for the rebuild and back on after it. `PRAGMA foreign_keys` does nothing inside a transaction, and `migrate()` runs the file with `executescript` without a wrapping transaction, so the file must not start one. Noticed by: the migration test below, an extra test that is not a requirement: build a database at 001, add a member, a loan and a hold, apply 002, then check that the loan still points at the member and that `PRAGMA foreign_key_check` returns no rows.
- **The migration is not atomic.** `migrate()` records 002 only after the script ends, so a failure part-way leaves `members` missing. Back up the database file before deploying, and run the migration on a copy first.
- **Repeat erasure (spec question 2).** After the first erasure the member row still exists. A second POST passes the checks, so it answers 200 and writes a second audit entry. No proof covers this until question 2 is answered; add a test then.
- **Reading an erased member (spec question 10).** The answer given there says `GET /members/{id}` gives 404 afterwards, but no numbered requirement says so, so this plan does not build it. Without it, the member route returns a row of NULLs. Add a requirement, and a way to tell an erased member apart, before step 5.
- **Status code and 409 codes (spec questions 11 and 12).** The tests assert 200 and the 409 status only. The error code strings are open, and step 2 is blocked until they are set.
- **Audit action names.** `member.erase` is new and `hold.cancel` already exists. The spec proposes both for the owner to confirm. If the name changes, change step 5 and the R11 test together.
- **Logs on unexpected errors.** The 500 handler in `app.py` logs the traceback, and exception text can carry values. R14 is tested on the normal path only.
- **Scheduled erasure (spec question 3).** Not built. If it is ever run as a job, audit rule 3 conflicts with R11 and R12, so that must be settled first.

## Not in this change
- Closed holds (spec question 9): `collected`, `expired` and `cancelled` holds keep the member id and the work id, as they do today.
- Paid fines (spec question 1) and loan record retention (spec question 6): no fines or loans are deleted.
- The copy at the mail service (spec question 8), telling the member (question 7), members who left before this is built (question 4), and a reason on the audit entry (question 13).
- `holds.py`, `loans.py`, `fines.py`, `copies.py`, `audit.py`, `config.py`, `tests/conftest.py`, the docs, and the spec and intent files stay as they are.
