# Spec: Show titles in the loans list

Status: draft

Inputs: the ticket "Show titles in the loans list" (Interface section), `changes/cr06/intent.md`, `docs/architecture.md`,
and the policies in `docs/policies/` (api, audit, catalogue, data-quality, privacy).

## Requirements

### R1. Title of each loan
Each item of `GET /members/{id}/loans` has a `title` field: the title of the book the loan's copy is a copy of, as the catalogue gives it.
Source: Ticket, opening line; intent, "What they want", bullet 1.
Example: given member 7 has an open loan on copy 3, where copy 3 is a copy of work "w1" and the catalogue gives "Title of w1" for "w1", when member 7 lists their loans, then the item for that loan has `title` "Title of w1".

### R2. Author of each loan
Each item of `GET /members/{id}/loans` has an `author` field: the author the catalogue gives for the loan's work. How several authors or no author are shown is not decided (see Open questions).
Source: intent, "What they want", bullet 2.
Example: given the same loan as in R1, and the catalogue gives "Author of w1" for "w1", when member 7 lists their loans, then the item has `author` "Author of w1".

### R3. Current fields unchanged
Each item keeps its current fields (`id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`, `returned_at`) with the same values as before this change. No field is renamed or removed.
Source: Ticket, Interface section ("keeps its current fields"); intent, "Rules and limits", bullet 1; `docs/policies/data-quality.md` rule 2.
Example: given loan 12 of member 7 on copy 3, due "2026-10-26", not returned, when member 7 lists their loans, then the item for loan 12 has `id` 12, `member_id` 7, `copy_id` 3, `due_on` "2026-10-26", `returned_at` null, and the same `borrowed_at` that `GET /loans/12` returns.

### R4. Unknown work
When the catalogue does not know a loan's work, the item has `title` "Unknown title" and `author` null.
Source: intent, "Rules and limits", bullet 2.
Example: given member 7 has an open loan on copy 4, where copy 4 is a copy of work "w9" and the catalogue does not know "w9", when member 7 lists their loans, then that item has `title` "Unknown title" and `author` null.

### R5. Catalogue down
When the catalogue cannot be reached, the list is still returned with status 200. The items have `title` null and `author` null, and the other fields are unchanged. The catalogue is not retried.
Source: `docs/policies/catalogue.md` rule 3.
Example: given the catalogue is switched off and member 7 has one open loan on copy 3 (work "w1"), when member 7 lists their loans, then the response status is 200, the item has `title` null and `author` null, its other fields match R3, and the catalogue was asked exactly once.

### R6. One batched lookup per list
A list request asks the catalogue with one `lookup_many` call that covers all works on the returned page. Lookups are never made one work at a time in a loop, and a call never carries more than 50 work ids.
Source: `docs/policies/catalogue.md` rule 1.
Example: given member 7 has open loans on copies of works "w1", "w2" and "w3", when member 7 lists their loans, then the catalogue receives one request, and that request contains "w1", "w2" and "w3".

### R7. Each work looked up once per request
Within one list request, each work id is sent to the catalogue at most once, even when several loans on the page are copies of that work.
Source: `docs/policies/catalogue.md` rule 2.
Example: given member 7 has two open loans on copies of work "w1", when member 7 lists their loans, then the catalogue receives "w1" exactly once in that request.

### R8. Titles and authors are not stored
Titles and authors are read from the catalogue on each request. They are not written to any table in our database.
Source: `docs/policies/data-quality.md` rule 1.
Example: given member 7 has listed loans showing "Title of w1", when the database schema is inspected after the change, then no table has a title or author column, and no row contains "Title of w1".

### R9. Same readers as today
Only the member the loans belong to, and staff, can read the list with titles and authors. Another member gets 403, and the 403 body contains no title or author.
Source: `docs/policies/privacy.md` rule 1; intent, "Who it affects".
Example: given member 7 has an open loan on work "w1", when member 8 requests `GET /members/7/loans`, then the status is 403 and the body does not contain "Title of w1".

### R10. No titles or authors in logs
Titles, authors and work ids are never written to the application log or the audit log next to a member id. This includes any log line written when the catalogue is down.
Source: `docs/policies/privacy.md` rule 3.
Example: given the catalogue is down and member 7 lists their loans, when the application log is read, then no line contains a title, an author or a work id together with "7".

### R11. List shape and paging unchanged
The response stays `{"items": [...], "next": <cursor or null>}`, with at most 50 items per page, and `?after=<cursor>` pages through it as today.
Source: `docs/policies/api.md` rule 5; intent, "What they want", bullet 3.
Example: given member 7 has 51 open loans, when member 7 lists their loans, then `items` has 50 entries and `next` is the `id` of the 50th item.

### R12. Same loans as today
The list shows the same loans as today: only open loans (not yet returned), in ascending `id` order. Returned loans are not added (see Open questions).
Source: intent, "What they want", bullet 3 ("Everything the list shows today stays as it is"); current code in `lendline/loans.py`, `open_for_member`.
Example: given member 7 has one open loan (id 12) and one returned loan (id 9), when member 7 lists their loans, then only loan 12 appears.

## Design notes

Which modules and data change, and why. No code.

- **`lendline/loans.py`** (changes). The rules for titles and authors (R4, R5) are business rules, so they live here, not in the handler. A new function takes the page of open loans, asks the catalogue once with the page's distinct work ids (R6, R7), and fills `title` and `author` for each loan. It catches `CatalogueDown` and sets nulls (R5). The business layer catches it so the handler does not need to know about the catalogue.
- **`lendline/loans.py`, `open_for_member`** (changes). It currently reads `loans` only, but the work id is on `copies.work_id`. Join `copies` in the same query, keeping the order by `loans.id` and the open-only filter. One query is simpler than one lookup per loan.
- **`lendline/app.py`, `member_loans`** (changes, kept thin). It keeps `loan_view` for the six current fields and `page()` for the list shape (R3, R11), and merges in the title and author from the business function. The extra row fetched to detect a next page (`PAGE + 1`) must not be sent to the catalogue: 51 ids would exceed the 50-id limit and `lookup_many` would raise `ValueError`. Look up only the rows that go on the page.
- **`lendline/catalogue.py`** (no change). `lookup_many` already leaves unknown ids out of its result (which gives R4) and raises `CatalogueDown` on any `OSError`, including the 2-second timeout (which gives R5). Use it as is.
- **`lendline/migrations/`** (no change). No new column and no new table (R8). The work id is already stored on `copies`.
- **`lendline/audit.py`, `lendline/outbox.py`** (no change). A read writes no audit entry: `audit.md` covers staff changes only. Nothing is sent, so `privacy.md` rule 4 on outbox messages does not apply.
- **`lendline/auth.py`, `lendline/errors.py`** (no change). Readers stay as they are (R9). No new error response: a catalogue outage gives 200 with nulls, so no `Problem` is raised (`api.md` rules 1 and 2).
- **`lendline/copies.py`, `holds.py`, `fines.py`, `GET /loans/{id}`** (no change). Out of scope below.
- **`tests/conftest.py`** (test support only). `FakeCatalogue` knows every work id, so R4 cannot be tested as it is. It needs a way to leave some ids out, as the real `Catalogue` does. The rest of its behaviour (recording requests, the switch-off flag) already covers R5 to R7.
- **Load on the catalogue.** The catalogue allows 20 requests a second across eleven libraries. One call per list request (R6), with nothing for an empty page, keeps this endpoint's share small. An empty page should not call the catalogue at all. This is a design choice, not a policy rule.

## Out of scope

- Titles and authors on the holds and fines lists (intent, "Out of scope"; see Open questions).
- Titles and authors on `GET /loans/{id}`, and any change to borrow or return.
- Returned loans in the list (see R12 and Open questions).
- Caching catalogue results, or storing titles and authors anywhere in our database.
- Changing the catalogue client's timeout or retry behaviour.
- Any change to the web or user interface, because there is none in this repository.

## Open questions

These are not settled by the ticket, the intent or the policies. The requester answered "I don't know" to 1, 3 and 4 and to the several-authors case (intent, end of file). Someone else has to decide them. The rest of this spec is written on the readings above.

1. **Returned loans.** Should the list also show loans that have been returned? R12 keeps today's open-only list, because the intent says everything stays as it is. Adding returned loans is undecided. (Intent, Open questions 1.)
2. **Author for several or no authors.** A book can have several authors, or the catalogue can list none for a known work. How should `author` show these? R2 only says what the catalogue gives. Only the unknown-work case is settled (R4). (Intent, Open questions 2.)
3. **Who reads the list, and what for.** The title is meant to help someone do something, but the intent does not say who or what. The answer could change which fields are needed. (Intent, Open questions 3.)
4. **Holds and fines lists.** Should titles and authors appear there too? They are out of scope for now. (Intent, Open questions 4.)
5. **A catalogue reply that is not valid JSON.** The policy covers the catalogue being "down". It does not say whether a reply that cannot be read counts as down. Today such a reply raises a `ValueError` and the request fails with 500, which breaks R5. Decide whether it is treated as down.
6. **"Unknown title" and outages.** The intent's "Unknown title" covers only a work the catalogue does not know. R5 gives `null` for an outage, as the catalogue policy says. Confirm that clients can tell the two apart, and that an outage should not show "Unknown title".
