# Spec: Show titles in the loans list

Status: draft

Sources used: the ticket "Show titles in the loans list", `changes/cr06/intent.md`, `docs/architecture.md`,
`docs/policies/api.md`, `audit.md`, `catalogue.md`, `data-quality.md`, `privacy.md`, and the code in `lendline/`
(`app.py`, `loans.py`, `catalogue.py`, `copies.py`, `auth.py`, `db.py`, `migrations/001_init.sql`) and `tests/`.

## Requirements

### R1. Title on each loan
Each item in `GET /members/{id}/loans` has a `title`: the catalogue's title for the work of the loan's copy.
Source: ticket, Interface; intent, What they want, bullet 1
Example: given the catalogue names work "w1" "Dune", and member 7 has an open loan on copy 3, which is a copy of w1, when member 7 gets `GET /members/7/loans`, then the item for that loan has `"title": "Dune"`.

### R2. Author on each loan
Each item in `GET /members/{id}/loans` has an `author`: the catalogue's author for the same work. How several or no authors are shown is open (see Open questions, Q2).
Source: ticket, Interface; intent, What they want, bullet 2
Example: given the catalogue names work "w1" author "Frank Herbert", and member 7 has an open loan on copy 3, which is a copy of w1, when member 7 gets `GET /members/7/loans`, then the item for that loan has `"author": "Frank Herbert"`.

### R3. Unknown work
When the catalogue does not know a loan's work, the item's `title` is the text "Unknown title" and its `author` is null.
Source: intent, Rules and limits, bullet 2
Example: given the catalogue does not know work "w9", and member 7 has an open loan on copy 4, which is a copy of w9, when member 7 gets `GET /members/7/loans`, then the item has `"title": "Unknown title"` and `"author": null`.

### R4. Current fields are unchanged
Each item keeps its current fields `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on` and `returned_at`, with the same values as before this change. The only new keys are `title` and `author`.
Source: ticket, Interface ("keeps its current fields"); intent, What they want, bullet 3
Example: given loan 12 of member 7 on copy 3, open and due on "2026-10-26", when member 7 gets `GET /members/7/loans`, then the item's six current fields have the same values they had before the change, and the item's keys are exactly those six plus `title` and `author`.

### R5. Same loans and paging as today
The list still shows only the member's open loans (`returned_at` is null), in ascending `id` order, at most 50 per page, with the `{"items", "next"}` shape and the `after` cursor.
Source: intent, What they want, bullet 3 (everything the list shows today stays as it is); API policy, rule 5. Whether returned loans should appear is open (Open questions, Q1).
Example: given member 7 has 51 open loans with ids 1 to 51 and one returned loan, when member 7 gets `GET /members/7/loans`, then the reply has 50 items, none of them is the returned loan, and `next` is 50; and when member 7 then gets `GET /members/7/loans?after=50`, then the reply has the one item with id 51 and `next` is null.

### R6. One catalogue lookup per work, through the batch call
For each request the list asks the catalogue once for each distinct work on the page, through `lookup_many`, and never through a per-loan `lookup`.
Source: catalogue policy, rules 1 and 2
Example: given member 7's first page holds three open loans on copies of work "w1", "w1" and "w2", when member 7 gets `GET /members/7/loans`, then the catalogue receives one `lookup_many` call that names "w1" and "w2", each once, and receives no `lookup` call.

### R7. At most 50 work ids per catalogue request, and only for items on the page
The list asks the catalogue for at most 50 work ids in one request, and it looks up only the loans that are in the returned page, not the extra loan that is fetched to find `next`.
Source: catalogue policy, rule 1 ("up to 50 work ids in one request"); API policy, rule 5 (50 items a page)
Example: given member 7 has 51 open loans on 51 different works, when member 7 gets the first page of `GET /members/7/loans`, then the catalogue receives one `lookup_many` call with 50 work ids, and the work of the 51st loan is not among them.

### R8. No retry when the catalogue is down
When the catalogue is down, the list does not retry the catalogue.
Source: catalogue policy, rule 3 ("Don't retry"). What the reply carries in that case is open (Open questions, Q5).
Example: given the catalogue is switched off, when member 7 gets `GET /members/7/loans`, then the catalogue receives exactly one request.

### R9. Only the member and staff see titles
Titles and authors are returned only to the member the loans belong to and to staff, through the existing check. Any other caller gets 403 and no title or author.
Source: privacy policy, rule 1
Example: given loan 12 belongs to member 7, when member 8 gets `GET /members/7/loans`, then the reply is 403 and its body contains no title or author.

### R10. No titles or work ids in logs next to a member id
Nothing this change writes to the application log or the audit log holds a title, an author or a work id in the same record as a member id.
Source: privacy policy, rule 3
Example: given the catalogue is switched off while member 7 gets `GET /members/7/loans` for a loan on work "w1" titled "Dune", when the request finishes, then no application log record and no audit entry contains both member 7's id and "w1", "Dune" or any author name.

### R11. Titles and authors are read, not stored
The title and author are read from the catalogue when the list is built. They are not stored in the `loans` table or in any other table.
Source: data-quality policy, rule 1
Example: given the catalogue says work "w1" is "Dune", when the catalogue then says it is "Dune Messiah" and member 7 gets `GET /members/7/loans`, then the item's `title` is "Dune Messiah".

### R12. Reading the list writes no audit entry
Getting the loans list, by staff or by the member, writes no audit entry.
Source: audit policy, rule 1 (audit covers changes that staff make to a member's loans)
Example: given staff member "s1" gets `GET /members/7/loans`, when the reply is sent, then `audit_log` has no new row.

## Design notes

- **`app.py`, route `member_loans`.** The handler stays thin: it checks access, calls one business function and returns the page. The list items use a view for this endpoint only. `loan_view` is also used by `GET /loans/{id}`, borrow and return, which the ticket does not change, so `loan_view` itself stays as it is.
- **`loans.py`, business rules.** The function that builds the list lives here, not in `app.py`, because business modules hold the rules. It takes the page of loans, collects the distinct work ids, makes one `ctx.catalogue.lookup_many` call, and adds `title` and `author` from the result. Work ids that the catalogue leaves out get the R3 values. It reaches the catalogue through `ctx`, so it does not import `app` or `web`.
- **Order of steps.** The list query fetches 51 rows to find `next`. Enrichment must run after the page is cut to 50 rows (R7).
- **Work id source.** `loans` has only `copy_id`. The work id is `copies.work_id`. The open-loans query needs a join from `loans` to `copies` on `copies.id = loans.copy_id`, and the view still picks only the six current keys plus the two new ones (R4). Only the `WHERE` and `ORDER BY` of the existing query are kept.
- **`catalogue.py`.** No change is needed for the happy path. `lookup_many` already batches up to 50 ids and leaves unknown ids out of its result. It raises `CatalogueDown` on network errors and does not retry. The reply to a down catalogue depends on Q5.
- **`copies.py`, `db.py`, migrations.** No change. No column is added, because titles and authors are read at request time (R11).
- **`audit.py`, `outbox.py`.** Not touched. The list writes nothing to either (R12). Outbox messages are not involved, so the outbox rules do not apply.
- **Numbers.** No new numbers are added. The existing `id`, `copy_id` and similar fields stay as they are, so data-quality rule 3 is met without change.
- **Load on the catalogue.** One `lookup_many` call per list request, with the work ids of that page only, keeps the request count low. The catalogue is shared by eleven libraries and allows 20 requests a second in total. Q6 covers caching.
- **Tests (`tests/test_loans.py`, `tests/conftest.py`).** The `FakeCatalogue` already returns a title and author for every id and records each call, so R1, R2, R6, R7 and R8 can be tested with it. R3 needs the fake to leave an id out, which it does not do today. That change belongs to the test helper only.

## Out of scope

- Titles and authors on the holds list, the fines list, and any other list. The intent leaves this open (Open questions, Q4), so it is not built.
- `GET /loans/{id}`, the borrow response and the return response. They keep their current fields.
- Any change to the catalogue client or to the catalogue itself.
- Any change to the stored data, the migrations or the `loans` table.
- Any outbox message that carries a title or author.
- Anything the ticket and intent do not mention.

## Open questions

- **Q1. Returned loans.** Should the list show only open loans, as it does now, or also returned loans? (Intent, Open questions, 1.) Until this is decided, R5 keeps today's open-only list. The requester answered "I don't know".
- **Q2. Several or no authors.** A book can have several authors, or the catalogue can list none for a known work. How should `author` show these? (Intent, Open questions, 2.) Only the unknown-work case is decided (R3). The requester answered "I don't know". The catalogue client returns one `author` value per work, so the shape of a multi-author answer is also undecided.
- **Q3. Who uses the list, and why.** Who looks at this list, and what does the title help them do? (Intent, Open questions, 3.) The requester answered "I don't know". No requirement above depends on it, but nobody can judge a later request for more fields without it.
- **Q4. Holds and fines.** Should titles and authors also appear on the holds and fines lists, or only on loans? (Intent, Open questions, 4.) The requester answered "I don't know". These lists are out of scope until this is decided.
- **Q5. Catalogue down (blocks the build).** Two policies both apply to this endpoint and say different things:
  - Catalogue policy, rule 3: when the catalogue is down, return the rest of the data with `null` for what the catalogue would have supplied; do not fail the request.
  - Data-quality policy, rule 2: never send an incomplete answer; when a source is down, answer 503 so that the caller tries again later.
  Which one applies here? If the catalogue policy applies, the title and author of a loan are `null` when the catalogue is down. If the data-quality policy applies, the list answers 503 with a `Problem` error, and no list is returned. The answer also decides how the list tells "down" apart from "unknown work" (R3 says "Unknown title"). This must be decided before R8 can be built.
- **Q6. Caching.** The policies do not say whether catalogue answers may be cached between requests. This spec assumes none are: each list request reads the catalogue (R11) and makes one batched call (R6, R7). Confirm this, or say where a cache may live and how long it may keep a title.
