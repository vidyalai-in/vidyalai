# Spec: Which titles need more copies

Status: draft

Source ticket: `GET /reports/demand` returns a list of `{"work_id", "waiting", "copies", "buy", "title"}`. `buy` is how
many more copies to get. Intent: `changes/cr16/intent.md`.

## Requirements

### R1. Route and response shape
`GET /reports/demand` returns one object per title that needs more copies, with `work_id`, `waiting`, `copies`, `buy`
and `title`, inside the standard list shape `{"items": [...], "next": <cursor or null>}`.
Source: ticket, Interface; API policy rule 5. The ticket says "a list"; this spec uses the policy's wrapper. See Open questions, item 7.
Example: given no title has more than 3 people waiting per copy, when staff call `GET /reports/demand`, then the response is 200 with the body `{"items": [], "next": null}`.

### R2. Paging
At most 50 items are returned per page. The next page is requested with `?after=<cursor>`, where the cursor is the `next` value of the previous page. A malformed cursor is refused with 400.
Source: API policy rules 2 and 5.
Example: given 51 titles that need more copies, when staff call `GET /reports/demand`, then 50 items come back and `next` is not null; when staff call `GET /reports/demand?after=<that next>`, then the 51st title comes back and `next` is null. Given `?after=abc`, then the response is 400.

### R3. Waiting holds
A title's `waiting` is the number of its holds whose status is `waiting`. Holds with any other status are not counted.
Source: intent, "What they want" (how many holds on it are waiting); the `holds` status values in `migrations/001_init.sql`. Whether holds with status `ready` count is open: Open questions, item 2.
Example: given title W1 with 4 holds in status `waiting`, 1 hold in status `cancelled` and no copies, when staff call `GET /reports/demand`, then the W1 row has `waiting` 4.

### R4. Copies the library has
A title's `copies` is the number of its copies whose status is not `missing`. Missing copies are never counted.
Source: intent, Rules and limits, bullet 3. Whether copies with status `on_loan` or `on_hold_shelf` count is open: Open questions, item 1.
Example: given title W2 with 2 `available` copies, 1 `missing` copy and 8 waiting holds, when staff call `GET /reports/demand`, then the W2 row has `copies` 2 and `buy` 1.

### R5. Target copies
A title's target is the number of copies that gives at most 3 people waiting per copy: its waiting holds divided by 3, rounded up. The target is not the waiting holds minus the copies.
Source: intent, Rules and limits, bullet 1.
Example: given title W3 with 7 waiting holds and no copies, when staff call `GET /reports/demand`, then the W3 row has `buy` 3, because the target is 3.

### R6. Copies to buy
For each listed title, `buy` is the target from R5 minus `copies` from R4.
Source: intent, Rules and limits, bullet 2; ticket, `buy`.
Example: given title W4 with 4 waiting holds and 1 `available` copy, when staff call `GET /reports/demand`, then the W4 row has `buy` 1, because the target is 2 and 2 minus 1 is 1.

### R7. Listing threshold
A title is listed only when its waiting holds are more than 3 times its copies. A title that is not above that line is left out, including one with exactly 3 times.
Source: intent, Rules and limits, bullet 4.
Example: given title W5 with 3 waiting holds and 1 `available` copy, when staff call `GET /reports/demand`, then W5 is not in `items`. Given title W6 with 4 waiting holds and 1 `available` copy, then W6 is in `items` with `buy` 1.

### R8. Titles with waiting holds and no copies
A title with at least one waiting hold and no copies is always listed.
Source: intent, Rules and limits, bullet 5.
Example: given title W7 with 1 waiting hold and no copies, when staff call `GET /reports/demand`, then W7 is listed with `copies` 0 and `buy` 1.

### R9. Order
Titles with no copies come first. The rest follow from the most people waiting per copy down to the fewest.
Source: intent, Rules and limits, bullet 6. How ties are ordered is open: Open questions, item 6.
Example: given W8 with no copies and 1 waiting hold, W9 with 1 copy and 5 waiting holds, and W10 with 2 copies and 8 waiting holds, when staff call `GET /reports/demand`, then the items are in the order W8, W9, W10.

### R10. Title name
`title` is the catalogue's name for the work. The names for one page are fetched in one batched catalogue lookup of that page's work ids, each looked up once. When the catalogue does not know a work, or cannot be reached, `title` is null and the request still returns 200 with the other fields.
Source: intent, "What they want" (the title's name); catalogue policy rules 1, 2 and 3.
Example: given the catalogue names W9 "Dune" and W9 is listed, when staff call `GET /reports/demand`, then W9's `title` is "Dune". Given the catalogue cannot be reached, when staff call `GET /reports/demand`, then the response is 200 and W9's `title` is null.

### R11. Read only
The report changes nothing. It writes no hold, copy, loan, fine, audit entry or outbox message.
Source: intent, "What they want" (read-only); audit policy rules 1 and 4; privacy policy rule 4.
Example: given the holds, copies, audit_log and outbox tables, when staff call `GET /reports/demand`, then the row counts of those four tables are unchanged.

### R12. No member data in the report or the logs
The report shows no member id, name, email or card number. Nothing the request logs puts a title or work id next to a member id.
Source: ticket and intent, "Who it affects" (the report carries no member information); privacy policy rules 2 and 3. Privacy rule 1 is not triggered, because the report shows counts per title and no member's holds. Who may read the report is open: Open questions, item 3.
Example: given member 3 has a waiting hold on W9, when staff call `GET /reports/demand`, then no row in the response has a `member_id` field, and the application log has no line that contains both "W9" and "3".

## Design notes

- **New business module.** Put the demand calculation (R3 to R9) in a new module, for example `reports.py`. It reads two table families, holds and copies, and `architecture.md` says business rules live in business modules. The module must not import `app` or `web`.
- **Route.** Add `GET /reports/demand` to the routes in `app.py`. The handler stays thin: read the query, call the module, return the page. Access checks wait on Open questions, item 3.
- **Paging.** The existing `page()` helper takes the cursor from the last item's `id`, and `after()` accepts only digits. This report's order is not the id order, so its cursor has to encode the position in the report's ordering. Do not change the helper's behaviour for the other lists.
- **Catalogue.** The route makes one `lookup_many` call per page, with at most 50 work ids, which matches the page size. It catches `CatalogueDown` and sets `title` to null, and does not retry. The client's 20-requests-a-second limit is shared with 10 other libraries, so this also keeps the load low. It does not look up titles that are not on the page.
- **Data.** The rules need no change to the schema. The `holds` table already has an index on work id, status and id. The `copies` table has no index on `work_id`, and the report groups copies by work id across all titles. Decide whether to add a migration with that index once the expected number of titles is known (Open questions, item 5).
- **Arithmetic.** Use whole numbers only: the target is the waiting count divided by 3, rounded up, and the threshold is waiting greater than 3 times copies. Compare ratios for ordering with whole numbers, not floats. The 3 people per copy is a fixed rule of the intent, so it is not added to `config.py`, which holds the loan rules the library can change.
- **Transaction.** `app.py` already runs each request in one transaction, and the report only reads, so it sees one consistent snapshot and has nothing to roll back.
- **Time.** The report prints no time, so it does not need `clock.py`. If Open questions, item 4 is answered with a daily run, the run becomes a `POST /jobs/<name>` job, and the audit policy's rule 3 applies to it.
- **Money and dates.** The money and date rules of the API policy (rules 3 and 4) do not apply, because the report has no money or date fields.
- **Tests.** The in-process `Client` in `web.py` can call the route directly, so each example above can become a test in the existing test style.

## Out of scope

From the intent, to be confirmed by the requester:

- Placing orders for copies, with a supplier or the catalogue.
- Changing holds, copies or loans.
- Sending anything to members.

Also out of scope, because nothing in the ticket, intent or policies asks for them:

- A per-member view, or any list of which members are waiting.
- Making the "3 people per copy" number a setting.
- Exports or other formats besides the JSON list.

## Open questions

1. **Copies on loan and on the hold shelf** (intent, question 1). Do copies with status `on_loan` and `on_hold_shelf` count as copies the library has? Only `missing` is decided (R4). The requester does not know.
2. **Ready holds** (intent, question 2). Do holds with status `ready`, with a copy on the hold shelf, count as waiting? R3 counts only `waiting` until this is answered. The requester does not know.
3. **Who may read the report** (intent, question 3). Library staff only, or any signed-in member too? The route's check depends on it, and the privacy policy does not settle it. The requester does not know.
4. **Freshness** (intent, question 4). Must the numbers be live at the time of the request, or may they come from the last daily run? The requester does not know.
5. **Size** (intent, question 5). The pages question is answered by API policy rule 5: 50 items per page (R2). The largest number of titles is still unknown. It decides whether the `copies` index in Design notes is needed. The requester does not know.
6. **Ties.** How are titles ordered when they have no copies and so cannot be ordered by their ratio (R9)? How are titles with the same waiting per copy ordered? A stable cursor needs an answer. The ticket, intent and policies do not say.
7. **Shape.** The ticket says the endpoint "returns a list". R1 uses the policy's `{"items", "next"}` wrapper. Confirm that the ticket means this shape.

## Answers from the requester

1. Question: **Copies on loan and on the hold shelf** (intent, question 1). Do copies with status `on_loan` and `on_hold_shelf` count as copies the library has? Only `missing` is decided (R4). The requester does not know.
   Answer: I don't know whether copies on loan or on the hold shelf count as copies we have.
2. Question: **Ready holds** (intent, question 2). Do holds with status `ready`, with a copy on the hold shelf, count as waiting? R3 counts only `waiting` until this is answered. The requester does not know.
   Answer: I don't know whether holds that are already ready count as waiting.
3. Question: **Who may read the report** (intent, question 3). Library staff only, or any signed-in member too? The route's check depends on it, and the privacy policy does not settle it. The requester does not know.
   Answer: I don't know who may read the report.
4. Question: **Freshness** (intent, question 4). Must the numbers be live at the time of the request, or may they come from the last daily run? The requester does not know.
   Answer: I don't know whether the numbers must be live or may come from the last daily run.
5. Question: **Size** (intent, question 5). The pages question is answered by API policy rule 5: 50 items per page (R2). The largest number of titles is still unknown. It decides whether the `copies` index in Design notes is needed. The requester does not know.
   Answer: I don't know how many titles the report could have at most, or whether it must be split into pages.
6. Question: **Ties.** How are titles ordered when they have no copies and so cannot be ordered by their ratio (R9)? How are titles with the same waiting per copy ordered? A stable cursor needs an answer. The ticket, intent and policies do not say.
   Answer: Titles with no copies come before all others, and the rest are ordered by most people waiting per copy first. I don't know how ties are ordered.
7. Question: **Shape.** The ticket says the endpoint "returns a list". R1 uses the policy's `{"items", "next"}` wrapper. Confirm that the ticket means this shape.
   Answer: I don't know whether it should use the wrapper with items and next. The ticket says only that it returns a list of those five fields.
