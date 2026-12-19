# Plan: Lend equipment

Spec: changes/cr15/spec.md
Status: draft

**Steps 1 to 3 can be built now. Step 4 waits for Q3 and step 5 waits for Q1.** The requester answered that they don't
know either one, so both need the product owner. Q2 is settled by answer 2 in the spec. Don't release before step 5:
until then equipment can't be added through the API, and an equipment loan has no correct due date or fee.

## Files
- `lendline/migrations/002_copy_kind.sql` (new): adds `kind` to `copies`, as in the spec's design notes, with a plain column addition.
- `lendline/migrations/003_equipment_identity.sql` (new): step 5, only if Q1's answer needs a schema change, such as making `work_id` optional.
- `lendline/copies.py` (change): adding a copy validates and stores the kind; step 5 applies Q1's identifier rules to equipment.
- `lendline/app.py` (change): the add-copy route passes the kind on, keeping a missing key distinct from an explicit `null`; step 5 passes on whatever Q1 adds. The hold route changes only if Q1 changes what a hold request names.
- `lendline/config.py` (change): the equipment values beside the book values: items at a time (step 3), loan days and daily fee (step 4).
- `lendline/loans.py` (change): borrowing picks its checks and loan length by the copy's kind; the open-loan counts are per kind; returning asks for the fee by kind.
- `lendline/fines.py` (change): the late fee takes the copy's kind; the balance stays as it is.
- `lendline/holds.py` (change): a returned or released equipment copy goes straight to available (step 3); placing a hold on equipment is refused (step 5).
- `tests/conftest.py` (change): a helper that makes an equipment copy, by writing the row directly until step 5 and through `POST /copies` after it.
- `tests/test_copies.py` (new): kind on adding and reading copies, and upgrading an existing database.
- `tests/test_equipment.py` (new): equipment lending, refusals, holds, audit, privacy and catalogue outage.
- `tests/test_loans.py` (change): pins the 1000-cent boundary for books.
- `tests/test_holds.py` (change): pins the hold limit and the days a returned book is kept.
- `README.md` (change): the opening description says members borrow equipment as well as books.

## Order of work
1. Before touching the code, add the tests that pin today's book rules not yet covered: the block boundary, the hold limit and the hold-shelf period. They pass as the code stands. (R13)
2. Add migration 002 and the kind handling for copies. A missing key means book, and any other value that isn't a valid kind, of any JSON type, is a bad request. For now that includes `"equipment"`, so no equipment can be created through the API before Q1 is answered. Treating `null` as a bad request is provisional until Q9 is answered. Add the tests in `tests/test_copies.py`. (R1, R2 book half, R3, R4, R5, R14)
3. Add the equipment test helper (it can use a made-up `work_id` while the column is required) and the lending rules that don't depend on Q1 or Q3. (R6, R9, R10, R11, R14, R16 to R22)
   - Borrowing equipment is refused if anything is owed or the member already has equipment out. The ten-loan check applies to book borrowing only, and its count leaves out equipment (answer 2 and R11).
   - A returned equipment copy goes straight to available without looking for holds.
   - The new refusals need `code` values, and Q11 is open. Use `fines_owed` for owing and `equipment_limit` for a second item, both provisional. Tests check that a code is present, not which.
   - Until step 4, an equipment loan still gets the book loan length and fee. No test in this step may assert either for equipment.
4. **Waits for Q3.** Add the equipment loan length and daily fee, and choose them by kind on borrow and return, following Q3's answer on when counting starts and on closed days. `Config.is_open` exists but loans and fines don't use it today; if the answer needs it, use it for equipment only. (R7, R8, R15)
5. **Waits for Q1.** Accept equipment in `POST /copies` with the identifier Q1 names, adding migration 003 if needed; refuse holds on equipment; switch the test helper to the API. Q1 also decides how a hold request can point at equipment at all. (R2 equipment half, R12, R23, R14)
   - If migration 003 has to rebuild `copies`, follow SQLite's table-rebuild procedure: foreign keys off before the transaction starts, copy and rename inside one transaction, check foreign keys, then turn them on again. Extend the upgrade test to a database that has loans and holds.
   - If Q1 brings in a catalogue lookup, follow the spec's last design note.

## Proof
- R1: `tests/test_copies.py::test_reading_a_copy_shows_its_kind` (book in step 2; the equipment case is added in step 3)
- R2: `tests/test_copies.py::test_a_copy_is_added_with_the_given_kind` (book in step 2; the equipment case waits for Q1)
- R3: `tests/test_copies.py::test_no_kind_means_book`
- R4: `tests/test_copies.py::test_existing_copies_become_books` (builds a database file from `001_init.sql` alone, records it as applied, adds a copy, then starts the app on it)
- R5: `tests/test_copies.py::test_unknown_kind_is_refused_and_adds_nothing` (include a number, a list and an object)
- R6: `tests/test_equipment.py::test_equipment_is_lent_and_returned`
- R7: `tests/test_equipment.py::test_equipment_is_due_after_the_equipment_loan_period` (waits for Q3; add the closed-day cases from its answer)
- R8: `tests/test_equipment.py::test_late_equipment_is_charged_the_equipment_fee` (waits for Q3; add the closed-day cases from its answer)
- R9: `tests/test_equipment.py::test_one_piece_of_equipment_at_a_time`
- R10: `tests/test_equipment.py::test_owing_anything_blocks_equipment_but_not_books`
- R11: `tests/test_equipment.py::test_equipment_is_outside_the_book_loan_limit` (both directions: the spec's example, and answer 2's member with a full set of book loans)
- R12: `tests/test_equipment.py::test_nobody_can_hold_equipment` (waits for Q1; member and staff)
- R13: all existing tests, plus `tests/test_loans.py::test_owing_under_the_block_still_borrows`, `tests/test_holds.py::test_hold_limit` and `tests/test_holds.py::test_ready_hold_is_kept_for_the_set_days`
- R14: `tests/test_equipment.py::test_refusals_use_the_error_shape` (the bad-kind 400 in step 2 is checked in the R5 test, the hold refusal in the R12 test)
- R15: `tests/test_equipment.py::test_equipment_money_and_time_formats` (waits for Q3)
- R16: `tests/test_equipment.py::test_loan_list_includes_equipment`
- R17: `tests/test_equipment.py::test_other_members_cannot_see_equipment_loans` (the loan, the loan list, fines and holds)
- R18: `tests/test_equipment.py::test_staff_lending_and_returning_equipment_is_audited`
- R19: `tests/test_equipment.py::test_refused_equipment_loan_writes_nothing`
- R20: `tests/test_equipment.py::test_equipment_logs_hold_no_personal_details`
- R21: `tests/test_equipment.py::test_logs_and_audit_hold_no_item_details`
- R22: `tests/test_equipment.py::test_equipment_actions_queue_no_titles_or_authors` (no equipment message is planned while Q10 is open, so assert the outbox stays empty)
- R23: `tests/test_equipment.py::test_equipment_works_with_the_catalogue_down` (waits for Q1)

## Risks
- Upgrading a live database: migrations are not applied atomically with their `schema_version` row, so an interruption between the two makes the next start fail on a duplicate column. Back up the database first; a failed start is the signal.
- Rolling back after equipment exists: the old code ignores `kind` and would lend equipment under book rules. Check for equipment copies and open equipment loans before rolling back.
- Book behaviour changes by accident in the shared borrow, return and shelve paths. The existing tests and step 1's tests should catch it.
- Equipment fees count toward the book block, because the balance sums every fine. This leaves current behaviour in place while Q7 is open; if the owner says they shouldn't count, `fines.py` and the book borrow check change. It would show as members refused books after a late laptop.
- A repeated `POST /copies` for equipment makes a second record (Q8). Once Q1 is answered, check whether the identifier should be unique.
- Holds are placed by `work_id`. If Q1 gives equipment work ids that books can share, refusing by work id would also block book holds. Test a book hold alongside equipment in step 5.

## Not in this change
- Book lending rules.
- Age, deposit or total-stock limits, and lost, damaged or unreturned equipment (Q4 to Q6).
- Due or overdue messages and scheduled jobs (Q10).
- Refusing repeated requests (Q8).
- The loan, hold and fine response fields: loans don't gain a `kind`.
- `001_init.sql`, the catalogue client, authentication and the audit writer.
