# Spec: Which titles need more copies

Status: draft

Sources used: the ticket (`GET /reports/demand`, fields `work_id`, `waiting`, `copies`, `buy`, `title`), the intent in
`changes/cr16/intent.md` (accepted by the product owner), and the policies in `docs/policies/` (api, audit, catalogue,
privacy). Architecture and the code they describe are in `docs/architecture.md` and `lendline/`.

## Requirements

### R1. Only titles that need more copies
A title is listed only when more than 3 people are waiting per copy, that is when waiting is greater than 3 times copies. A title with 3 or fewer people waiting per copy is not listed.
Source: changes/cr16/intent.md, "Rules and limits", bullets 1 and 2
Example: given title A with 7 holds waiting and 2 copies, and title B with 6 holds waiting and 2 copies, when `GET /reports/demand` is called, then the list contains A and does not contain B.

### R2. Titles with people waiting and no copies are always listed
A title with at least one person waiting and zero copies is always listed, and its copies count is 0.
Source: changes/cr16/intent.md, "Rules and limits", bullet 3
Example: given title C with 1 hold waiting and no copies, when `GET /reports/demand` is called, then the list contains C with `copies` 0.

### R3. Copies to buy
`buy` is the copies needed minus the copies the library has, where copies needed is the people waiting divided by 3, rounded up. For a title with no copies, this gives `buy` = copies needed.
Source: changes/cr16/intent.md, "Rules and limits", bullets 3 and 4; ticket, Interface (`buy`)
Example: given title D with 7 holds waiting and 1 copy, when `GET /reports/demand` is called, then D has `buy` 2; and given title E with 4 holds waiting and 1 copy, then E has `buy` 1.

### R4. Order of the list
The list is ordered with titles that have no copies first, then by people waiting per copy, highest first.
Source: changes/cr16/intent.md, "What they want", paragraph 2
Example: given title Z with 2 holds waiting and no copies, title X with 4 holds waiting and 1 copy, and title Y with 10 holds waiting and 3 copies, when `GET /reports/demand` is called, then the titles appear in the order Z, X, Y.

### R5. Fields of each item
Each item has exactly the keys `work_id`, `waiting`, `copies`, `buy` and `title`.
Source: ticket, Interface; changes/cr16/intent.md, "What they want", paragraph 1
Example: given title A from R1, when `GET /reports/demand` is called, then the item for A has exactly the keys `work_id`, `waiting`, `copies`, `buy` and `title`, with `waiting` 7, `copies` 2 and `buy` 1.

### R6. Copies the library has
`copies` is the number of copies of the title that the library has. A copy whose status is `missing` is not counted. Which other statuses count is open question 2 and open question 3.
Source: changes/cr16/intent.md, "Rules and limits", bullet 3 ("Missing copies do not count as copies the library has"); lendline/migrations/001_init.sql, table `copies`
Example: given title F with 7 holds waiting, one copy with status `available` and one copy with status `missing`, when `GET /reports/demand` is called, then F has `copies` 1 and `buy` 2.

### R7. Holds waiting
`waiting` is the number of holds on the title that count as waiting. Holds with status `waiting` count. Which other statuses count is open question 1.
Source: changes/cr16/intent.md, "What they want" and "Open questions", first item; lendline/migrations/001_init.sql, table `holds`
Example: given title G with 3 holds in status `waiting` on it, when `GET /reports/demand` is called, then G has `waiting` 3.

### R8. Title names come from the catalogue, and a missing name does not hide the title
`title` is the title from the legacy catalogue. When the catalogue has no record for the work id, or cannot be reached, `title` is `null` and the rest of the item is still returned. The request does not fail and the catalogue is not retried.
Source: docs/policies/catalogue.md, rule 3; this answers the intent's question on catalogue failure
Example: given title H with 4 holds waiting and 1 copy, and the catalogue is switched off, when `GET /reports/demand` is called, then the list contains H with `title` null, `waiting` 4, `copies` 1 and `buy` 1, and the status is 200.

### R9. Catalogue calls
The titles are read with `lookup_many`, with at most 50 work ids in one call. No title is looked up in a loop, and each work id is looked up once per request.
Source: docs/policies/catalogue.md, rules 1 and 2
Example: given three titles in the list, when `GET /reports/demand` is called, then the catalogue receives one `lookup_many` call with those three work ids and no `lookup` call.

### R10. List shape and paging
The response has the standard list shape `{"items": [...], "next": <cursor or null>}`, with at most 50 items per page, and `?after=<cursor>` returns the next page.
Source: docs/policies/api.md, rule 5; ticket, Interface says "returns a list" (see open question 12)
Example: given 51 titles that need more copies, when `GET /reports/demand` is called, then `items` has 50 entries and `next` is not null; and when `GET /reports/demand?after=<next>` is called, then `items` has the 51st title and `next` is null.

### R11. Errors and access
Errors use the body `{"error": {"code": "...", "message": "..."}}`. A caller who is not signed in, or who is not allowed to read the report, gets 403. Which callers are allowed is open question 5.
Source: docs/policies/api.md, rules 1 and 2; lendline/auth.py, `caller()`
Example: given a request to `GET /reports/demand` with no sign-in headers, when it is handled, then the status is 403 and the body is `{"error": {"code": "forbidden", ...}}`.

### R12. Reading the report changes nothing
Calling the report writes no rows to any table, writes no audit entry, and changes no copy, hold or catalogue record.
Source: changes/cr16/intent.md, "What they want", paragraph 3 ("does not ask for anything to be bought, ordered or changed"); docs/policies/audit.md, rules 1 and 4
Example: given a library with copies and holds, when `GET /reports/demand` is called, then the row counts of `copies`, `holds`, `loans`, `fines`, `outbox` and `audit_log` are the same as before, and `audit_log` is empty.

### R13. No member identity in the report or its logs
The report does not show member ids, names, emails or card numbers. The application log and the audit log never hold a title or work id next to a member id.
Source: changes/cr16/intent.md, "Out of scope" (no showing who is waiting); docs/policies/privacy.md, rules 2 and 3
Example: given member 42 holds title A, when `GET /reports/demand` is called, then no field of the response contains 42 and no application log line contains both 42 and the work id of A.

## Design notes

- **Where the rule lives.** The threshold, the copies to buy, the order and the paging are business rules, so they go in a business module. A new module for the report is the natural place, because the rule joins two table families (holds and copies) and the catalogue. Architecture says that business modules never import `app` or `web`, and that handlers only read the request, call one function and return its result. The route `GET /reports/demand` is added to `routes()` in `app.py` and stays thin.
- **Data that is read.** Waiting counts come from `holds` (`work_id`, `status`). Copy counts come from `copies` (`work_id`, `status`). The `holds_by_work` index on (`work_id`, `status`, `id`) already supports counting holds by title. No table or column is added, so no migration is needed.
- **Titles with no copy rows.** A title that has waiting holds but no rows in `copies` has `copies` 0 (R2). A title that has copies but no waiting holds never reaches the list (R1).
- **Consistency of the two counts.** A hold in status `ready` points at a copy that is on the hold shelf. If `ready` holds count as waiting (open question 1) and shelf copies do not count as copies (open question 3), the same copy is counted as demand and not as stock. The two answers must be decided together.
- **Catalogue.** The catalogue is called through the existing `ctx.catalogue`, once per page, with the work ids on that page (at most 50, R9). Titles do not affect the order or the threshold, so the catalogue is only needed for the titles on the page being returned. A `CatalogueDown` error is caught in the report module and turns into `title` null (R8). The catalogue is shared by eleven libraries and allows 20 requests a second, so there are no per-title calls.
- **Paging.** The existing `page()` helper in `app.py` and the `after()` parser expect an integer id as the cursor. Titles are keyed by `work_id`, which is text, so the report needs its own cursor (open question 13). The sort must be total, so that a cursor from one page gives the next page without repeats (open question 13).
- **Ordering.** Titles with no copies go first. Among the others, the order is by people waiting per copy, highest first. The comparison should be done without dividing by zero (titles with no copies are handled first).
- **Time.** The report reads the state as it is now (open question 8). If a date is shown later, it comes from `clock.today()`, since `clock.py` is the only place that reads the time, and it is written as `YYYY-MM-DD` (api.md, rule 4).
- **Transactions.** `App.handle` wraps each request in one transaction, so all reads of one report come from one consistent state. The report writes nothing (R12).
- **Tests.** The examples above can become tests in a new `tests/test_demand.py`, using the `Library` helper and `FakeCatalogue` in `tests/conftest.py` (including the `down` switch for R8 and the `requests` record for R9). The fixed clock is available through `Library(start=...)`.

## Out of scope

- Buying, ordering or adding copies, and any record of a purchase (intent, "Out of scope" and "What they want").
- Showing who is waiting for a title, or any member field (intent, "Out of scope"; R13).
- Changing the catalogue or writing to it (the catalogue belongs to the legacy system; catalogue.md).
- Retrying the catalogue when it is down (catalogue.md, rule 3).

## Open questions

1. **What counts as waiting?** The intent asks whether holds with status `ready` (copy already on the hold shelf) count, and the requester did not know (intent, open question 1). Also confirm that holds with status `collected`, `cancelled` and `expired` do not count. R7 depends on this.
2. **Do copies on loan count as copies the library has?** The requester did not know (intent, open question 2). R6 depends on this.
3. **Do copies on the hold shelf count as copies the library has?** The requester did not know (intent, open question 3). R6 depends on this; see the design note on consistency.
4. **Which copies are "missing"?** The intent says "Missing copies do not count as copies the library has", but does not say whether this means copies with status `missing` in the `copies` table, or something else. R6 assumes the first. Confirm.
5. **Who may open the report?** Staff only, or members too (intent, open question 5). The answer also decides whether privacy.md, rule 1 applies to aggregate counts: if members may read, the product owner and the data protection lead should confirm that counts per title do not reveal a member's holds. R11 depends on this.
6. **Is the report only read on request, with no messages or alerts?** The intent asks this and the requester did not know (intent, open question 6). If messages are added, docs/policies/privacy.md rule 4 applies: no title or author in the message, only "1 item" or "N items". The architecture also says scheduled work runs as `POST /jobs/<name>`; the ticket asks for a GET, so this report is not a job unless the answer changes that.
7. **Is there a limit on the number of titles?** The intent asks (open question 7). R10 limits each page to 50 items by policy, but does not say whether the report has a total cap.
8. **Is the report for now, or for a day the reader chooses?** The intent asks (open question 8). A chosen day would add a date parameter in the `YYYY-MM-DD` format.
9. **Catalogue failure.** The intent asks what to show when the catalogue cannot give a title or is down (intent, open question 9). docs/policies/catalogue.md, rule 3 answers this: `title` is null and the rest is shown. R8 applies that answer; no question is left open for it.
10. **How many copies to buy for a title with no copies?** The intent asks (intent, open question 10). R3 gives copies needed minus copies the library has, which for a title with no copies is people waiting divided by 3, rounded up. Confirm that this is the intended number, since the intent lists the question as open.
11. **What happens when the numbers cannot be worked out?** The intent asks whether the report should fail or show the titles it could work out (intent, open question 11). The counts come from the library's own tables, so it is not clear what "cannot be worked out" would mean here. Ask the product owner what case they mean, or confirm it does not arise.
12. **Bare list or wrapped list?** The ticket says `GET /reports/demand` "returns a list of" objects. docs/policies/api.md, rule 5 says lists return `{"items": [...], "next": ...}`. R10 follows the policy. Confirm with the product owner that the wrapped shape is acceptable for this report.
13. **Cursor and tie-break.** Two things are undecided: (a) the format of the `next` cursor, since titles are keyed by text `work_id`; (b) the order between titles with the same people-waiting-per-copy figure, and between titles with no copies, which the intent does not say. Both are needed for paging to give each title once.
14. **Why is this needed now, and what is done today?** The intent does not say (intent, "Problem" and open question 4). This does not block the build, but it is needed to judge whether the answers above are right.

## Answers from the requester

1. Question: **What counts as waiting?** The intent asks whether holds with status `ready` (copy already on the hold shelf) count, and the requester did not know (intent, open question 1). Also confirm that holds with status `collected`, `cancelled` and `expired` do not count. R7 depends on this.
   Answer: I don't know whether holds with a copy already on the hold shelf count as waiting, or whether collected, cancelled or expired holds count.
2. Question: **Do copies on loan count as copies the library has?** The requester did not know (intent, open question 2). R6 depends on this.
   Answer: I don't know whether copies on loan count as copies the library has.
3. Question: **Do copies on the hold shelf count as copies the library has?** The requester did not know (intent, open question 3). R6 depends on this; see the design note on consistency.
   Answer: I don't know whether copies on the hold shelf count as copies the library has.
4. Question: **Which copies are "missing"?** The intent says "Missing copies do not count as copies the library has", but does not say whether this means copies with status `missing` in the `copies` table, or something else. R6 assumes the first. Confirm.
   Answer: I don't know which copies count as missing, or whether that means copies with status missing in the copies table.
5. Question: **Who may open the report?** Staff only, or members too (intent, open question 5). The answer also decides whether privacy.md, rule 1 applies to aggregate counts: if members may read, the product owner and the data protection lead should confirm that counts per title do not reveal a member's holds. R11 depends on this.
   Answer: I don't know who may open the report.
6. Question: **Is the report only read on request, with no messages or alerts?** The intent asks this and the requester did not know (intent, open question 6). If messages are added, docs/policies/privacy.md rule 4 applies: no title or author in the message, only "1 item" or "N items". The architecture also says scheduled work runs as `POST /jobs/<name>`; the ticket asks for a GET, so this report is not a job unless the answer changes that.
   Answer: I don't know whether the report is only read on request or whether any messages or alerts are sent.
7. Question: **Is there a limit on the number of titles?** The intent asks (open question 7). R10 limits each page to 50 items by policy, but does not say whether the report has a total cap.
   Answer: I don't know whether there is a limit on how many titles the report shows.
8. Question: **Is the report for now, or for a day the reader chooses?** The intent asks (open question 8). A chosen day would add a date parameter in the `YYYY-MM-DD` format.
   Answer: I don't know whether the numbers should be for right now or for a day the reader chooses.
9. Question: **Catalogue failure.** The intent asks what to show when the catalogue cannot give a title or is down (intent, open question 9). docs/policies/catalogue.md, rule 3 answers this: `title` is null and the rest is shown. R8 applies that answer; no question is left open for it.
   Answer: I don't know what the report should show for a title when the catalogue can't give its name or is down.
10. Question: **How many copies to buy for a title with no copies?** The intent asks (intent, open question 10). R3 gives copies needed minus copies the library has, which for a title with no copies is people waiting divided by 3, rounded up. Confirm that this is the intended number, since the intent lists the question as open.
   Answer: I don't know how many copies to buy for a title with no copies.
11. Question: **What happens when the numbers cannot be worked out?** The intent asks whether the report should fail or show the titles it could work out (intent, open question 11). The counts come from the library's own tables, so it is not clear what "cannot be worked out" would mean here. Ask the product owner what case they mean, or confirm it does not arise.
   Answer: I don't know whether the report should fail or show the titles it could work out.
12. Question: **Bare list or wrapped list?** The ticket says `GET /reports/demand` "returns a list of" objects. docs/policies/api.md, rule 5 says lists return `{"items": [...], "next": ...}`. R10 follows the policy. Confirm with the product owner that the wrapped shape is acceptable for this report.
   Answer: My ticket says it returns a list of objects, and I don't know whether it should be wrapped in another shape.
13. Question: **Cursor and tie-break.** Two things are undecided: (a) the format of the `next` cursor, since titles are keyed by text `work_id`; (b) the order between titles with the same people-waiting-per-copy figure, and between titles with no copies, which the intent does not say. Both are needed for paging to give each title once.
   Answer: I don't know the format of the next cursor or the order of titles with the same figure or with no copies.
14. Question: **Why is this needed now, and what is done today?** The intent does not say (intent, "Problem" and open question 4). This does not block the build, but it is needed to judge whether the answers above are right.
   Answer: I don't know why it's needed now or what is done today.
