# Spec: Show borrowing history

Status: draft

## Requirements
### R1. Route
`GET /members/{id}/history` returns the past loans of the member with that id.
Source: ticket, Interface; intent, What they want
Example: given member 3 has one loan that has been returned, when member 3 calls `GET /members/3/history`, then the reply is 200 and lists that loan.

### R2. Only returned loans
Only loans that have been returned appear in a history; loans still out are left out.
Source: intent, Rules and limits, bullet 1
Example: given member 3 has loan A returned on 2026-12-01 and loan B still out, when member 3 requests `/members/3/history`, then only loan A is listed.

### R3. Last 365 days
Only loans returned in the last 365 days, counted back from today, appear in a history.
Source: intent, Rules and limits, bullet 2
Example: given today is 2026-12-19, loan A returned on 2025-12-20 (364 days ago) and loan B returned on 2025-12-01 (383 days ago), when member 3 requests the history, then loan A is listed and loan B is not.

### R4. Staff see the same list
A member of staff who requests a member's history gets the same list, with the same 365-day limit, as the member gets.
Source: intent, Rules and limits, bullet 3
Example: given member 3 has loan A returned on 2026-12-01, when staff id `s1` requests `/members/3/history`, then the reply lists loan A, the same entry member 3 sees on the same day.

### R5. Newest first
The history lists the loan returned most recently at the top, and each older return below it.
Source: intent, Rules and limits, bullet 4
Example: given loan A returned on 2026-11-01 and loan B returned on 2026-12-10, when member 3 requests the history, then B is listed before A.

### R6. Title and author on each entry
Each entry of a history carries a `title` and an `author` taken from the legacy catalogue, as text.
Source: intent, Rules and limits, bullet 5; mobile-app policy, rule 3; catalogue policy, rule 3 (null case, see R14)
Example: given a returned loan of a copy whose work id is `w1`, and the catalogue record for `w1` has title "Dune" and author "Frank Herbert", when the member requests the history, then the entry shows title "Dune" and author "Frank Herbert".

### R7. Loans with a missing copy still appear
A returned loan is listed even when its copy has since been reported missing.
Source: intent, Rules and limits, bullets 1 and 6 (the only exclusion is the 365-day limit)
Example: given a returned loan whose copy is later set to status `missing`, when the member requests the history, then that loan is listed.

### R8. Only the member and staff may read a history
A history may be read by the member it belongs to and by staff. Any other member gets 403.
Source: privacy policy, rule 1
Example: given member 4 is signed in, when member 4 requests `/members/3/history`, then the reply is 403 with code `forbidden`.

### R9. Unknown member is a 404
A history request for a member id that does not exist gets 404.
Source: API policy, rule 2
Example: given no member 999 exists, when staff id `s1` requests `/members/999/history`, then the reply is 404 with code `not_found`.

### R10. Malformed cursor is a 400
A history request whose `after` value is not a cursor from a previous page gets 400.
Source: API policy, rules 2 and 5
Example: given member 3 exists, when member 3 requests `/members/3/history?after=abc`, then the reply is 400 with code `bad_request`.

### R11. Standard list shape, 50 to a page
A history is returned as `{"items": [...], "next": <cursor or null>}`, with at most 50 entries a page, and a further page is fetched with `?after=<cursor>`. A member with no returned loans in the window gets `items` empty and `next` null.
Source: API policy, rule 5
Example: given member 3 has 51 returned loans in the window, when member 3 requests the history, then `items` has 50 entries and `next` is not null; when member 3 then requests with `after` set to that `next`, then `items` has 1 entry and `next` is null.

### R12. Stable order
While nothing changes, a history comes back in the same order every time it is requested.
Source: mobile-app policy, rule 2 (the tie-break is an open question)
Example: given member 3 has three returned loans, when member 3 requests the history twice with no change between, then both replies list the same entries in the same order.

### R13. One catalogue lookup per request
A history request asks the catalogue once, through `lookup_many`, for all of its work ids together, and asks for each work id only once even if it appears on several loans. `lookup` is not called in a loop.
Source: catalogue policy, rules 1 and 2
Example: given member 3 has two returned loans of copies of work `w1` and one returned loan of a copy of work `w2`, when member 3 requests the history, then the catalogue receives exactly one request, and it asks for `w1` and `w2` once each.

### R14. Catalogue down
When the catalogue cannot be reached, the history is still returned with 200, and each entry has `title` and `author` set to null. The catalogue is not retried.
Source: catalogue policy, rule 3
Example: given the catalogue is down and member 3 has one returned loan, when member 3 requests the history, then the reply is 200 with one entry whose `title` and `author` are null, and the catalogue was asked only once.

### R15. Reading a history writes no audit entry
A request for a history does not write to the audit log.
Source: audit policy, rule 1 (it covers changes to loans, holds, fines or accounts; a read changes none of them)
Example: given staff id `s1` requests `/members/3/history`, when the reply comes back, then the audit log has no new row.

### R16. No names, titles or work ids in logs
Nothing written to the application log or the audit log by a history request contains a member's name, email or card number, or a title, author or work id next to a member id. A member id alone is allowed.
Source: privacy policy, rules 2 and 3
Example: given member 3 has a returned loan of work `w1` titled "Dune", when member 3 requests the history, then no log or audit line contains "Dune", the author, `w1`, or member 3's name, email or card number.

## Design notes
- **Route and handler (`app.py`).** One new route, `GET /members/{id}/history`, added to `routes()`. The handler checks the caller with `require_self_or_staff` and the member with `members.get`, as `member_loans` does. It shows each entry through a small view function that gives only `title` and `author`, and it returns the page in the standard shape. The handler stays thin: the rules live in a business module.
- **Business rules (`loans.py`).** The query and its rules go here, since the architecture puts business rules in the table-family module. It selects returned loans of one member (`returned_at` is set), no later than the start of the 365-day window, and joins to `copies` to get each loan's `work_id`. It does not filter on the copy's status (R7). Titles and authors are not in the database, so the function asks `ctx.catalogue` once for all work ids on the page and handles `CatalogueDown` by using null values (R13, R14). `lookup_many` takes up to 50 ids, and a page holds at most 50 loans, so one call per request always fits.
- **Window (`clock.py`).** Today comes from `ctx.clock.today()`, the only place that reads the time, so tests can fix it. The stored `returned_at` values use the `YYYY-MM-DDTHH:MM:SSZ` text form from `clock.stamp`; the window start should be written in the same form so that a plain text comparison is correct. The exact cut-off day is open (see Open questions).
- **Order and cursor.** The existing `page()` helper and `after()` parser assume the cursor is an integer id and that results are sorted by id ascending. A history is sorted by return time, newest first, so its cursor has to carry both the return time and the id, and the parser for it must reject anything else with 400. The tie-break on the sort key is the decision that Open question 4 leaves open.
- **Index and schema.** The existing `loans_by_member` index on `(member_id, returned_at)` already covers the filter. No migration is needed.
- **Config (`config.py`).** The 365-day value is a fixed rule in the intent, not a setting the library changes today. Keep it as a named constant next to the query. Move it to `Config` only if the library asks to change it.
- **Catalogue (`catalogue.py`).** No change. `lookup_many` already batches, and it leaves unknown ids out of its result, which the handler needs to know about for Open question 3.
- **Audit (`audit.py`).** Not called from the history path (R15).
- **Outbox (`outbox.py`).** Not used. Privacy policy rule 4 does not apply because nothing is sent.
- **Errors (`errors.py`).** 403, 404 and 400 come from the existing helpers `forbidden`, `not_found` and `bad_request`. No new error codes are needed.
- **Tests.** New tests would sit beside the existing ones in `tests/`, using `Library`, `FixedClock` and `FakeCatalogue` from `tests/conftest.py`. The examples above can be turned into tests directly. The fake catalogue already records each request, which R13 and R14 need.
- **Response.** Adding fields to an entry later is safe for the app (mobile-app policy, rule 1), but once shipped a field keeps its type. Any extra field, such as dates, must follow the API date and time formats (API policy, rule 4).

## Out of scope
- Showing current loans, holds or fines. The ticket asks only for past loans.
- Any change to how loans are made or returned.
- Any change to the legacy catalogue.

## Open questions
1. Should each entry show anything besides `title` and `author`, such as the date borrowed or the date returned? (From the intent. The requester does not know yet.)
2. Does a loan returned exactly 365 days ago appear? (From the intent. The requester does not know yet.) Related: "today" is the UTC date from `clock.today()`. The intent does not say whether the library's local date should be used instead.
3. When the catalogue has no record for a work id, is the entry kept with `title` and `author` null, or left out? (From the intent. The requester does not know yet. The catalogue policy covers only the case where the catalogue is down. `lookup_many` leaves unknown ids out of its result, so the code has no record to show for them until this is decided.)
4. Two loans returned in the same second have the same sort key (R5, R12). Which one is listed first? The mobile-app policy requires a fixed order, but no rule says what it is.
5. Should a staff member's reading of a member's history be recorded? R15 follows the audit policy, which covers changes only. The head of lending owns that policy and may want reads recorded.
