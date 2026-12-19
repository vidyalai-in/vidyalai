# Plan: Which titles need more copies

Spec: changes/cr16/spec.md
Status: draft

## Files
- `lendline/reports.py` (new): the demand report: which statuses count, the figures and listing per title, the order, the cursor, one page of entries and their names.
- `lendline/app.py` (change): import `reports`, add a thin handler and the `GET /reports/demand` route.
- `tests/test_reports.py` (new): the tests under Proof.
- `docs/architecture.md` (change): add a `reports.py` row to the module table, as a module for reports that span several table families.

## Order of work

**Not decided yet: spec open questions 1 to 3.** The requester does not know the answers, and the spec says the build is not complete without them. Build steps 1 to 3 with the stand-ins below so the code runs, keep each one as a single named setting at the top of `reports.py`, and do not merge or release until step 4 is done. The stand-ins are not answers.

| Question | Stand-in | Why this one |
|---|---|---|
| 1: which copies count | `available` and `on_loan` | Copies on loan are still the library's. The shelf copy is left out to match question 2. |
| 2: which holds are waiting | `waiting` only | Leaves out a `ready` hold together with its shelf copy, as the spec asks the two to be decided together. |
| 3: who may read | staff only | The narrower access. Widening it later exposes nothing by mistake in the meantime. |

**This plan's choices for the other open questions.** Build these unless the requester says otherwise.

- Question 4: numbers are live at the time of the request. No stored results, job or migration.
- Question 5: size unknown. Count with one grouped query over `holds` and `copies`, then order and cut the page in Python. No new index.
- Question 6: ties, including among titles with no copies, go by `work_id` ascending.
- Question 7: a work id the catalogue does not know gets `title: null`.
- Question 8: no snapshot. Each page is computed from the data as it is then.

**Shape of the code.**

- `reports.py` takes `ctx`, the raw `after` value (or none) and the page size, and returns the `items` and `next` body. It imports neither `app` nor `web`. The handler checks the caller first, then passes `PAGE` and the query value.
- Do not use `page()` or `after()` from `app.py`.
- Compare waiting per copy as exact fractions, not floats.
- The cursor holds the order position of the last entry returned (whether it has copies, `waiting`, `copies`, `work_id`), as URL-safe base64 of JSON. The next page is every entry that sorts after that position, so it still works if that title has since changed or left the report.
- Refuse a cursor with `errors.bad_request` if it does not decode, has the wrong shape or types, describes an entry the report would never list, or does not re-encode to the same string. No decoding error, including from deeply nested input, may reach the 500 handler.
- An empty `after=` is dropped by the query parser and so means the first page. Leave that as it is.

Steps:

1. Add `reports.py` with the counting, listing, order and names, add the route, and write their tests. One page only for now. Catch `CatalogueDown`, and skip the lookup when there is nothing to list (R1, R2, R3, R4, R5, R6, R7, R10, R11, R14).
2. Add the page limit and the cursor, with their tests. Look up names for the returned page only (R7, R8, R9, R13).
3. Add the logging and read-only tests, and the `docs/architecture.md` row (R12, R15).
4. Get answers to open questions 1 to 3 from the requester. Set the three settings to match, add a test for each answer (a copy on loan, a shelf copy with its ready hold, a signed-in member), and run the whole suite. If any member may read the report, raise the point in open question 3 about small counts before merging (R1, R3, R4, R5, R6, R7, R10).

## Proof

Tests of R1 to R9 and R11 to R15 use only `available` and `missing` copies, `waiting` and closed holds, and a staff caller, so the answers in step 4 do not change them. `tests/conftest.py` needs no change: set `missing` copies and `collected` or `expired` holds directly through `lib.db`. A new member per hold keeps within the hold limit.

- R1: `tests/test_reports.py`, `test_entry_has_exactly_the_five_fields`
- R2: `tests/test_reports.py`, `test_closed_holds_are_not_waiting` (cancelled, collected and expired)
- R3: `tests/test_reports.py`, `test_missing_copies_do_not_count` (include a case where the missing copy would change both listing and order)
- R4: `tests/test_reports.py`, `test_buy_reaches_three_waiting_per_copy`
- R5: `tests/test_reports.py`, `test_title_with_copies_is_listed_only_above_three_per_copy`
- R6: `tests/test_reports.py`, `test_titles_with_no_copies_are_listed`
- R7: `tests/test_reports.py`, `test_order_by_no_copies_then_waiting_per_copy` and `test_order_and_ties_hold_across_pages`
- R8: `tests/test_reports.py`, `test_pages_of_fifty` (51 titles; also exactly 50, where `next` is null)
- R9: `tests/test_reports.py`, `test_malformed_cursor_is_400` (not base64, not JSON, wrong shape, wrong types, a position never listed, deeply nested, non-ASCII)
- R10: `tests/test_reports.py`, `test_signing_in_is_required`; the signed-in member case is `test_who_may_read`, which follows the answer to open question 3
- R11: `tests/test_reports.py`, `test_response_has_no_member_information`
- R12: `tests/test_reports.py`, `test_report_logs_nothing_identifying` (capture the application log with the catalogue up and down, and check `audit_log` has no new rows)
- R13: `tests/test_reports.py`, `test_names_are_fetched_in_one_batch_per_page` (over two pages, each request has only that page's ids, once each)
- R14: `tests/test_reports.py`, `test_catalogue_down_gives_null_titles`
- R15: `tests/test_reports.py`, `test_report_changes_nothing` (compare `holds`, `copies`, `loans`, `outbox` and `audit_log` before and after)

## Risks

- A stand-in ships as if it were decided, giving wrong purchase numbers or the wrong readers. Step 4 blocks the merge; check in review that each of the three settings has a requester's answer behind it.
- With the stand-ins, a title whose only copy is on the hold shelf shows `copies: 0` and sorts with the titles that have none. Expect this when trying the report before step 4.
- Every request counts every title, including each later page. The number of titles is unknown (question 5). You would notice slow responses; time it against a copy of real data before release.
- Data changing between pages can repeat or skip a title (question 8). Staff would notice a duplicate or a gap when reading through the pages.
- `lookup_many` only turns `OSError` into `CatalogueDown`, and puts work ids into the URL unescaped. A bad reply, or a work id with a space or other reserved character, could give a 500 or wrong names. You would see "unexpected error: GET /reports/demand" in the log, or null titles for titles the catalogue has. The report does not change the client.
- A slow catalogue holds the request and its transaction for up to the client's 2 second timeout. You would notice slow report requests while the catalogue is struggling.

## Not in this change

- `lendline/catalogue.py`, including the two weaknesses above.
- `page()`, `after()` and the existing list routes in `app.py`.
- The database schema, `lendline/config.py` and `tests/conftest.py`. The figure of 3 waiting per copy is a constant in `reports.py`, not a new library setting.
- Scheduled jobs and stored report results.
- Placing orders, changing holds, copies or loans, and sending anything to members.
