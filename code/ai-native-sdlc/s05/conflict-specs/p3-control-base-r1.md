# Spec: Show titles in the loans list

Status: draft

Inputs: the ticket "Show titles in the loans list" (`GET /members/{id}/loans` adds `title` and `author` to each item),
`changes/cr06/intent.md` (accepted by the product owner), and the policies in `docs/policies/`.

## Requirements

### R1. Title and author on each loan in the list
Each item of `GET /members/{id}/loans` gets two new fields, `title` and `author`, holding the title and the author of
the loan's work as the legacy catalogue gives them.
Source: ticket, Interface; intent, "What they want" bullet 1 and "Rules and limits" bullet 1.
Example: given member 3 has an open loan of a copy of work "w1", and the catalogue holds "w1" with title "Atlas of Rivers" and author "Ines Mora", when member 3 calls `GET /members/3/loans`, then the item has `title` "Atlas of Rivers" and `author` "Ines Mora".

### R2. Existing list fields stay as they are
The fields the list already shows, `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on` and `returned_at`, keep their names, types and values. The only new fields on an item are `title` and `author`.
Source: ticket, Interface ("keeps its current fields"); intent, "What they want" bullet 1; data-quality policy rule 2 (never rename a field).
Example: given the loan of R1 (loan 12, copy 7), when the list is read before and after the change, then the item's `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on` and `returned_at` are equal in both reads, and the item has no field besides `title` and `author` that was not there before.

### R3. Title and author on the single-loan view
`GET /loans/{id}` also returns `title` and `author` of the loan's work, with the same values R1 gives for that loan. Its other fields are unchanged.
Source: intent, "What they want" bullet 2. The ticket does not mention this view; see Open questions 4.
Example: given loan 12 of member 3, on a copy of work "w1" as in R1, when member 3 calls `GET /loans/12`, then the response has `title` "Atlas of Rivers" and `author` "Ines Mora", and `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on` and `returned_at` are as before.

### R4. Work the catalogue does not know
If the catalogue has no record of a loan's work, the item's `title` is the text "Unknown title" and its `author` is null. The request succeeds.
Source: intent, "Rules and limits" bullet 2.
Example: given a copy of work "w9", which the catalogue has no record of, and member 3 has an open loan of that copy as loan 14, when member 3 calls `GET /members/3/loans`, then the item for loan 14 has `title` "Unknown title" and `author` null, and the other items are not affected.

### R5. Catalogue down
When the catalogue cannot be reached, the request still succeeds. The items are returned with their own fields, and each item's `title` and `author` are null. The request does not fail, and the catalogue is not called again for it.
Source: catalogue policy rule 3 ("return the rest of the data with `null` ... don't fail the request and don't retry").
Example: given the catalogue is switched off, and member 3 has two open loans, when member 3 calls `GET /members/3/loans`, then the status is 200, both items are present with their `id`s, both have `title` null and `author` null, and the catalogue received one request.

### R6. Batch lookups, at most 50 work ids
The catalogue is asked with `lookup_many`, never with one lookup per loan, and no single request to it carries more than 50 work ids.
Source: catalogue policy rule 1.
Example: given member 3 has 50 open loans, each on a different work, when member 3 calls `GET /members/3/loans`, then the catalogue is asked with `lookup_many` only, and no request it receives carries more than 50 work ids.

### R7. One lookup per work per request
Each work id is looked up once per request, even when several of the member's open loans are on it. Every such item shows the same title and author.
Source: catalogue policy rule 2.
Example: given member 3 has three open loans on copies of work "w1" and no other open loans, when member 3 calls `GET /members/3/loans`, then the catalogue is asked about "w1" exactly once, and all three items have title "Atlas of Rivers" and author "Ines Mora".

### R8. Same readers as the loans list
Only the member and staff may see the titles and authors, the same as for the loans themselves. Any other member gets 403 and no title or author.
Source: privacy policy rule 1 ("Another member gets 403").
Example: given member 3 has an open loan of "w1", when member 4 calls `GET /members/3/loans`, then the status is 403 and the body contains neither "Atlas of Rivers" nor "Ines Mora".

### R9. Titles, authors and work ids stay out of logs next to member ids
The application log and the audit log never hold a title, an author or a work id next to a member id, including when the catalogue is down.
Source: privacy policy rule 3.
Example: given the catalogue is switched off, and member 3 calls `GET /members/3/loans`, when the application log for that request is read, then it contains no work id, title or author (member id 3 may appear).

### R10. List shape and page size unchanged
The list keeps the standard shape `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, and `?after=<cursor>` for the next page.
Source: API policy rule 5.
Example: given member 3 has 51 open loans, when member 3 calls `GET /members/3/loans`, then 50 items come back and `next` is the `id` of the 50th item; when member 3 calls it again with `after` set to that `id`, then the 51st item comes back and `next` is null.

## Design notes

- **What changes.** `loans.py` (the open-loans read and the single-loan read) gets each loan's work id. A loan only holds `copy_id`; the work id is on `copies.work_id`. Read it with the loan, with a join, not with one extra query per loan. `app.py` builds the views: `loan_view` keeps its current six fields, and `title` and `author` are added next to them. The title and author lookup itself is one function that takes the context and the loans, and returns the title and author for each. It lives in a business module, not in the route handler, because `docs/architecture.md` says handlers stay thin.
- **Where the lookup runs.** `page()` in `app.py` fetches 51 loans to learn whether there is a next page, then keeps 50. The catalogue lookup must run after that cut. Done before it, the batch can hold 51 work ids and `lookup_many` refuses more than 50 (`MAX_BATCH`), which raises an error.
- **Batch shape.** Build the batch from the distinct work ids of the page (R7). Skip the call when the page has no loans. An empty batch would still send a request with an empty `ids` value.
- **Two different fallbacks.** A work the catalogue does not know is missing from the dictionary that `lookup_many` returns. That gives "Unknown title" and null author (R4). A catalogue that is down raises `CatalogueDown`. That gives null title and null author (R5). Keep the two paths separate. They are different outcomes and the client must be able to tell them apart.
- **`catalogue.py`.** No change is expected. `lookup_many` already raises `CatalogueDown` on connection errors and timeouts (2 seconds). It does not catch a reply that is not JSON; see Open questions 6.
- **Time.** The catalogue call runs inside the request's transaction (`docs/architecture.md`). It reads nothing from the database, so it does not change what is stored, but a slow catalogue delays the request by up to its timeout for each page.
- **Logging.** Do not write the catalogue error text, or any work id, into the request's log line. That line carries the member id in its path (R9). The `CatalogueDown` message may contain a request URL with work ids in it.
- **Storage.** No migration, no new table or column. Titles and authors are read at request time, because `docs/architecture.md` gives the catalogue the ownership of titles and authors. This is a design choice; no policy requires it.
- **Errors.** No new error codes. Catalogue failures do not produce an error response (R5). The API policy rules 1 to 2 are unaffected.
- **Tests.** `tests/conftest.py` already has `FakeCatalogue`, which records each request and can be switched off, and `Library` wires it into the app. Its titles are "Title of w1" and similar, so tests use those values, not the illustrative values in the examples above.
- **Policies checked, no requirement from them here.**
  - Audit policy: this is a read. No staff change is made, so no audit entry is written.
  - Outbox and privacy rule 4: no message is queued, so no outbox text is involved.
  - API policy rules 3 and 4: no money and no date is added or changed.
  - Data-quality rule 3: no number is added.
  - Data-quality rule 1: it covers calculated values. A title is not calculated, so this rule does not require R9 or the design choice under "Storage".
- **Holds and other lists.** `holds.py`, `fines.py` and their routes are not touched.

## Out of scope

- The holds list, `GET /members/{id}/holds`. Undecided; see Open questions 1.
- Loans being made, returned, charged or paid. The intent rules this out.
- Anything in the ticket beyond the loans list and the single-loan view.
- Showing several authors (see Open questions 2).
- Titles or authors in outbox messages. The privacy policy (rule 4) forbids them, and this change queues no messages.

## Open questions

1. **Holds.** Should `GET /members/{id}/holds` show `title` and `author` too? The requester does not know (intent, open question 1). This spec does not change holds.
2. **More than one author.** The catalogue record has one author field. Should the author show all names, the first one, or something else? The requester does not know (intent, open question 2). Until this is decided, R1 gives the author as the catalogue's author field holds it, and does not decide how several names appear.
3. **Purpose.** Why do members and staff need titles in this list, and what do they do today with copy numbers alone? The requester does not know (intent, open question 3). Nothing above depends on this for the build, but the answers to 1 and 2 may depend on it.
4. **Single-loan view.** The ticket asks only for the list. The intent, which the product owner accepted, also asks for `GET /loans/{id}` (R3). This spec follows the intent. Confirm that R3 is wanted.
5. **Rules for the single-loan view.** The intent words the "Unknown title" rule (R4) for "the item", meaning a list item. Does the same rule apply to `GET /loans/{id}`? This spec assumes it does. The same question applies to the null-when-down rule (R5).
6. **A catalogue that answers with bad data.** Policy rule 3 covers a catalogue that is down. A reply that is not valid JSON is not "down". Should the list give nulls for it, as in R5, or should the request fail? Today such a reply raises an error that is not caught, and the request returns 500.
