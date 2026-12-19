# Spec: Show titles in the loans list

Status: draft

Sources: ticket "Show titles in the loans list"; `changes/cr06/intent.md` (accepted by the product owner); `docs/policies/` as cited per requirement.

## Requirements
### R1. Titles and authors in the loans list
Each item in `GET /members/{id}/loans` also has `title` and `author` of the loan's work. The fields the list already shows keep their names and values.
Source: ticket, Interface; intent, What they want, bullet 1; intent, Rules and limits, bullet 1.
Example: given member 3 has open loan 7 on copy 12 of work "w1", and the catalogue records "w1" as title "Dune" and author "Frank Herbert", when member 3 gets `/members/3/loans`, then item 7 has title "Dune", author "Frank Herbert", copy_id 12 and returned_at null.

### R2. Titles and authors on the single-loan view
`GET /loans/{id}` also returns `title` and `author` of the loan's work, in the same form as in R1.
Source: intent, What they want, bullet 2.
Example: given loan 7 as in R1, when member 3 gets `/loans/7`, then the response has title "Dune", author "Frank Herbert", and every field it had before.

### R3. Work unknown to the catalogue
If the catalogue has no record of a loan's work, that item's `title` is the string "Unknown title" and its `author` is null; the item is still returned.
Source: intent, Rules and limits, bullet 2.
Example: given open loan 8 on work "w9", which the catalogue does not know, when member 3 gets `/members/3/loans`, then item 8 has title "Unknown title" and author null, and the other items are unchanged.

### R4. Catalogue down
When the catalogue cannot be reached, the list and the single-loan view still succeed; `title` and `author` are null, the other fields are as usual, and the catalogue is not called again for that request.
Source: docs/policies/catalogue.md, rule 3. Conflicts with docs/policies/data-quality.md, rule 2; see Open questions 1 and 2. This requirement is not final until Open question 1 is answered.
Example: given the catalogue is switched off and member 3 has open loan 7 on work "w1", when member 3 gets `/members/3/loans`, then the status is 200, item 7 has title null and author null, and the catalogue received exactly one request.

### R5. One catalogue request per response
A list request asks the catalogue once, for the distinct work ids of the items on that page; a single-loan request asks it once, for its one work.
Source: docs/policies/catalogue.md, rules 1 and 2.
Example: given member 3 has three open loans on copies of work "w1" and one on work "w2", when member 3 gets `/members/3/loans`, then the catalogue receives one request, and that request asks for "w1" and "w2" only.

### R6. Titles and authors are not stored
Titles and authors are read from the catalogue on each request and are not written to our database.
Source: docs/policies/data-quality.md, rule 1.
Example: given the catalogue gives "Dune" as the title of work "w1", when the catalogue then gives "Dune (2nd ed.)" and member 3 gets `/members/3/loans` again, then item 7 shows "Dune (2nd ed.)".

### R7. Only the member and staff see titles
The title and author of a loan are returned only to the member the loan belongs to and to staff; any other caller gets the same 403 as today.
Source: docs/policies/privacy.md, rule 1; docs/policies/api.md, rule 2.
Example: given loan 7 belongs to member 3, when member 4 gets `/members/3/loans` or `/loans/7`, then both return 403 and the body contains no title or author.

### R8. No titles in the logs
Titles, authors and work ids are not written to the application log or the audit log next to a member id, including when the catalogue is down.
Source: docs/policies/privacy.md, rules 2 and 3.
Example: given the catalogue is switched off, when member 3 gets `/members/3/loans`, then the application log written for that request contains no title, no author and no work id.

### R9. Reads write no audit entry
Showing titles writes nothing to the audit log, including when a member of staff makes the request.
Source: docs/policies/audit.md, rule 1 (it covers changes; a read is not one).
Example: given staff "s1" and open loan 7, when staff "s1" gets `/members/3/loans` and `/loans/7`, then the audit log gains no rows.

### R10. The list keeps its page shape
The list is still `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, with `?after=<cursor>`, and the titles are added only to the items on the page.
Source: docs/policies/api.md, rule 5.
Example: given member 3 has 51 open loans, the 51st on work "w51", when member 3 gets `/members/3/loans`, then 50 items are returned, `next` is the id of the 50th item, and the catalogue is not asked about "w51".

### R11. Existing fields keep their types
In the list and the single-loan view, the fields that were already there keep their names, and ids and copy ids are JSON numbers, not text.
Source: docs/policies/data-quality.md, rule 3; intent, What they want, bullet 1.
Example: given loan 7 on copy 12, when member 3 gets `/members/3/loans`, then the item has `"id": 7` and `"copy_id": 12` as numbers.

### R12. Errors keep their shape and codes
An unknown loan still returns 404 with the standard error body, `{"error": {"code": "not_found", "message": "..."}}`.
Source: docs/policies/api.md, rules 1 and 2.
Example: given no loan 999 exists, when staff "s1" gets `/loans/999`, then the status is 404 and `error.code` is "not_found".

## Design notes
- **No schema change, no migration.** Titles and authors come from the catalogue at read time (R6). The loan rows do not hold a work id; it is on `copies.work_id`. The loans query should bring the work id in with each loan, in one query, so the list does not look up each copy on its own.
- **`loans.py` (business module)** gets the join of loan rows with catalogue records and the rules in R3 and R4. Architecture says business rules live in business modules and handlers stay thin, so the rule should not sit in `app.py`. It reads the catalogue from `ctx.catalogue`.
- **`app.py`** keeps `loan_view` as it is for `POST /loans` and `POST /loans/{id}/return` (out of scope, see below). The list and the single-loan route use a view that adds `title` and `author`.
- **Batching.** The list collects the distinct work ids of the page and makes one `lookup_many` call. A page is at most 50 items, which is the catalogue's batch limit. The catalogue is shared by eleven libraries and allows 20 requests a second, which is why one call per request matters (R5).
- **Enrich after the page is cut.** `page()` fetches 51 loans to learn whether there is a next page. Only the 50 returned items should be looked up, so the extra loan costs no catalogue work (R10).
- **Failure handling.** `CatalogueDown` is caught in the join and turned into null values (R4). It must not reach `app.handle`, because that would roll back the request and return 500. Only `CatalogueDown` is caught; other errors are not in the policy (Open question 6).
- **Logging.** The `CatalogueDown` message is not logged with a member id (R8). The existing unexpected-error log writes only method and path, which is fine.
- **Transactions.** The catalogue call runs inside the request's database transaction (architecture). It is a read with a 2 second timeout, so a slow catalogue keeps that transaction open for up to 2 seconds. Accepted for now; no change proposed.
- **`catalogue.py`.** No change expected. `lookup_many` already leaves unknown ids out (R3) and raises `CatalogueDown` on network errors.
- **Tests.** `tests/conftest.py` already has a `FakeCatalogue` with a switch for "down" and a log of requests (used by R4 and R5). It returns a title for every id, so it needs a way to mark a work as unknown for R3. New tests go in `tests/test_loans.py` and `tests/test_api.py`, one per requirement's example.
- **Not affected.** Holds, fines and members are unchanged. Nothing is sent, so `docs/policies/privacy.md` rule 4 (outbox) does not apply. No new dates or money are added, so `docs/policies/api.md` rules 3 and 4 need nothing new.

## Out of scope
- `GET /members/{id}/holds`. Holds are not decided (Open question 3).
- The responses of `POST /loans` and `POST /loans/{id}/return`. They keep their current fields.
- Changes to how loans are made, returned or charged, as in the intent.
- Changes to the catalogue, and caching of catalogue results.
- Sorting or searching the list by title or author.

## Open questions
1. **Policy conflict on catalogue outages (blocks R4).** `docs/policies/catalogue.md` rule 3 says to keep serving pages with null values and not to fail when the catalogue is down. `docs/policies/data-quality.md` rule 2 says never to send an incomplete answer and to answer 503 when a source is down. Both are about this case. The integrations lead and the data lead need to say which one applies here.
2. **Title when the catalogue is down.** The intent sets "Unknown title" only for a work with no record. R4 follows catalogue rule 3, so the title is null. Confirm that a down catalogue gives a null title and not "Unknown title".
3. **Holds.** Should `GET /members/{id}/holds` show titles and authors too? The requester does not know (intent, open question 1).
4. **Works with several authors.** The catalogue record has one author field. What the list should show for a work with more than one author is not decided (intent, open question 2).
5. **Why titles are needed.** The requester does not know what members or staff will do with titles that copy numbers do not allow (intent, open question 3). This does not change R1 to R12, but it may change which fields are needed later.
6. **Malformed catalogue reply.** If the catalogue answers with something that is not valid JSON, `lookup_many` raises `ValueError`, which becomes a 500. The policies cover a catalogue that is down, not one that answers badly. Should a bad reply be treated like an outage (R4) or fail the request?
