# Plan: Lend equipment

Spec: changes/cr15/spec.md
Status: draft

## Files
- `lendline/migrations/002_equipment.sql` (new): add `copies.kind`, TEXT, NOT NULL, DEFAULT 'book', CHECK limited to 'book' and 'equipment'. No backfill; existing rows become books.
- `lendline/copies.py` (change): `add(ctx, work_id, kind="book")` refuses any kind other than 'book' or 'equipment' with a 400 before inserting, and stores the kind. Add `work_kinds(ctx, work_id)`, which returns the set of kinds of the copies recorded under a work, for holds.py. `get` and `set_status` are unchanged.
- `lendline/app.py` (change): `add_copy` passes `request.json().get("kind", "book")` to `copies.add`. Absent means book; an explicit null is refused (see Risks). No new routes; the staff check stays. `show_copy` and the loan and hold views are unchanged.
- `lendline/config.py` (change): add `equipment_loan_days` (3) and `equipment_fine_per_day_cents` (500) beside the book values. The "owes anything" check needs no number.
- `lendline/fines.py` (change): `late_fee_cents(ctx, due_on, returned_on, per_day_cents)` takes the per-day rate from the caller instead of reading the book rate. Its only caller is `loans.give_back`.
- `lendline/loans.py` (change): `count_open` joins `copies` and counts only book loans. `borrow` keeps the existing book path and adds an equipment path (see Order of work, step 3). `give_back` reads the copy's kind, uses the equipment rate for equipment, and for equipment sets the copy to available instead of calling `holds.shelve`.
- `lendline/holds.py` (change): `place` refuses, with 409, a hold on a work whose copies are all equipment (`copies.work_kinds` returns only 'equipment'). `shelve` is unchanged.
- `tests/conftest.py` (change): `Library.copy(work="w1", kind="book")` passes the kind to `POST /copies`.
- `tests/test_copies.py` (new): tests for R1 to R6, including the migration test for R3.
- `tests/test_equipment.py` (new): tests for R7 to R11, R13, R14, R16 to R20.
- `tests/test_holds.py` (change): one test for R12.
- `tests/test_loans.py` (change): one boundary test for R15.

No doc changes. `docs/architecture.md` still describes the modules correctly, since no module is added.

## Order of work
1. Add the migration, kind validation in `copies.add`, and the kind handling in `app.add_copy`, with `tests/test_copies.py` and the `conftest.py` helper. Existing tests pass, since copies default to books. (R1, R2, R3, R4, R5, R6)
2. Add the equipment numbers to `config.py` and the per-day rate parameter to `fines.late_fee_cents`. Pass the book rate from `give_back`. Behaviour is unchanged, so existing tests pass. (R15)
3. In `loans.py`, make `count_open` count only book loans, and add the equipment path to `borrow`: the balance check (any amount above 0), the one-open-equipment-loan check, the available-status check, and the 3-day due date. Keep the book path as it is. Put the clock at `Library(start="2026-12-14T10:00:00")` in the equipment tests, so the due dates match the spec examples. Add the `test_equipment.py` loan tests and the `test_loans.py` boundary test. (R7, R8, R10, R11, R14, R15)
4. In `give_back`, use the equipment rate for an equipment loan, and for an equipment copy set it to available without calling `holds.shelve`. The R13 test puts a book copy of the same work on the shelf first, so that the hold can be placed (R12 is not yet in place). (R9, R13)
5. Add `copies.work_kinds` and the refusal in `holds.place`, with the R12 test in `tests/test_holds.py`. (R12)
6. Add the audit and privacy tests. These should pass against the code from steps 1 to 5 without code changes. If one fails, fix the code it exposes and record it here. (R16, R17, R18, R19, R20)

Error codes, used until OQ9 is answered: an equipment loan refused for owing money uses the existing `fines_owed` (409); a second equipment loan uses `already_has_equipment` (409); a hold on equipment uses `equipment_no_hold` (409); an equipment copy that is not available uses the existing `not_available` (409).

Order of checks in `borrow`, a choice made because OQ9 is open: member and copy loaded; balance check (book: at least 1000 cents, as today; equipment: above 0); then for books the 10-loan limit and for equipment the one-piece check; then the copy's status. Each equipment refusal leaves no rows behind, because `app.handle` rolls back.

## Proof
- R1: `tests/test_copies.py::test_staff_add_equipment_copy`
- R2: `tests/test_copies.py::test_copy_without_a_kind_is_a_book`
- R3: `tests/test_copies.py::test_copy_stored_before_the_migration_is_a_book` (builds a database with only `001_init.sql` applied, inserts a copy, then runs the migrations and reads the kind)
- R4: `tests/test_copies.py::test_other_kinds_are_refused` (parametrised over "laptop", "", "Book", 5 and null; checks 400 and that no copy row is added)
- R5: `tests/test_copies.py::test_show_copy_returns_the_kind` (member GETs an equipment copy)
- R6: `tests/test_copies.py::test_members_cannot_add_equipment` (403, and no copy row added)
- R7: `tests/test_equipment.py::test_member_borrows_available_equipment`
- R8: `tests/test_equipment.py::test_equipment_loan_is_due_in_3_days`
- R9: `tests/test_equipment.py::test_late_equipment_return_costs_500_cents_a_day`
- R10: `tests/test_equipment.py::test_equipment_loans_do_not_count_toward_the_limit`
- R11: `tests/test_equipment.py::test_only_one_piece_of_equipment_at_a_time`
- R12: `tests/test_holds.py::test_no_hold_on_an_equipment_only_work`
- R13: `tests/test_equipment.py::test_returned_equipment_is_not_set_aside_for_a_hold` (also checks the outbox is empty)
- R14: `tests/test_equipment.py::test_owing_anything_blocks_equipment` (a 25-cent book fine, from one day late)
- R15: `tests/test_loans.py::test_book_block_starts_at_1000_cents` (new boundary test), together with the existing `test_borrow_sets_the_due_date` (21 days), `test_loan_limit` (10 loans), `test_late_return_charges_a_fine` (25 cents a day) and `test_too_much_owed_blocks_borrowing`
- R16: `tests/test_equipment.py::test_staff_equipment_actions_are_audited` (loan.create, loan.return and fine.pay, each one entry with the staff id and the loan or fine id)
- R17: `tests/test_equipment.py::test_refused_equipment_loan_is_not_audited`
- R18: `tests/test_equipment.py::test_another_member_cannot_read_an_equipment_loan`
- R19: `tests/test_equipment.py::test_application_log_has_no_name_email_or_card` (uses `caplog` after a borrow and a return)
- R20: `tests/test_equipment.py::test_no_entry_pairs_a_work_with_a_member` (checks `caplog` and `audit_log`)
- R21: no new test. This change queues no message about equipment: OQ8 is unanswered, and R13 keeps equipment out of `holds.shelve`, the only place a message is queued. R13's test asserts the outbox stays empty.

## Risks
- **Works with both kinds (OQ10).** `holds.place` refuses only a work whose copies are all equipment, so a hold on a work with one book and one laptop is allowed. If the library decides otherwise, the rule changes here. It would show as a hold on a mixed work that waits for a book and never takes equipment.
- **Due dates on closed days (OQ4).** The due date is simply 3 calendar days ahead, so a loan made on Thursday 2026-12-17 is due Sunday 2026-12-20. Nothing moves it. It would show as a `due_on` on a day the library is closed.
- **Late fee on closed days (OQ11).** The fee counts calendar days, as for books. A late return over a closed day costs the same as any other day. It would show in the fines table.
- **Race on the one-piece and 10-loan checks.** The checks read, then insert, in one transaction without a lock, as the existing 10-loan check does. Two concurrent borrows by one member could both pass. It would show as two open equipment loans for one member. This change does not add a lock, so the risk stays as it is today for books.
- **Migration on a live database.** `ALTER TABLE ... ADD COLUMN` with a CHECK and a default changes no existing rows, but run it on a copy of the production database first. Check with `SELECT kind, COUNT(*) FROM copies GROUP BY kind`; the books should be all the existing copies.
- **`null` kind.** R2 says a copy without a kind is a book. This plan reads that as an absent key only, so `"kind": null` gets a 400 under R4. If the product owner means null too, change `app.add_copy` only.
- **Error codes and messages (OQ9).** The codes above are placeholders. A change to them touches `loans.py` and `holds.py` and the tests that name them.
- **Audit reason (R16).** The API takes no reason, so the audit entries never carry one. R16's "if one was given" holds, but this is not a new input.

## Not in this change
- Showing kind on loan, hold or member views (OQ12). `loan_view` and `hold_view` are unchanged.
- Changing a copy's kind after it is created (OQ13). No route does this, and none is added.
- Staff overrides, damaged or missing equipment handling, a late-fee cap, and the closed-day rules (OQ4, OQ5, OQ6, OQ7, OQ11).
- Reminders and the overdue job for equipment (OQ8). This change adds no job and queues no message.
- Titles, authors and catalogue lookups for equipment (OQ3). Equipment copies still need a `work_id`, as today; no catalogue call is added.
- The book rules, the book values in `config.py`, and existing copies. There is no backfill.
- The audit `reason` input.
- A pre-existing gap, not touched: in `borrow`, the `on_hold_shelf` branch assumes a ready hold exists for the copy and does not check for `None` before reading it.
