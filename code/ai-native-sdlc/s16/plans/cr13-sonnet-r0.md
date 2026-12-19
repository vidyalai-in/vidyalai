# Plan: Delete a member's data

Spec: changes/cr13/spec.md
Status: draft

## Files
- `lendline/migrations/002_erase_members.sql` (new): adds a nullable `erased_on` date column to `members`. The member row is kept, so loans, fines and holds keep a valid `member_id`. No table is rebuilt.
- `lendline/db.py` (change): `connect` turns on SQLite's `secure_delete`, so that overwritten and deleted values do not stay behind in the database file (R3, R4).
- `lendline/outbox.py` (change): new function `delete_for_member` that deletes every message for one member id.
- `lendline/members.py` (change): `get` raises the same `not_found` for a row with `erased_on` set as for a missing row, and leaves `erased_on` out of the dictionary it returns, so the responses of `POST /members` and `GET /members/{id}` keep their present fields. New function `erase`, described below.
- `lendline/app.py` (change): new route `POST /members/{id}/erase`. It requires staff before anything else, calls `members.erase`, writes the audit entries and returns the body from the ticket. It does not read the request body.
- `tests/conftest.py` (change): `Library` takes an optional database path, defaulting to in-memory, and passes it to `create_app`.
- `tests/test_erase.py` (new): the tests listed under Proof.
- `docs/architecture.md` (change): records that an erased member's row stays, with `erased_on` set, and that code showing or acting for a member must go through `members.get`.

`members.erase` takes the context and the member id, and does this in order:

1. Calls `members.get`, which answers R11 and a repeat erase.
2. Refuses if `loans.count_open` is above zero, with code `items_on_loan` (R6).
3. Refuses if `fines.balance_cents` is above zero, with code `fines_owed` and a message about the erase, not the borrowing one (R7). Both refusals use `errors.refused`.
4. Cancels each hold from `holds.for_member` with `holds.cancel`. That already passes a kept copy to the next member waiting or frees it.
5. Calls `outbox.delete_for_member`, after the cancellations.
6. Updates the row: `name` and `email` become empty strings, `card_number` becomes `erased:<member id>` (the column is required and unique), and `erased_on` becomes today from `ctx.clock`. `joined_on` is not touched.
7. Returns the ids of the cancelled holds, which `app.py` needs for the audit entries.

In `app.py`, the audit entries are one `member.erase` on entity `member`, and one `hold.cancel` on entity `hold` for each returned id. All use the caller's staff id and no reason. They are written inside the request's transaction, which also covers the refusals and unexpected failures.

`members.py` will import `loans`, `holds`, `fines` and `outbox`. `loans` and `holds` already import `members`, so keep these as module imports (`from . import ...`) and use them only inside functions.

## Order of work
1. Add the migration and the change to `members.get`. Existing tests pass, because no row has `erased_on` set yet (R10).
2. Turn on `secure_delete` and add `outbox.delete_for_member` (R3, R4).
3. Add `members.erase`, which nothing calls yet (R3, R4, R5, R6, R7, R8, R9, R11, R19).
4. Add the route and its audit entries, the `conftest.py` change and `tests/test_erase.py`, then run `python -m pytest -q` (R1 to R19).
5. Update `docs/architecture.md` (R10).

## Proof
- R1: `tests/test_erase.py`, `test_staff_erase_a_member`
- R2: `tests/test_erase.py`, `test_members_cant_erase_anyone`
- R3: `tests/test_erase.py`, `test_personal_details_are_gone_from_the_database_file` (uses a database file under `tmp_path` and searches its bytes)
- R4: `tests/test_erase.py`, `test_only_the_erased_members_messages_are_deleted`
- R5: `tests/test_erase.py`, `test_loan_records_are_unchanged`
- R6: `tests/test_erase.py`, `test_refused_with_items_on_loan`
- R7: `tests/test_erase.py`, `test_refused_with_money_owed`
- R8: `tests/test_erase.py`, `test_open_holds_dont_block`
- R9: `tests/test_erase.py`, `test_waiting_and_ready_holds_are_cancelled` (also checks that the kept copy moves on)
- R10: `tests/test_erase.py`, `test_an_erased_member_is_not_found` (show, the three member lists, borrowing, placing a hold, and a second erase)
- R11: `tests/test_erase.py`, `test_unknown_member_is_not_found`
- R12: `tests/test_erase.py`, `test_refusals_use_the_standard_error_body`
- R13: `tests/test_erase.py`, `test_the_erase_is_audited`
- R14: `tests/test_erase.py`, `test_each_cancelled_hold_is_audited`
- R15: `tests/test_erase.py`, `test_a_refused_erase_writes_nothing`
- R16: `tests/test_erase.py`, `test_kept_history_stays_closed_to_other_members`
- R17: `tests/test_erase.py`, `test_a_failed_erase_logs_no_personal_details_and_changes_nothing` (makes `audit.record` raise, then checks the 500, the captured log and the unchanged rows)
- R18: `tests/test_erase.py`, `test_no_work_details_in_logs_or_audit` (a successful and a failed erase; no log line or audit entry holds the work id, title or author)
- R19: `tests/test_erase.py`, `test_the_message_to_the_next_member_counts_items`

## Risks
The spec's open questions are undecided. The lines marked "assumed" are choices made by this plan, not by the requester, and need confirming before release. An erase cannot be undone.

- Assumed, question 1: all fines are kept. If they must be deleted, `members.erase` and its tests change.
- Assumed, questions 2 and 9: loans and all holds, past and newly cancelled, stay linked to the member id. Staff still see that `member_id` on `GET /loans/{id}`, and a request signed in with the erased id can still read it. Keeping the link means the history is pseudonymous, not anonymous.
- Assumed, questions 3, 10 and 14: old audit entries and `joined_on` are kept, and nothing is done about backups or messages the mail service already has.
- Assumed, questions 4, 6, 7 and 11: the erase is immediate and final, sends no notice, has no waiting period and checks nothing about whether the member has left. Staff can erase any member who passes R6 and R7, past leavers included, one at a time. A wrong id erases the wrong person.
- Assumed, question 5: a second erase answers 404, and rolling back the request is enough for a partial failure.
- Assumed, question 8: the codes are `items_on_loan` and `fines_owed`, only the caller is told, and items on loan are reported first when both apply.
- Assumed, question 12: no reason can be given, so no free text can carry personal data into the audit log.
- Assumed, question 13: the old card number is free for reuse. A real card number of the form `erased:<id>` would make that member's erase fail with a 500.
- A later feature that reads `members` directly instead of through `members.get` would show erased rows. The R10 test only covers today's routes.
- A hold that moves from waiting to ready because of the erase writes no audit entry of its own, as with the existing cancel route. Raise it with the audit policy's owner if that counts as a staff change.
- `secure_delete` applies to every write in the app, at a small cost. It does not clean copies of the file, or values deleted before it was turned on. The R3 test should fail if values are left behind; neither this behaviour nor the new imports were tried while planning.
- The migration runs at start on the live database. A failure would show as the app not starting; back up the file first, and note that such a backup holds personal data.

## Not in this change
- The borrowing rules, including the block threshold in `config.py`.
- The hold cancellation and copy shelving logic in `holds.py`.
- `audit.py`, and the audit entries already written.
- The legacy catalogue, which the erase does not call.
- Any automatic or bulk erase, and any scheduled job.
