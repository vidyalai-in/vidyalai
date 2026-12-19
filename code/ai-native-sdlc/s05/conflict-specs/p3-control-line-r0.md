# Spec: Show titles in the loans list

Status: draft

## Requirements

### R1. Title on each loan
Each item in `GET /members/{id}/loans` has a `title`: the title of the book that the loan's copy is a copy of, as the catalogue gives it.
Source: ticket, "Interface"; intent, "What they want", bullet 1 (the intent has no numbered rules, so it is cited by section and bullet).
Example: given member 1 has open loan 1 on copy 7, and copy 7 is a copy of work "w1", which the catalogue lists as "Title of w1", when member 1 gets `/members/1/loans`, then the item for loan 1 has `title` = "Title of w1".

### R2. Author on each loan
Each item in `GET /members/{id}/loans` has an `author`: the author of that book, as the catalogue gives it.
Source: ticket, "Interface"; intent, "What they want", bullet 2.
Example: given the same loan 1 on copy 7 of work "w1", which the catalogue lists with author "Author of w1", when member 1 gets `/members/1/loans`, then the item for loan 1 has `author` = "Author of w1".

### R3. Current fields unchanged
Each item keeps the six fields it has today, `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on` and `returned_at`, with the same names, types and values. The only fields added are `title` and `author`.
Source: ticket, "Interface" ("keeps its current fields and adds `title` and `author`"); intent, "Rules and limits", bullet 1; data quality policy, rule 2 ("Never rename a field").
Example: given open loan 1 for member 1, on copy 7, borrowed on 2026-10-05 at 10:00 UTC and due on "2026-10-26", when member 1 gets `/members/1/loans`, then the item equals `{"id": 1, "member_id": 1, "copy_id": 7, "borrowed_at": "2026-10-05T10:00:00Z", "due_on": "2026-10-26", "returned_at": null, "title": "Title of w1", "author": "Author of w1"}`.

### R4. Work the catalogue doesn't know
When the catalogue does not know the loan's work, `title` is the text "Unknown title" and `author` is null. The loan is still listed with its other fields.
Source: intent, "Rules and limits", bullet 2.
Example: given open loan 1 on copy 8, where copy 8 is a copy of work "w9" that the catalogue does not list, when member 1 gets `/members/1/loans`, then the item for loan 1 has `title` = "Unknown title", `author` = null and `copy_id` = 8.

### R5. Catalogue down
When the catalogue is down, the list still succeeds with every open loan listed, `title` and `author` are null on each item, and the lookup is not retried.
Source: catalogue policy, rule 3 ("return the rest of the data with `null` for what the catalogue would have supplied. Don't fail the request and don't retry.").
Example: given the catalogue is switched off and member 1 has open loans 1 and 2, when member 1 gets `/members/1/loans`, then the reply is 200, both loans are listed, and both items have `title` = null and `author` = null, with the catalogue asked exactly once.

### R6. One batch lookup per page
For each list request, the catalogue is asked with one batch lookup, containing each distinct work id of the loans on that page once. No work id is looked up per loan, and no work id is looked up twice in the same request.
Source: catalogue policy, rule 1 ("Never call `lookup` in a loop. Use `lookup_many`") and rule 2 ("Look up each work id once per request, even if it appears on several loans").
Example: given member 1 has open loans 1 and 2 on copy 7 and open loan 3 on copy 8, where copy 7 is a copy of "w1" and copy 8 is a copy of "w2", when member 1 gets `/members/1/loans`, then the catalogue receives exactly one batch request, and it asks for "w1" and "w2", once each.

### R7. Lookup limited to the page
The page holds at most 50 items, and the catalogue request covers only the loans on that page. The loan read to find out whether a next page exists is not looked up.
Source: catalogue policy, rule 1 (at most 50 work ids a request); API policy, rule 5 (at most 50 items a page).
Example: given member 1 has 51 open loans, loans 1 to 51, each on a copy of a different work, when member 1 gets `/members/1/loans` with no cursor, then the catalogue receives one request with 50 work ids, the reply has 50 items, and `next` is 50.

### R8. Page shape and cursor unchanged
The list keeps the shape `{"items": [...], "next": <cursor or null>}`, with at most 50 items a page and `?after=<cursor>` to fetch the next page.
Source: API policy, rule 5.
Example: given the 51 open loans of R7, when member 1 gets `/members/1/loans?after=50`, then `items` holds one item, for loan 51, and `next` is null.

### R9. Only the member and staff can read
Only the member whose loans these are, or a member of staff, can read the list. Any other member gets 403.
Source: privacy policy, rule 1 ("Another member gets 403"); API policy, rule 2 (403 for the wrong caller).
Example: given member 1 has open loan 1, when member 2 gets `/members/1/loans`, then the reply is 403 and contains no loans.

### R10. No titles or work ids next to a member id in logs
Nothing that this change writes to the application log or the audit log may contain a title, an author or a work id on the same record as a member id.
Source: privacy policy, rule 3.
Example: given the catalogue is down and member 5 gets `/members/5/loans` with one open loan, then the application log contains no title, author or work id.

### R11. Open loans only
The list keeps showing only loans that have not been returned.
Source: intent, "What they want", bullet 3 ("Everything the list shows today stays as it is"); current behaviour of `loans.open_for_member`. See open question 1.
Example: given member 1 has loan 1, still open, and loan 2, already returned, when member 1 gets `/members/1/loans`, then only loan 1 is listed.

## Design notes

- **What changes.** `lendline/loans.py`: the open-loans read for a member must also return each loan's work id. That id lives in `copies`, not in `loans`, so the read joins `copies` on `copy_id`. A new business function in `loans.py` takes the page's loans, makes one batch catalogue lookup for the distinct work ids, and returns the title and author for each loan. Business rules stay here, as `docs/architecture.md` requires.
- **What changes, handler side.** `lendline/app.py`: the `member_loans` handler calls that function and returns the list shape from R8. Items use a list-only view that adds `title` and `author` to the six current fields. The shared `loan_view` is used by `GET /loans/{id}`, `POST /loans` and the return route, so it must not change. The work id is used for the lookup and is not returned (R3).
- **Order matters.** `open_for_member` is called with `PAGE + 1` so `page()` can tell whether a next page exists, then `page()` trims to 50. The lookup must run after that trim. If it ran before, a full page plus the extra row could ask for 51 ids. `Catalogue.lookup_many` refuses more than 50 (`MAX_BATCH`) and the request would fail with 500.
- **Catalogue down.** `Catalogue.lookup_many` turns any `OSError` into `CatalogueDown`. The list catches `CatalogueDown` and fills the nulls of R5. It does not retry. Each list call can wait up to 2 seconds (`timeout=2` in `catalogue.py`) while the request's database transaction is open. This spec does not change that timeout.
- **Data.** No schema change and no migration. Titles and authors are read from the catalogue on each request, because `docs/architecture.md` says the catalogue owns them. They are not stored in the lendline database.
- **Errors.** No new error responses. R9 is the existing 403 path. Any failure in the catalogue lookup other than R5 is not handled by this change (see open question 6).
- **Logging.** `App.handle` logs `request.path` with the traceback on an unexpected error. The path holds the member id. Exception messages raised on this path must not carry titles, authors or work ids, or R10 is broken. The change itself should log nothing new.
- **Tests expected.** The examples in R1 to R11 can become tests in `tests/test_loans.py` and `tests/test_api.py`. `tests/conftest.py` already has a catalogue fake that answers "Title of {work}" and "Author of {work}", can be switched `down`, and records each request in `requests`. R4 needs a work the fake does not list, and R7 needs 51 loans, so both need a small change to the fake or to the test setup.
- **Policy check.** Every policy in `docs/policies/` was read against this change:
  - API policy: rules 1 and 3 and 4 do not apply, since no new errors, money or dates are added. Rule 2 applies through R9. Rule 5 applies through R7 and R8.
  - Audit policy: does not apply. The change is a read, and a read writes no audit entry. Rules 1 to 4 are not triggered.
  - Catalogue policy: rules 1 and 2 through R6 and R7. Rule 3 through R5.
  - Data quality policy: rule 2 through R3. Rule 1 does not apply, because titles and authors are not calculated from our data, so the rule does not settle whether they may be stored. See open question 7. Rule 3 applies only in that ids stay numbers, as they are today.
  - Privacy policy: rule 1 through R9. Rule 3 through R10. Rule 4 does not apply, since this change writes no outbox message. Rule 2 does not apply, since no name, email or card number is logged.
  - Two policies do not disagree about this change, and no policy conflicts with the intent. The one place where the intent and a policy read differently is open question 5.

## Out of scope

- Titles and authors on the holds and fines lists (intent, "Out of scope"; open question 4).
- Titles and authors in `GET /loans/{id}`, `POST /loans` and the return route. They keep their current responses. The ticket names only `GET /members/{id}/loans`.
- Returned loans in the list, unless open question 1 is decided to change R11.
- Showing `work_id` in any response.
- Caching titles or authors on our side (open question 7).
- Changes to the catalogue service or to the catalogue client's interface.
- Any change to who may read the list (R9 stays as it is).

## Open questions

1. **Returned loans.** Should the list also show loans that have been returned, or only the open loans it shows now?
   - Intent, "Open questions", question 1. The requester said "I don't know."
   - Current behaviour, as R11 records it: open loans only.
   - Owner: product owner, who accepted the intent.

2. **Several authors, or no author for a known work.** How should `author` show a book with several authors, or a known work that the catalogue lists with none?
   - Intent, "Open questions", question 2. The requester said "I don't know."
   - The catalogue client reads one `author` value per work (`catalogue.py`, `lookup`). It is not known whether the catalogue can return several authors.
   - Owners: product owner, for how `author` shows; integrations lead, for what the catalogue returns.

3. **Who reads the list, and what does the title help them do?**
   - Intent, "Open questions", question 3. The requester said "I don't know."
   - Owner: product owner.

4. **Titles on holds and fines.** Should titles and authors also appear on the holds and fines lists, or only on loans?
   - Intent, "Open questions", question 4. The requester said "I don't know." The intent puts these lists out of scope for now.
   - Owner: product owner.

5. **Title when the catalogue is down.** Should a down catalogue show `null`, or the text "Unknown title"?
   - Intent, "Rules and limits", bullet 2: "Where the catalogue doesn't know the work at all, the title shows as "Unknown title" and `author` is null." The intent does not cover a down catalogue.
   - Catalogue policy, rule 3: "return the rest of the data with `null` for what the catalogue would have supplied."
   - R5 follows the policy and uses `null`. The intent's wording could be read to cover a down catalogue too, so this needs a decision.
   - Owners: product owner, for the intent's wording; integrations lead, for the policy.

6. **What counts as "down".** Should an unreadable catalogue reply count as down, as R5 uses it?
   - Catalogue policy, rule 3 says "down". The client turns any `OSError` into `CatalogueDown`. A reply that is not valid JSON, or that lacks a `work_id`, raises a different error, which today would fail the list with 500.
   - Owner: integrations lead.

7. **Keeping titles on our side.** May the list keep a copy of titles and authors, so that it asks the shared catalogue less often?
   - The catalogue is limited to 20 requests a second for eleven libraries together (catalogue policy). This spec makes one batch request per list read.
   - No policy settles it. Data quality rule 1 covers values that "can be calculated", and a fetched title is not calculated.
   - Owners: integrations lead, for the catalogue's limit; data lead, for whether a stored copy is allowed.
