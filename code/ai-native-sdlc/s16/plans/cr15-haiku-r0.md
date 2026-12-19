# Plan: Lend equipment

Spec: changes/cr15/spec.md
Status: draft

Blocked until the requester answers spec open questions (none are answered yet, see the spec's "Answers from the
requester"). Steps marked **blocked** name the question. Every other step can be built now.

## Files
- `lendline/migrations/002_copy_kind.sql` (new): add `kind` to `copies` as text, not null, default `book`, with a check that it is `book` or `equipment`. No backfill, so every existing copy becomes a book (R2).
- `lendline/copies.py` (change): `add` takes an optional kind. A missing kind (or null) is stored as `book`. Any other value that is not `book` or `equipment`, including the empty string, raises `bad_request` before the insert (R2, R3). Equipment identifier handling waits on OQ1 (R1). `get` is unchanged, since it returns the whole row and so already includes `kind` (R1).
- `lendline/app.py` (change): `add_copy` passes `kind` from the request body to `copies.add` (R1, R3). `show_copy` and `loan_view` are unchanged. `loan_view` does not show kind, which is OQ8, so leave it.
- `lendline/config.py` (change): add equipment settings next to the book ones: loan length 3 days, late fee 500 cents a day (named `_cents`), owed threshold 1 cent, and at most 1 open equipment loan per member. Book settings keep their names and values (R4, R5, R6, R7, R8).
- `lendline/fines.py` (change): `late_fee_cents` takes the per-day rate as an argument instead of reading the book setting. Its only caller is `loans.give_back`. `balance_cents` and `charge` are unchanged (R5).
- `lendline/loans.py` (change): `count_open` counts only book loans by joining `copies` and filtering on kind (R9). `borrow` keeps the book branch exactly as it is (R8). It adds an equipment branch that refuses when the member owes 1 cent or more (R7) or already has an open equipment loan (R6), and sets the due date 3 calendar days ahead (R4). Both refusals use `refused` (R15). `give_back` uses the equipment rate for equipment copies (R5). For equipment copies it sets the copy to `available` and skips `holds.shelve` (R10).
- `lendline/holds.py` (change): `place` refuses a hold whose requested work is equipment, with 409, before any insert (R10). **Blocked on OQ1**, because the check needs a way to map the requested identifier to a kind.
- `tests/conftest.py` (change): `Library` gets an `equipment(...)` helper that posts a copy with `kind` set to `equipment` as staff, next to the existing `copy` helper.
- `tests/test_equipment.py` (new): one test per requirement, as listed under Proof.

## Order of work
1. Add migration `002_copy_kind.sql` and a test that a copy row stored before the migration reads as a book. Existing tests still pass because the default is `book`. (R2)
2. Make `copies.add` take an optional kind, validated as described above, and have `app.add_copy` pass it through. Existing callers send no kind, so they still get books. (R2, R3)
3. Add the equipment settings to `config.py`, and make `late_fee_cents` take the rate as an argument. `give_back` passes the book rate for books, so behaviour does not change. (R5)
4. Make `count_open` count only book loans. No equipment copies exist yet, so the book limit is unchanged in practice. (R9)
5. Add the equipment branch to `borrow`: the owed-money check (R7), the one-open-loan check (R6), and the 3-day due date (R4). The book branch and its order are untouched. **Blocked on OQ9** (the error codes for R6 and R7) and **OQ10** (the order of checks when both apply). Until then, build the branch with the order in the spec's example and mark the codes as placeholders in the tests. (R4, R6, R7, R8, R9, R15)
6. Make `give_back` charge equipment late fees at the equipment rate (R5), and set equipment copies to `available` without calling `holds.shelve`. This is the design note's step. Build it against `work_id` now and recheck it after OQ1. (R5, R10)
7. Make `holds.place` refuse holds on equipment with 409. **Blocked on OQ1.** (R10)
8. Confirm audit behaviour without code changes: lending and returning equipment each write one entry in the same transaction, and refused requests write none. (R11, R12)
9. Add the visibility, logging and error-body tests, and the `equipment(...)` helper in `conftest.py`. (R13, R14, R15)

## Proof
- R1: `tests/test_equipment.py::test_equipment_copy_is_stored_and_read_with_its_kind` (needs OQ1 for the identifier; until then the test uses the current `work_id` field)
- R2: `tests/test_equipment.py::test_copy_without_a_kind_is_a_book` and `tests/test_equipment.py::test_copy_stored_before_migration_reads_as_a_book`
- R3: `tests/test_equipment.py::test_unknown_kind_is_refused_and_stores_nothing` (parametrized over `tablet`, `""` and `Book`)
- R4: `tests/test_equipment.py::test_equipment_loan_is_due_three_days_later`
- R5: `tests/test_equipment.py::test_late_equipment_is_charged_500_cents_a_day`
- R6: `tests/test_equipment.py::test_one_piece_of_equipment_at_a_time`
- R7: `tests/test_equipment.py::test_one_cent_owed_blocks_equipment`
- R8: existing `tests/test_loans.py::test_borrow_sets_the_due_date`, `test_loan_limit`, `test_late_return_charges_a_fine` and `test_too_much_owed_blocks_borrowing` (unchanged), plus `tests/test_equipment.py::test_book_with_999_cents_owed_still_borrows_for_21_days`
- R9: `tests/test_equipment.py::test_equipment_loans_do_not_count_toward_the_book_limit` and `tests/test_equipment.py::test_book_loans_do_not_count_toward_the_equipment_limit`
- R10: `tests/test_equipment.py::test_nobody_can_place_a_hold_on_equipment` (member and staff), and `tests/test_equipment.py::test_returned_equipment_is_not_shelved_for_a_book_hold` (a waiting book hold on the same `work_id` does not take the returned equipment)
- R11: `tests/test_equipment.py::test_equipment_lend_and_return_write_one_audit_entry_each`
- R12: `tests/test_equipment.py::test_refused_equipment_actions_write_no_audit` (the R6, R7 and R10 refusals)
- R13: `tests/test_equipment.py::test_equipment_loans_are_visible_only_to_member_and_staff`
- R14: `tests/test_equipment.py::test_equipment_is_not_named_in_logs` (uses pytest `caplog`). The messages part: no new test, because this change queues no equipment message (OQ6 is open). Add a test with the first equipment message.
- R15: `tests/test_equipment.py::test_each_new_refusal_has_the_standard_error_body` (parametrized over the R3, R6, R7 and R10 cases; checks that `error.code` and `error.message` are present and the status is right, and does not check the code's value, which is OQ9)

## Risks
- **Shared `work_id` (OQ1).** If an equipment copy shares a `work_id` with a book title that has a waiting hold, `give_back` would shelve the equipment for that hold without the skip in step 6. Detect with `test_returned_equipment_is_not_shelved_for_a_book_hold`.
- **Equipment debt blocks books (not in the open questions).** `fines.balance_cents` sums all fines, so an equipment fine of 1000 cents or more blocks book borrowing under R8, which the spec says must not change. The spec author needs to decide whether that is intended. No test covers it yet.
- **Null kind.** The spec says "no kind" means book but does not say what null means. This plan treats null as absent (book) and `""` as malformed (400). Detect with the R3 parametrized test.
- **Migration on a real database.** Adding a checked, not-null column with a default to an existing table must succeed on the deployed database. `migrate` runs at startup, so a failure stops the app from starting. Detect by running the migration against a copy of the real database file before deploy, and with `test_copy_stored_before_migration_reads_as_a_book`.
- **Book limit after the join (step 4).** `count_open` now joins `copies`. If a loan ever points at a missing copy, the count drops. The foreign key prevents that, and `test_loan_limit` covers the limit.
- **Late-fee signature change.** `late_fee_cents` gets a new argument. A missed caller would fail at runtime. `loans.give_back` is the only caller, and the existing `test_late_return_charges_a_fine` covers the book path.
- **Due-date rule (OQ4).** This plan uses calendar days, as books do today and as R4's example shows. If the answer about closed days differs, the R4 and R5 tests change.
- **Check order (OQ10).** A member who owes money and already has equipment out gets whichever error the order puts first. No test covers that combination until OQ10 is answered.
- **Logging (R14).** Nothing logs member ids with equipment today. The unexpected-error log writes only the method and path. The R14 test guards future changes.

## Not in this change
- `GET /members/{id}/loans` and the loan view still list equipment loans with no kind shown (OQ8).
- Book rules, book settings and book fines keep their values and checks (R8). Only the book branch of `borrow` is kept as it is; nothing new reads book settings.
- `catalogue.py` is not called, so no lookup or fallback is added (OQ1 may change this).
- `holds.shelve` for book copies, the hold limits and the hold cancel path are unchanged.
- `audit.py`, `outbox.py`, `web.py` and `auth.py` are unchanged. No equipment message is queued (OQ6).
- Repeated loan or copy requests are not made idempotent (OQ7).
- Lost, damaged or unreturned equipment has no charge or block (OQ5). Changing a copy's kind after it is added is not supported.
- `pyproject.toml` stays at version 1.4.0. `docs/` is unchanged.
