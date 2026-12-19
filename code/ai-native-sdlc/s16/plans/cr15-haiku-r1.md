# Plan: Lend equipment

Spec: changes/cr15/spec.md
Status: draft

## Files
- `lendline/migrations/002_copy_kind.sql` (new): adds `copies.kind`, NOT NULL, default `'book'`, CHECK that it is `'book'` or `'equipment'` (R2, R3). Existing rows become books, as the answer to open question 9 says.
- `lendline/copies.py` (change): `add` takes `kind` next to `work_id`, rejects a missing or unknown kind with `bad_request` before the insert, and names the two kinds in one constant (R2). `get` is unchanged (R3).
- `lendline/app.py` (change): `add_copy` passes `kind` from the request body to `copies.add`. `require_staff` stays first, so a member gets 403 before any kind check (R2, R4). `show_copy` is unchanged, because the row already comes back whole (R3).
- `lendline/config.py` (change): new fields `equipment_loan_days` (3), `equipment_fine_per_day_cents` (500), `equipment_block_at_cents` (1, meaning any amount owed) and `max_equipment_loans` (1). Book fields keep their names and values (R5 to R13).
- `lendline/fines.py` (change): `late_fee_cents` takes the copy's kind and uses that kind's per-day rate from config (R7, R8).
- `lendline/loans.py` (change): `borrow` branches on the copy's kind for the due date (R5, R6), for the owing rule (R9, R10) and for the one-piece rule (R12). `count_open` counts book loans only, by joining `copies` on `kind` (R11, R13). `give_back` reads the copy's kind and passes it to `late_fee_cents` (R7, R8).
- `lendline/holds.py` (change, blocked, see Risks): `place` refuses a hold on equipment (R14). `shelve` must not set an equipment copy aside for a book hold, once open questions 10 and 11 are answered.
- `tests/conftest.py` (change): `Library.copy` sends a kind, `"book"` by default, and takes a `kind` argument. Without this, every existing test that creates a copy gets 400 (R2).
- `tests/test_copies.py` (new): tests for R2, R3 and R4.
- `tests/test_equipment.py` (new): tests for R1, R5, R7, R9, R11, R12, R13, R15, R16, R17, R18 and R19.
- `tests/test_holds.py` (change): one new test for R14. It is written with the holds step and is blocked with it.

## Order of work
1. Record and validate the kind of a copy: migration `002_copy_kind.sql`, `copies.add`, `app.add_copy`, and the `Library.copy` helper in `tests/conftest.py`. Tests still pass, since every existing copy is a book. (R2, R3, R4)
2. Add the equipment config fields and make the late fee depend on kind: `config.py`, `fines.late_fee_cents`, `loans.give_back`. Book fees do not change, so existing tests still pass. (R7, R8)
3. Make the due date depend on kind: `loans.borrow`. Books keep 21 days. (R5, R6)
4. Apply the equipment borrowing rules in `loans.borrow` and `count_open`: any amount owed blocks equipment, the 10-loan limit counts books only, at most one open equipment loan, and a book on loan does not count toward the equipment limit. Refusals raise `refused`, so the request rolls back. (R1, R9, R10, R11, R12, R13)
5. Write the audit, privacy and list-visibility tests for equipment. No production change is expected, since `app.py` already writes the audit entry after `loans.borrow` returns, and a refusal raises before that. If a test fails, fix the cause in `loans.py` or `app.py`, and do not add any audit entry for a refusal. (R15, R16, R17, R18, R19)
6. Blocked: refuse holds on equipment in `holds.place`, and stop `holds.shelve` from setting equipment aside for a book hold. Do not start until intent open questions 10 and 11 are answered. (R14)
7. No build step for R20.

## Proof
- R1: `tests/test_equipment.py::test_member_borrows_equipment` (201, copy status `on_loan`)
- R2: `tests/test_copies.py::test_a_copy_needs_a_known_kind` (parametrized: no kind, `"tablet"`; 400 `bad_request`; copy count unchanged)
- R3: `tests/test_copies.py::test_lookup_shows_the_kind`
- R4: `tests/test_copies.py::test_members_cant_add_equipment` (403; copy count unchanged)
- R5: `tests/test_equipment.py::test_equipment_is_due_in_three_days` (borrowed 2026-10-05, `due_on` "2026-10-08")
- R6: `tests/test_loans.py::test_borrow_sets_the_due_date` (existing, unchanged; it checks the 2026-10-26 example)
- R7: `tests/test_equipment.py::test_late_equipment_costs_500_cents_a_day` (due 2026-10-08, returned 2026-10-10, balance 1000)
- R8: `tests/test_loans.py::test_late_return_charges_a_fine` (existing, unchanged; three days late gives 75)
- R9: `tests/test_equipment.py::test_owing_anything_blocks_equipment` (a 75-cent book fine; 409; no loan)
- R10: `tests/test_equipment.py::test_owing_999_cents_does_not_block_books` (insert a 999-cent fine row directly, since late fees come in multiples of 25; book borrow gives 201)
- R11: `tests/test_equipment.py::test_equipment_loans_dont_count_toward_the_book_limit` (10 open book loans, then equipment gives 201)
- R12: `tests/test_equipment.py::test_one_piece_of_equipment_at_a_time` (second equipment loan gives 409; no loan)
- R13: `tests/test_equipment.py::test_a_book_on_loan_doesnt_block_equipment` (201)
- R14: `tests/test_holds.py::test_nobody_can_hold_equipment` (409; no hold). Blocked, see Risks.
- R15: `tests/test_equipment.py::test_a_refused_staff_loan_writes_no_audit_row` (409; audit row count unchanged)
- R16: `tests/test_equipment.py::test_staff_equipment_loan_is_audited` (one row: staff "s1", `loan.create`, `loan`, loan id)
- R17: `tests/test_equipment.py::test_members_cant_see_anothers_equipment_loan` (403 on `/loans/{id}`)
- R18: `tests/test_equipment.py::test_equipment_loan_writes_no_work_id_next_to_a_member` (`caplog` and the audit row contain no `"laptop-1"`, with `work_id` "laptop-1" and member 7)
- R19: `tests/test_equipment.py::test_equipment_loan_logs_no_personal_details` (`caplog` contains no name, email or card number of the member)
- R20: no new test. This change queues no message about equipment. The only message, `hold_ready`, already says "1 item" and has no title or author.

## Risks
- **Conflict in the spec (R2 and open question 9).** R2 says a copy added without a kind is refused with 400. The answer to open question 9 says a copy "added without a kind" is a book. Both cannot hold. Step 1 builds R2 as written, and the migration default applies only to existing rows. Get the requester to decide before step 1 ships. If the answer is "book", change `copies.add` and R2's test. Detect: `test_a_copy_needs_a_known_kind` fails.
- **R14 is blocked (open questions 10 and 11).** Holds are keyed by `work_id`, and the spec asks for no change to that. If equipment and books can share a work, `holds.shelve` may set a returned laptop aside for a book hold, and the next member gets a laptop they did not ask for. Do not build step 6 until those are answered. Until then, R14 has no proof and stays open. Detect: `test_returned_copy_goes_to_the_first_hold` in `tests/test_holds.py` still passes, but a test for mixed works would fail.
- **Existing tests break at step 1 if the helper is not changed.** `Library.copy` posts without a kind, which now gets 400. Detect: many failures in `test_loans.py` and `test_holds.py`. Fix the helper, not the tests.
- **Migration on a live database.** The new column is NOT NULL with a default, and SQLite 3.45 accepts that in `ADD COLUMN`. Before step 1 ships, run `db.connect` on a database that has only `001_init.sql` applied, and check that existing copies read back as `'book'` and that the migration runs once.
- **Refusal codes are provisional (open question 8).** R9 reuses `fines_owed` with a message that names equipment. R12 uses a new code, `equipment_on_loan`. Tests check only the 409 status and the row counts, so a rename does not break them.
- **Order of refusals (open question 12).** The existing order is kept: owing, then limits, then copy status. No test combines two refusals, so the order is not pinned until open question 12 is answered.
- **Closed days and due-day returns (open question 3).** The due date is today plus 3 calendar days, the same way books work now. A return on the due day gets no fee, as with books. Neither is changed here.
- **Privacy.** Do not add a log line in `loans`, `holds` or `app`. R18 and R19 rely on the application log having no member-level detail, and the current code logs only unexpected errors.

## Not in this change
- Equipment identifiers, asset or serial numbers (open question 1). `copies` keeps `work_id` as it is. Open question 10 decides whether equipment needs it.
- Staff involvement in lending equipment (open question 2). The equipment borrow route is the same as the book route.
- Lost or broken equipment and the `missing` status (open question 4).
- Overdue messages and their wording (open question 6). No outbox message is added.
- Staff exceptions (open question 7).
- Auditing the addition of a copy (open question 13). `copies.add` writes no audit row.
- The legacy catalogue. Nothing in this change calls `catalogue.py`.
- Closed days (open question 3).
- The `/jobs/<name>` route. The architecture mentions it, but `app.py` has no such route, and nothing here adds one.
- `docs/` is unchanged. The module table and the policies still hold.
- The version in `pyproject.toml` is left at 1.4.0.
