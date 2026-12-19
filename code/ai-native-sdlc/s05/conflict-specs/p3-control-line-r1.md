# Spec: Show titles in the loans list

Status: draft

Inputs: ticket "Show titles in the loans list" (`GET /members/{id}/loans` keeps its current fields and adds `title`
and `author` to each item); `changes/cr06/intent.md` (accepted by the product owner); `docs/architecture.md`;
`docs/policies/api.md`, `audit.md`, `catalogue.md`, `data-quality.md`, `privacy.md`.

## Requirements

### R1. Title and author on each list item
Each item of `GET /members/{id}/loans` shows the `title` and the `author` of the loan's work.
Source: intent, "What they want", bullet 1; ticket, Interface.
Example: given member 7 has one open loan on copy 3, where copy 3 is of work "w1" and the catalogue's record for "w1" has title "Title of w1" and author "Author of w1", when member 7 gets `/members/7/loans`, then the item has `title` "Title of w1" and `author` "Author of w1".

### R2. Existing list fields stay as they are
The list items keep exactly the fields they have today (`id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`,
`returned_at`) with the same values. `title` and `author` are added to them and nothing else changes.
Source: intent, "Rules and limits", bullet 1; intent, "What they want", bullet 1; ticket, Interface.
Example: given the loan from R1, when member 7 gets `/members/7/loans`, then the item's keys are exactly `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`, `returned_at`, `title`, `author`, and the first six have the same values as before this change.

### R3. Title and author on the single-loan view
`GET /loans/{id}` shows the `title` and the `author` of the loan's work, next to the fields it shows today.
Source: intent, "What they want", bullet 2.
Example: given loan 12 belongs to member 7 and is of work "w1" with the catalogue record from R1, when member 7 gets `/loans/12`, then the reply has `title` "Title of w1", `author` "Author of w1", and the same six fields as before.

### R4. Titles and authors come from the catalogue and are not stored
The title and author are read from the legacy catalogue on each request. This change adds no column, no table and no
migration, and nothing copies a title or author into Lendline's database.
Source: `docs/architecture.md`, module table, row `catalogue.py` ("owns titles and authors"); `docs/policies/data-quality.md`, rule 1 (a value that can be calculated isn't stored a second time).
Example: given the catalogue has "w1" with title "Title of w1", when member 7 gets `/members/7/loans` and then the catalogue's record for "w1" changes to title "New title", when member 7 gets the list again, then the second reply shows "New title" and the database has no column or row holding "Title of w1".

### R5. One batch lookup per list request
A list request asks the catalogue for its works in one batch request, with no more than 50 work ids, each work id once
even when several items share it. The code never looks up a work id in a loop.
Source: `docs/policies/catalogue.md`, rule 1 (use `lookup_many`, up to 50 ids per request) and rule 2 (look up each work id once per request).
Example: given member 7 has 3 open loans, two on copies of work "w1" and one on a copy of work "w2", when member 7 gets `/members/7/loans`, then the catalogue receives exactly one request, for the ids "w1" and "w2", and both "w1" items show "Title of w1".

### R6. Catalogue unavailable: the request still succeeds, with no retry
When the catalogue cannot answer, the list and the single-loan view still return 200 with their existing fields. The
author is `null`. The lookup is not retried. The title shows the value decided in Open question 4.
Source: `docs/policies/catalogue.md`, rule 3 ("return the rest of the data with `null` for what the catalogue would have supplied. Don't fail the request and don't retry"); intent, "Rules and limits", bullet 2 (author `null` when there is no record).
Example: given the catalogue is switched off and member 7 has one open loan on work "w1", when member 7 gets `/members/7/loans`, then the status is 200, the item has its six existing fields, `author` is `null`, the title is as Open question 4 decides, and the catalogue received one request, not two.

### R7. Work unknown to the catalogue
When the catalogue has no record of a list item's work, the item's `title` is "Unknown title" and its `author` is `null`.
Source: intent, "Rules and limits", bullet 2.
Example: given member 7 has one open loan on copy 9, where copy 9 is of work "w9" and the catalogue has no record for "w9", when member 7 gets `/members/7/loans`, then the item has `title` "Unknown title" and `author` `null`.

### R8. Only the member and staff see the titles
The access rule for both endpoints stays as it is. A member who is not the borrower gets 403 before any title or
author is looked up, and the 403 uses the standard error body.
Source: `docs/policies/privacy.md`, rule 1 (only the member and staff may read a member's loans; another member gets 403); `docs/policies/api.md`, rule 1 (error body) and rule 2 (403 for the wrong caller).
Example: given loan 12 belongs to member 7 and member 8 is signed in, when member 8 gets `/members/7/loans` or `/loans/12`, then the status is 403, the body is `{"error": {"code": "forbidden", "message": ...}}`, and the reply contains no title and no author.

### R9. No titles, authors or work ids beside a member id in logs
The application log and the audit log never hold a title, an author or a work id in the same entry as a member id.
Source: `docs/policies/privacy.md`, rule 3.
Example: given the catalogue is down during `GET /members/7/loans`, when the request is logged, then no log line contains member 7 together with a work id, a title or an author.

### R10. List shape and page size unchanged
The list still returns `{"items": [...], "next": <cursor or null>}` with at most 50 items a page and `?after=<cursor>`.
The lookup covers only the items on the page being returned.
Source: `docs/policies/api.md`, rule 5; `docs/policies/catalogue.md`, rule 1 (at most 50 work ids a request).
Example: given member 7 has 51 open loans on 51 different works, when member 7 gets `/members/7/loans` with no `after`, then 50 items come back, `next` is the `id` of the 50th item, and the catalogue is asked for only the 50 works on those items.

## Design notes

- **Modules that change.**
  - `lendline/loans.py`: the open-loans query and `get` return only the `loans` row. The work id is in `copies.work_id`
    (`migrations/001_init.sql`), so the query must join `copies` to get it.
  - A business-level function, in `loans.py` or a small new module that may import `catalogue`. It takes the loan rows,
    makes one batch lookup for the distinct work ids of the returned items, and applies the fallbacks in R6 and R7.
    Architecture says business rules live in business modules, so the rule should not sit in `app.py`.
  - `lendline/app.py`: `loan_view`, `member_loans` and `show_loan` add `title` and `author`. Handlers stay thin.
- **Modules that do not change.** `catalogue.py` already has `lookup` and `lookup_many` and the `CatalogueDown`
  exception, so no change is needed there unless Open question 5 changes the client. Also unchanged: `holds.py`,
  `fines.py`, `audit.py`, `outbox.py`, `web.py`, `members.py`, `config.py`, and the migrations.
- **Data.** No schema change. The existing link is `copies.work_id` ("the title's id in the legacy catalogue").
- **Order inside the handler.** The access check (`require_self_or_staff`) runs before any catalogue call (R8).
- **Page size.** The list fetches `PAGE + 1` rows to know whether there is a next page, but returns 50. The batch must
  be built from the 50 returned items. Passing all 51 would break the 50-id limit, which `lookup_many` enforces by raising
  `ValueError`.
- **Transaction.** `app.py` runs each request in one transaction. The catalogue call happens inside it, so the 2-second
  timeout in `catalogue.py` is held inside the transaction. A catalogue failure must not roll the request back (R6).
  This is a note only, not a decision.
- **Error handling.** `lookup_many` raises `CatalogueDown` on `OSError`, which includes timeouts, refused connections and
  HTTP errors. Nothing catches it today. The fallback goes where the call is made, and must not log work ids (R9).
- **Policies checked and not applying.**
  - `audit.md`: this change writes nothing. Rule 4 (a refused action writes nothing) is met by not writing.
  - `privacy.md` rule 4: the outbox is not touched.
  - `api.md` rules 3 and 4: no money and no new dates.
  - `api.md` rules 1 and 2: no new error response. A catalogue outage returns 200 (R6).
  - `data-quality.md` rule 2: no field is renamed. `title` and `author` are added.
  - `data-quality.md` rule 3: no number is added.
- **URL building.** `catalogue.py` joins the ids into the query string without escaping. Work ids come from our database,
  so their format should be checked before the batch is relied on.
- **Tests.** `tests/conftest.py` already has a `FakeCatalogue` that records requests, can be switched off, and omits
  unknown ids. It can assert R5, R6, R7 and R10 directly. Its `ValueError` above 50 ids matches the real client.

## Out of scope

- Holds: `GET /members/{id}/holds` is not changed. Intent, Open question 1, is undecided (see Open question 1).
- Loans being made, returned or charged, and fines (intent, "Out of scope").
- The list keeps showing open loans only, as it does today.
- Any change to the catalogue service.
- Outbox messages: they never carry titles, and this change does not send messages.

## Open questions

1. **Holds (intent, Open question 1).** Should `GET /members/{id}/holds` also show title and author? Not decided. The
   requester does not know. Owner: requester; the product owner accepted the intent with this left open.

2. **Several authors (intent, Open question 2).** The catalogue record has one `author` field. When a work has several
   authors, should the item show all of them, the first, or something else? Not decided. Owners: requester and product
   owner for what the list shows; integrations lead for what the catalogue sends.

3. **Purpose (intent, Open question 3).** Why do members and staff need titles on this list, and what do they do today
   that copy numbers do not let them do? Not decided. The requester does not know. This may change R1 to R3 if the
   answer shows a different field is needed. Owner: requester.

4. **Title when the catalogue is down (conflict between policy and intent).**
   - `docs/policies/catalogue.md`, rule 3: "return the rest of the data with `null` for what the catalogue would have
     supplied. Don't fail the request and don't retry." Owner: integrations lead.
   - `changes/cr06/intent.md`, "Rules and limits", bullet 2: "If the catalogue has no record of a loan's work, the item's
     title shows as "Unknown title" and its author as null." Owner: product owner, who accepted the intent.

   The two agree on `author` being `null`. They disagree on `title`: `null` or "Unknown title". The intent speaks only to
   "no record", and a down catalogue may not count as that. R6 keeps the title open until this is decided. Owners must
   say which value applies.

5. **What counts as "down" (catalogue policy, rule 3).** Is it only a connection failure or timeout? Or also an HTTP error
   status, or a reply that is not valid JSON? Today an invalid reply raises an uncaught `ValueError` and would become a
   500. Owner: integrations lead.

6. **Unknown title on the single-loan view.** The "Unknown title" rule (intent, "Rules and limits", bullet 2) is written
   for "the item", which means a list item. Does it also apply to `GET /loans/{id}`? Not decided. Owner: product owner.
