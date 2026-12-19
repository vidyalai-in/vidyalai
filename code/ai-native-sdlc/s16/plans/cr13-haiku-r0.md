# Plan: Delete a member's data

Spec: changes/cr13/spec.md
Status: draft

## Files
- `lendline/migrations/002_erase.sql` (new): rebuild `members` so `name`, `email` and `card_number` are nullable (`card_number` stays UNIQUE), add `erased_at TEXT`, copy every existing row across, keep `joined_on`. Runs once, after `001_init.sql`.
- `lendline/db.py` (changed): `connect` turns `foreign_keys` off while migrations run and back on after them, and runs `PRAGMA foreign_key_check` once migrations are done, so the table rebuild in 002 does not fail or cascade through `loans`, `holds`, `fines` and `outbox`.
- `lendline/members.py` (changed): `get` treats a row with `erased_at` set as not found. New `erase` clears `name`, `email` and `card_number` and sets `erased_at` from `ctx.clock.now()`.
- `lendline/outbox.py` (changed): new `delete_for_member` removes every outbox row for one `member_id`. `send` is unchanged.
- `lendline/erasure.py` (new): `erase_member(ctx, id_)`. In order: `members.get` (404); refuse `items_on_loan` if `loans.count_open` is above zero; refuse `fines_owed` if `fines.balance_cents` is above zero; cancel each open hold with `holds.cancel` and collect the ids; `outbox.delete_for_member`; `members.erase`. Returns the cancelled hold ids. Imports only `members`, `loans`, `fines`, `holds`, `outbox`, `errors`. Nothing imports it except `app.py`, so there is no cycle.
- `lendline/app.py` (changed): new `POST /members/{id}/erase` route, registered next to the other member routes. Calls `caller` and `require_staff` first, then `erasure.erase_member`. On success, writes `audit.record` with action `member.erase`, entity `member`, id = the member id, then one `hold.cancel` entry per cancelled hold, entity `hold`. Returns `{"erased": true}` with status 200.
- `docs/architecture.md` (changed): one row in the module table for `erasure.py`.
- `tests/test_erase.py` (new): one test per requirement, plus the migration test listed under R3.

`tests/conftest.py`, `lendline/holds.py`, `lendline/loans.py`, `lendline/fines.py`, `lendline/audit.py` and `lendline/errors.py` are not changed. `lendline/catalogue.py` and `lendline/copies.py` are not called by the erase.

## Order of work
1. Add `002_erase.sql` and the foreign-key handling in `db.py`. Existing 24 tests still pass on a fresh database. (R3)
2. `members.py`: hide erased rows from `get`; add `erase` that clears the three fields and sets `erased_at`. (R3, R5)
3. `outbox.py`: add `delete_for_member`. (R7)
4. `erasure.py`: the checks, the hold cancellation, the message deletion and the row clear, in that order, so a refusal happens before any write. Loan rows are never touched. (R2, R6, R8, R9, R10, R11, R15)
5. `app.py`: the route, the staff check first, the audit entries after a successful call. Add the `docs/architecture.md` row. (R1, R4, R12, R13; R11 for the no-audit-on-refusal path)
6. `tests/test_erase.py`: the tests in the Proof section. Run the full suite. (all)

## Proof
- R1: tests/test_erase.py, test_only_staff_can_erase (a member erasing their own record gets 403; the name is still there on `GET /members/7`)
- R2: tests/test_erase.py, test_an_active_member_with_nothing_open_can_be_erased
- R3: tests/test_erase.py, test_name_email_and_card_number_are_cleared; test_migration_keeps_existing_members_and_their_links (a database at 001 with a member, a loan and a fine is migrated, and the rows and links are still there)
- R4: tests/test_erase.py, test_a_successful_erase_replies_erased_true
- R5: tests/test_erase.py, test_an_erased_member_is_not_found (`GET /members/7`, `/loans`, `/holds` and `/fines` each give 404 `not_found`)
- R6: tests/test_erase.py, test_loan_records_stay_after_an_erase (the loan keeps its three values and its copy)
- R7: tests/test_erase.py, test_messages_to_the_member_are_deleted (member 8's message stays)
- R8: tests/test_erase.py, test_open_holds_are_cancelled_and_do_not_block
- R9: tests/test_erase.py, test_items_on_loan_block_the_erase
- R10: tests/test_erase.py, test_money_owed_blocks_the_erase; test_a_fine_paid_in_full_does_not_block
- R11: tests/test_erase.py, test_a_refused_erase_changes_nothing (hold stays `waiting`, name stays, audit row count unchanged)
- R12: tests/test_erase.py, test_a_successful_erase_writes_one_audit_entry
- R13: tests/test_erase.py, test_each_cancelled_hold_gets_its_own_audit_entry
- R14: tests/test_erase.py, test_erase_puts_no_personal_data_or_titles_in_the_audit_log_or_the_app_log (uses pytest `caplog` and the audit table)
- R15: tests/test_erase.py, test_a_hold_handed_over_by_an_erase_message_names_no_title

## Risks
- **The members table rebuild (R3).** SQLite cannot drop `NOT NULL` in place, so 002 rebuilds the table. With foreign keys on, that rebuild fails or cascades. Caught by: the migration test under R3 and `PRAGMA foreign_key_check` at start-up. Note that `db.connect` runs `PRAGMA foreign_keys = ON` before `migrate`, so the `db.py` change is needed.
- **Defaults taken for the spec's open questions.** The requester answered "I don't know" to every question in the spec. The plan builds the defaults in the spec's Design notes and does not decide them: fines kept with the member link (Q1); loan link kept (Q2); existing audit rows unchanged (Q3); erase immediate and final, no notice (Q4); a second erase gives 404 because `members.get` hides the row (Q5); records of members who left earlier are erased by the same call, with no separate backfill (Q6); no waiting period (Q7); 409 codes `items_on_loan` and `fines_owed`, with message text chosen by the engineer (Q8); no leaving marker, so staff's word decides (Q9); status 200 (Q10); unsent outbox rows deleted (Q11); a ready hold is cancelled with `holds.cancel`, so the copy goes to the next waiting member and that member gets a message (Q12); closed holds keep their member link (Q13); `joined_on` kept (Q14); no reason taken from staff (Q15). If the answer to Q1, Q2, Q11 or Q12 changes, the matching steps and tests change.
- **Erase cannot be undone (Q4).** A wrong erase cannot be reversed. It is noticed through the `member.erase` audit row and the 404 that follows.
- **Unsent messages lost (Q11).** Deleting unsent outbox rows means a member may never get a message that was queued before the erase. It is noticed only by a complaint, since no log is written for it.
- **R5 and `GET /loans/{id}`.** R5 reads "looking up their loans" as 404. The design only covers the member-scoped reads, because `GET /loans/{id}` does not call `members.get`. After an erase that route still returns the loan with `member_id`, as Q2 leaves open. Decide before step 4; if a 404 is wanted, `show_loan` needs its own check.
- **New `erased_at` key.** `GET /members/{id}` uses `SELECT *`, so live members gain a `erased_at: null` key. A client that rejects unknown keys would notice. Check the client that reads this route.
- **R14 by accident.** `App.handle` logs the request path on an unexpected error. The path holds only the member id, but a future change to log the body would leak personal data. The R14 test covers the erase path only.

## Not in this change
- The legacy catalogue (titles, authors, `catalogue.py`): not called and not changed.
- Loan rows, their dates and their copy links (R6): not changed, so `loans.py` is not touched.
- Existing audit entries about the member's loans, holds and fines (Q3): not changed.
- Self-service erase by a member, a scheduled or bulk erase, and any `POST /jobs/` job (out of scope in the spec).
- Export of a member's data before the erase.
- `joined_on` on the erased row (Q14): kept.
- The existing `cancel_hold` route and `holds.cancel`: their behaviour is reused, not changed.
- The library policies in `docs/policies/`: not edited.
