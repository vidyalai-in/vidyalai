# Plan: Which titles need more copies

Spec: changes/cr16/spec.md
Status: draft

## Files
- `lendline/demand.py` (new): the report. Reads waiting holds and copies that are not `missing`, keeps the titles where waiting is greater than 3 times copies, works out copies needed and `buy`, sorts, pages with a cursor, and fills `title` from the catalogue for the titles on the page. Imports `db`, `catalogue` and `errors` only; never `app` or `web`.
- `lendline/app.py` (change): imports `demand`; adds a handler for `GET /reports/demand` that calls `require_staff(caller(request))` and returns the result of the `demand` module; registers the route in `routes()`. `page()` and `after()` are not changed or reused.
- `tests/conftest.py` (change): `FakeCatalogue` can be told to leave named work ids out of its answers, and records `lookup` calls apart from `lookup_many` calls, so tests can show that no per-title lookup happens. Existing behaviour is unchanged.
- `tests/test_demand.py` (new): one test per proof line below, through the `Library` helper and the in-process client.
- `docs/architecture.md` (change): one row in the module table for `demand.py`, saying what it does in a few words.

## Order of work
1. Test double first: `FakeCatalogue` gets the "unknown ids" option and separate `lookup` recording. No test uses it yet, so the suite still passes. (R8, R9)
2. `lendline/demand.py` with the rules, and the route in `app.py` with the staff check. Read waiting holds (status `waiting` only) and copies (every status except `missing`), group by work id, keep the titles where waiting is greater than 3 times copies (a title with no copies is kept whenever someone waits), compute `buy` as copies needed minus copies with integer arithmetic (waiting divided by 3, rounded up), sort (no copies first, then waiting per copy highest first, then work id ascending as the tie-break), and return items with exactly the five keys, with `title` set to null for now. The route returns the bare list at this step. Add the `docs/architecture.md` row. Tests: R1 to R7 and R11 (403 with no sign-in). (R1, R2, R3, R4, R5, R6, R7, R11)
3. Paging. Return `{"items", "next"}` with at most 50 items per page. The `next` cursor encodes the sort key of the last item on the page (the no-copies flag, waiting, copies and work id), so the next page is every title that sorts after that key. The cursor is percent-encoded so that any work id survives the query string. Open question 13 is the decision for this step: the cursor format and the tie-break above are the defaults the build uses until the requester answers. Update the step-2 tests to the new shape. (R10)
4. Titles. For the titles on the page only, make one `lookup_many` call with their work ids. Skip the call when the page is empty. Catch `CatalogueDown` around that call and set `title` to null for every item on the page; otherwise set `title` from the record for each work id the catalogue returns, and null for ids it leaves out. Tests for the down case, the unknown-id case and the one-call case. (R8, R9)
5. Read-only and privacy tests, added to `tests/test_demand.py`. No code change is expected here; if one fails, the report is writing or logging something and that is the bug to fix. (R12, R13)

## Proof
- R1: tests/test_demand.py::test_only_titles_with_more_than_three_waiting_per_copy_are_listed
- R2: tests/test_demand.py::test_title_with_people_waiting_and_no_copies_is_listed_with_zero_copies
- R3: tests/test_demand.py::test_buy_is_copies_needed_minus_copies_rounded_up (the D and E examples)
- R4: tests/test_demand.py::test_no_copy_titles_first_then_waiting_per_copy_highest_first (the Z, X, Y example)
- R5: tests/test_demand.py::test_each_item_has_exactly_the_five_keys
- R6: tests/test_demand.py::test_missing_copies_are_not_counted (the F example)
- R7: tests/test_demand.py::test_only_holds_in_status_waiting_are_counted (the G example; extend it once open question 1 is answered)
- R8: tests/test_demand.py::test_catalogue_down_gives_null_title_and_status_200 and tests/test_demand.py::test_title_the_catalogue_does_not_know_is_null
- R9: tests/test_demand.py::test_titles_come_from_one_lookup_many_call_and_no_lookup_call
- R10: tests/test_demand.py::test_fifty_items_then_the_rest_with_the_cursor (51 titles, each with one waiting hold and no copies)
- R11: tests/test_demand.py::test_no_sign_in_is_403 and tests/test_demand.py::test_members_are_refused_the_report (the staff-only default; change it if open question 5 says members may read)
- R12: tests/test_demand.py::test_reading_the_report_changes_no_rows (row counts of copies, holds, loans, fines, outbox and audit_log, and audit_log empty)
- R13: tests/test_demand.py::test_no_member_id_in_the_response_or_the_log (member 42 holds title A; caplog shows no line with both 42 and the work id)

## Risks
- Blocked on the spec's open questions. The spec is draft. Until they are answered, the build uses these defaults, and each one is a one-line change if the answer differs: open question 1 (count only `waiting`, which keeps `ready` holds out of demand); open questions 2 and 3 (count every copy status except `missing`, so on-loan and shelf copies are stock); open question 5 (staff only); open question 13 (tie-break by work id ascending, cursor as described in step 3). The defaults together avoid counting one copy as both stock and demand: a `ready` hold is not demand, and its shelf copy is stock. If open question 1 is answered "count ready holds", the copy on the shelf is counted twice; check this pairing before changing either default.
- Catalogue reply that is not JSON. `Catalogue.lookup_many` turns only `OSError` into `CatalogueDown`; a bad body raises `ValueError`, which `App.handle` turns into a 500, which breaks R8. The build does not change `catalogue.py` (see Not in this change), so this stays open. Notice it as a 500 with the log line "unexpected error: GET /reports/demand". Decide before release whether to translate it in `catalogue.py`.
- Work ids in the catalogue URL are not escaped. `lookup_many` joins raw ids with commas into the query string, so an id containing `&`, a space or a comma gives a wrong or empty answer and the title comes back null or wrong. Notice it as a title that is null for a work id that the catalogue does have.
- `page()` and `after()` cannot be reused. `page()` reads `items[-1]["id"]`, and R5 items have no `id` key; `after()` accepts digits only, and the cursor is text. Notice it as a `KeyError` or a 400 in the step-3 tests.
- No index on `copies(work_id)`. The copy count scans the copies table. Fine for one library; the spec adds no migration, so do not add one in this change. Notice it with EXPLAIN QUERY PLAN if the report is slow.
- The whole list is worked out on each request, then cut to a page. Cost grows with the number of titles that need copies. Acceptable for one library; notice it as a slow response that grows over time.
- The catalogue call runs inside the request transaction that `App.handle` opens, so a slow catalogue (up to 2 seconds) keeps that transaction open. Read-only, so no data risk; notice it as slow responses only when the catalogue is slow.
- Integer arithmetic for copies needed (waiting divided by 3, rounded up). Do not use floating-point division for the rounding; test D and E in R3 pin the values.
- Titles with the same waiting per copy, and no-copy titles, are ordered by work id only by default (open question 13). A title can move between pages if its holds change; the cursor keeps paging from skipping or repeating the others.

## Not in this change
- `lendline/catalogue.py`: the client keeps its current behaviour, including the `ValueError` and unescaped-id gaps listed in Risks. R8 is met for the catalogue being down or not knowing an id.
- `lendline/app.py` `page()` and `after()`, and the members' loans, holds and fines lists: unchanged.
- `lendline/holds.py` and `lendline/copies.py`: no change to how holds and copy statuses are set, shelved or cancelled.
- `lendline/migrations/`: no new table, column or index (spec design notes).
- Writes of any kind: no audit entry, outbox message, copy, hold or catalogue change (R12; out of scope).
- Member fields in the report, and any "who is waiting" view (R13; out of scope).
- Retrying the catalogue, or calling it per title (catalogue.md, rules 1 to 3).
- `lendline/outbox.py`, `lendline/audit.py`, `lendline/clock.py`, `lendline/config.py`, `README.md`, `docs/policies/`.
