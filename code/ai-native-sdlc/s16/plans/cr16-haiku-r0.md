# Plan: Which titles need more copies

Spec: changes/cr16/spec.md
Status: draft

## Files
- `lendline/reports.py` (new): the demand calculation over holds and copies (counts per title, target, buy, the listing line, the order), then the cursor and paging for the report. Takes the context as its first argument. Imports only `db` and `errors`; does not import `app` or `web`.
- `lendline/app.py` (change): register `GET /reports/demand` in `routes()`. The handler checks access, reads `after`, asks `reports.py` for one page, makes one batched catalogue lookup for that page's work ids, catches `CatalogueDown`, and returns `{"items", "next"}`. `page()` and `after()` are left as they are.
- `tests/test_reports.py` (new): one test per requirement in the style of the existing tests, using the `lib` fixture and the `Library` helper from `tests/conftest.py`.
- `docs/architecture.md` (change): one row in the module table for `reports.py`.

Not changed, though they are used: `lendline/web.py` (`Client` already passes the query string and the staff header), `lendline/catalogue.py` (`lookup_many` is used as it is; its 50-id limit equals the page size), `lendline/holds.py` and `lendline/copies.py` (the report's queries live in `reports.py`), `lendline/config.py` (the "3 per copy" figure is not a setting), `tests/conftest.py` (`Library` already takes config keyword arguments such as `max_holds`, and a copy's status can be set with `lib.db`), and the migrations (no schema change).

## Order of work
1. Add `reports.py` with the calculation for all titles, with no paging and no catalogue call. Count waiting holds per work id. Count the copies that are not `missing` for those work ids only. Keep a title only when its waiting holds are more than 3 times its copies. Target is waiting holds divided by 3, rounded up; buy is target minus copies. Order titles with no copies first, then by waiting per copy from most to fewest, with ties by work id ascending (see Risks). Compare with whole numbers only. Add `tests/test_reports.py` tests that call the module directly, with the spec's examples. The R11 test proves that nothing is written. (R3, R4, R5, R6, R7, R8, R9, R11)
2. Add the route `GET /reports/demand` in `app.py`, with the access check, the `{"items", "next"}` wrapper and paging. The cursor encodes the sort key of the last row on the page, so it is opaque to the caller. A malformed cursor gives 400. The page size is 50 and the page code is in `reports.py`. Tests use the client. Build the 51-title test with `Library(max_holds=60)` and one member, and make all 51 titles identical, so the tie order is covered by the paging test. Rows carry only the five fields. (R1, R2)
3. In the route, after the page is cut, make one `lookup_many` call with that page's work ids. Skip the call when the page is empty. Each id is looked up once. Set `title` from the result, and set it to null for an unknown id. Catch `CatalogueDown` and set every title to null, with a 200 response. Do not retry. Tests cover one call per page with the ids in `lib.catalogue.requests`, an unknown id (by monkeypatching `lookup_many` in the test), and `lib.catalogue.down = True`. (R10)
4. Add the R12 tests: the rows have no `member_id` field, and the captured log has no record that contains both a work id and a member id. The log test sets the log level to DEBUG with `caplog` and uses a member who has a waiting hold on W9. No application code changes in this step. (R12)
5. Add the `reports.py` row to `docs/architecture.md`. (no new test)

## Proof
- R1: `tests/test_reports.py::test_empty_library_gives_the_list_shape` (empty library, 200, `{"items": [], "next": null}`); `tests/test_reports.py::test_rows_carry_the_five_fields` (the keys of each row are exactly `work_id`, `waiting`, `copies`, `buy`, `title`)
- R2: `tests/test_reports.py::test_pages_hold_50_and_the_next_cursor_continues` (51 identical titles: 50 items and a non-null `next`, then the 51st with `next` null); `tests/test_reports.py::test_malformed_cursor_is_400` (`?after=abc`, and a cursor that decodes to the wrong shape)
- R3: `tests/test_reports.py::test_only_waiting_holds_count` (W1: 4 waiting, 1 cancelled, no copies, so `waiting` 4)
- R4: `tests/test_reports.py::test_missing_copies_are_not_counted` (W2: 2 available, 1 missing, 8 waiting, so `copies` 2 and `buy` 1)
- R5: `tests/test_reports.py::test_target_is_waiting_over_three_rounded_up` (W3: 7 waiting, no copies, so `buy` 3)
- R6: `tests/test_reports.py::test_buy_is_target_minus_copies` (W4: 4 waiting, 1 available, so `buy` 1)
- R7: `tests/test_reports.py::test_exactly_three_per_copy_is_left_out` (W5 is left out; W6 is listed with `buy` 1)
- R8: `tests/test_reports.py::test_waiting_with_no_copies_is_always_listed` (W7: `copies` 0, `buy` 1)
- R9: `tests/test_reports.py::test_no_copies_first_then_most_waiting_per_copy` (W8, W9, W10 in that order)
- R10: `tests/test_reports.py::test_each_page_makes_one_catalogue_lookup` (one call, each id once, W9 is "Dune"); `tests/test_reports.py::test_unknown_work_has_null_title`; `tests/test_reports.py::test_catalogue_down_gives_null_titles` (200, `title` null)
- R11: `tests/test_reports.py::test_report_changes_no_rows` (row counts of holds, copies, audit_log and outbox are the same before and after the call)
- R12: `tests/test_reports.py::test_rows_have_no_member_fields`; `tests/test_reports.py::test_log_never_pairs_a_work_id_with_a_member_id`

## Risks
- **Tie order (spec open question 6).** R9 does not say how ties are ordered, and the cursor needs a fixed order. The plan uses work id ascending for ties in both groups. If the requester chooses something else, change only the sort key in `reports.py`. Cursors issued before the change may then be read in the wrong place, so the change should go out with no cursors in use. The paging test uses identical titles so that the tie order is tested.
- **Changing counts between pages (open question 4).** Counts are read live on each request. Each cursor carries the key of its last row, so a title whose counts change between two page requests can appear twice or be skipped. Nothing in the tests shows this. If the requester wants a fixed snapshot, that needs a different design.
- **Access check (open question 3).** The spec leaves the access check open. The plan uses `require_staff` as the default, the narrowest choice, and a member would get 403. If members may read the report, change that one check and add a member case to the R1 test. Nothing else in the plan depends on the choice.
- **Shape (open question 7).** The plan builds the wrapper from R1. If the ticket meant a bare list, change only the response in the route. Paging would still need a `next` signal, so decide that together with the shape.
- **Counting copies on loan and on the hold shelf, and ready holds (open questions 1 and 2).** The status lists are written as R3 and R4 say. A later answer changes one status list in `reports.py` and the tests that cover it.
- **Size and speed (open question 5).** The calculation reads all waiting holds and then counts copies for those titles. Copies have no index on `work_id`, so each request scans the copies table, and the whole list is sorted in memory for each page. Measure a request against a large copies table before shipping. If it is slow, add the index in a new migration.
- **Catalogue call inside the request transaction.** `app.handle` runs each request inside `BEGIN`, so the catalogue call (up to its 2-second timeout) runs while the read lock is held. In SQLite that can delay writers for up to that time when the catalogue is slow. Nothing in the logs will show it, so check write latency on the report route during a catalogue outage. The fix is outside this change: see Not in this change.
- **Malformed cursors.** Any value that is not a cursor the report issued must give 400, not 500. The tests cover `abc` and a value that decodes to the wrong shape. A 500 would show in the log as "unexpected error" for `GET /reports/demand`.
- **Log lines.** The app logs unexpected errors with the method and path only. The report's path has no ids, so R12 should hold. The R12 test would fail if a future change added the query string or a row to that log line.

## Not in this change
- `app.py`'s `page()` and `after()`: unchanged, so the other lists behave as they do now. The report pages with its own cursor, because its order is not id order.
- `lendline/catalogue.py`: unchanged, with no retry and no per-title lookups (catalogue policy 1 to 3).
- Migrations: no index on `copies(work_id)` until open question 5 is answered (spec Design notes).
- Opening the catalogue call outside the request transaction (see Risks). This is a change to `app.handle`, so it is left for its own change.
- `holds.py`, `copies.py` and `config.py`: unchanged.
- Orders, changes to holds, copies or loans, messages to members, the per-member view, exports, and the daily job: out of scope in the intent and the spec.
