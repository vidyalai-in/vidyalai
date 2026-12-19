# Plan: Which titles need more copies

Spec: changes/cr16/spec.md
Status: draft

## Files
- `lendline/demand.py` (new): the demand rules. Counts waiting holds inside the window and copies per title, lists the titles over the threshold with `buy`, orders them, cuts a page with a keyset cursor, and fills the titles with one catalogue call per page (`null` when the catalogue is down). Reads `Config` values; does not import `app` or `web`.
- `lendline/config.py` (change): add `demand_per_copy` (3) and `demand_window_days` (180) beside the loan rules, so the library can change them without a code change (spec Design notes, "Values 3 and 180").
- `lendline/app.py` (change): import `demand`; add a `demand_report` handler in `routes()` that calls `require_staff(caller(request))`, passes the raw `after` query value to `demand.report` and returns its result; add `router.add("GET", "/reports/demand", demand_report)`. `page()` and `after()` stay as they are.
- `tests/test_demand.py` (new): one test per requirement, as listed under Proof.
- `docs/architecture.md` (change): add a `demand.py` row to the module table, with its job in the same words as the other rows.

## Order of work
1. Add the two Config values, the rules in `demand.py` and the route. The response holds every listed title in one object with `next` null and `title` null for now. Staff-only check, no audit entry. Tests for the earlier requirements pass. (R1, R2, R3, R4, R5, R6, R10, R11; R7 for the five keys only)
2. Cut pages of at most 50 with a cursor that carries the position of the last entry (waiting, copies and work id). Decode the `after` value in `demand.py`; anything that does not decode to that shape is a 400 with `bad_request`. Do not reuse `app.after()`, which accepts plain digits. Ties are ordered by work id (Open question 5 default). (R8, R9)
3. After the page is cut, make one `lookup_many` call with that page's work ids, and skip the call when the page is empty. Catch `CatalogueDown` and set each `title` to `null`. Set `title` from the catalogue record for the others. (R7, R12, R13)
4. Check that `demand.py` and the route write no log line and no audit entry, and add the test that proves it. (R11, R14)
5. Add the `demand.py` row to `docs/architecture.md`. (none: spec Design notes, "Business module")

## Proof
- R1: tests/test_demand.py::test_title_at_three_per_copy_is_left_off; tests/test_demand.py::test_title_with_no_copies_is_listed_at_one_waiting (Open question 4 answer)
- R2: tests/test_demand.py::test_buy_is_copies_needed_minus_copies_held (4 waiting, 1 copy, buy 1)
- R3: tests/test_demand.py::test_missing_copies_do_not_count (2 available, 1 missing, 7 waiting: copies 2, buy 1)
- R4: tests/test_demand.py::test_only_waiting_holds_count (collected and cancelled from the spec example; one more hold set to `expired` by SQL, because no code path sets it)
- R5: tests/test_demand.py::test_holds_placed_over_180_days_ago_are_ignored (the spec example: 2026-04-07 and 2026-09-25, report on 2026-10-05); tests/test_demand.py::test_hold_placed_exactly_180_days_ago_counts (report on 2026-10-05T10:00:00: a hold at 2026-04-08T10:00:00 counts, one at 2026-04-08T09:59:59 does not)
- R6: tests/test_demand.py::test_order_is_waiting_per_copy_then_no_copies_first
- R7: tests/test_demand.py::test_entry_has_exactly_five_fields (w1 gets "Title of w1" from the fake catalogue)
- R8: tests/test_demand.py::test_list_pages_at_50_with_next_cursor (51 titles, see Risks on hold limits)
- R9: tests/test_demand.py::test_malformed_cursor_is_a_400 (`not-a-cursor`, and an empty `after`)
- R10: tests/test_demand.py::test_staff_can_read_report
- R11: tests/test_demand.py::test_reading_writes_no_audit_entry (staff read, `audit_log` row count unchanged); tests/test_demand.py::test_refused_request_writes_no_audit_entry (no sign-in, 403, count unchanged; this does not depend on Open question 7)
- R12: tests/test_demand.py::test_one_catalogue_request_per_page (w1, w2, w3 on one page: the fake catalogue gets one request listing each id once)
- R13: tests/test_demand.py::test_catalogue_down_gives_null_titles (catalogue switched off, w1 with 1 copy and 4 waiting: 200, `waiting` 4, `buy` 1, `title` null, one catalogue request)
- R14: tests/test_demand.py::test_report_writes_no_log_about_members (member holds on w1, report run with caplog at DEBUG: no log record at all)

## Risks
- Open questions still unanswered: 1, 2, 3, 5, 7 and 8. The build goes ahead on these defaults, each one a single constant or line: copy statuses counted = every status except `missing` (the intent excludes only missing copies; Q1, Q2); waiting holds = status `waiting` only (R4 as written; Q3); ties ordered by work id ascending (Q5); members get 403 through `require_staff` (R10 as written; Q7); report is live (Q8). Release waits until all six are answered. A change to Q1 or Q2 moves `buy` for any title with loaned or shelved copies, so check a few titles by hand against the library's shelves before release.
- Forged cursors: the cursor is not signed, so a made-up cursor of the right shape is accepted. R9 holds for malformed values only. Meeting R9 exactly needs a signed cursor (a secret in config) or stored cursor state. Decision for the requester. Noticed by a test that sends a hand-made valid cursor and gets 200.
- Live report and pages (Q8): holds change between requests, so a title can appear on two pages or be missed when someone walks the list. The keyset cursor avoids the shift that offsets would cause, not changes to a title's own ratio. Noticed by a repeated work id across pages in a manual walk.
- Catalogue call inside the request transaction: the call can hold the SQLite transaction for up to the 2-second timeout per page, and the catalogue's limit of 20 requests a second is shared by eleven libraries. Noticed by slow report responses and lock waits on other requests.
- Catalogue errors that are not "down": `lookup_many` raises `ValueError` on a bad reply, and work ids are put into the URL without encoding. Neither is an `OSError`, so R13 does not cover them and the report would return 500. Noticed by 500s in the log while the catalogue is up. Not fixed here.
- Scale: the copy count reads the whole `copies` table (no index on `work_id`), and the full list is rebuilt on each request. Measure with a seeded database before adding any index. Check the holds query with EXPLAIN QUERY PLAN too: `holds_by_work` starts with `work_id`, so a filter on `status` alone may not use it.
- A title whose copies are all `missing` counts as having no copies (copies 0), so it is listed at one waiting hold. This follows from R3 and Q4; confirm.
- Q11: timestamps are UTC, where a 24-hour day and a calendar day are the same length, so the 180-day result does not depend on the answer. Confirm anyway.
- Test setup: the default `max_holds` is 8 per member, and a member holds a work once. R8 needs 51 holds from several members, so the test passes a higher `max_holds` through `Library(...)`. The R5 test needs the clock moved with `clock.advance`, starting from `Library(start=...)`.

## Not in this change
- `app.page()` and `app.after()` in `lendline/app.py`: unchanged, since loans and holds use them.
- `lendline/catalogue.py`: no retry, no URL encoding and no change to which errors count as "down".
- `lendline/holds.py`, `lendline/copies.py`, `lendline/loans.py`: unchanged. No schema change and no migration.
- `tests/conftest.py`: the existing `Library` and `FakeCatalogue` are enough.
- Closing holds older than 180 days (Open question 9; the spec puts it out of scope).
- An index on `copies(work_id)`, unless the measurement in Risks asks for one.
- A member view of the report (Open question 7) and a daily snapshot job (Open question 8).
- Ready holds (Open question 3) and the copy statuses (Open questions 1 and 2), which stay as the constants described in Risks.
- `changes/cr16/spec.md`, `changes/cr16/intent.md`, and `docs/policies/*`: unchanged.
