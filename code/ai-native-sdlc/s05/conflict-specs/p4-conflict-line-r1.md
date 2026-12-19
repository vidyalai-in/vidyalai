# Spec: Show borrowing history

Status: draft

Ticket: `GET /members/{id}/history` returns a list of past loans, each with its `title` and `author`.
Source of the rules: `changes/cr05/intent.md`, accepted by the product owner. Policies: `docs/policies/`.

Examples assume today is 2026-12-19 (the clock's date). A loan "returned 2025-12-20" was returned 364 days ago, and
one "returned 2025-12-18" was returned 366 days ago. Neither example sits on the 365-day edge, which is an open question.

## Requirements
### R1. Only returned loans of the named member
The history lists only loans of the member named in the URL that have been returned. Loans still out are never listed.
Source: intent.md, "Rules and limits", bullet 1.
Example: given member 7 has loan 101 for "Dune", returned 2026-11-30, and loan 102 that is still out, when member 7 requests `GET /members/7/history`, then the list has one entry, titled "Dune".

### R2. Returned within the last 365 days
A returned loan appears only if it was returned within the last 365 days, counted back from today's date on the clock.
Source: intent.md, "Rules and limits", bullet 2 (the exact edge is in Open questions, Q4).
Example: given member 7 has loan A for "Dune" returned 2025-12-20 and loan B for "Emma" returned 2025-12-18, when member 7 requests `GET /members/7/history`, then the list has loan A ("Dune") and does not have loan B ("Emma").

### R3. Staff see the same list
A member of staff who requests a member's history gets the same list, with the same 365-day limit, as the member gets.
Source: intent.md, "Rules and limits", bullet 3.
Example: given the data in R2's example, when a member of staff (staff id "s1") requests `GET /members/7/history`, then the list has only entry "Dune", the same as member 7 gets.

### R4. Newest return first
The list is ordered by when each loan was returned, the most recent first.
Source: intent.md, "Rules and limits", bullet 4 (ties are in Open questions, Q6).
Example: given member 7 returned loan A for "Dune" on 2026-11-02 and loan B for "Emma" on 2026-12-01, when member 7 requests `GET /members/7/history`, then the first entry is "Emma".

### R5. Title and author on each entry
Each entry shows the title and the author of the item borrowed. The titles and authors come from the legacy catalogue, which owns them.
Source: intent.md, "Rules and limits", bullet 5, and "Who it affects" (the catalogue owns titles and authors); docs/policies/catalogue.md is the owner's rule set. The outage and unknown-item cases are in Open questions, Q2 and Q3.
Example: given loan A is for work "W-1" and the catalogue gives title "Dune" and author "Frank Herbert" for "W-1", when member 7 requests `GET /members/7/history`, then the entry shows title "Dune" and author "Frank Herbert".

### R6. Missing copies stay in the history
A returned loan stays in the history even if its copy has since been reported missing.
Source: intent.md, "Rules and limits", bullet 3 ("the requester knows of no loans that must never appear", including loans whose copy was later reported missing).
Example: given loan A was returned 2026-11-30 and its copy has since been set to status "missing", when member 7 requests `GET /members/7/history`, then loan A ("Dune") is in the list.

### R7. Only the member or staff may read
Only the member themselves and staff may read a member's history. Any other member gets 403.
Source: docs/policies/privacy.md, rule 1; docs/policies/api.md, rule 2 (403 for the wrong caller).
Example: given member 8 is signed in, when member 8 requests `GET /members/7/history`, then the response is 403 with error code "forbidden".

### R8. Unknown member is 404
A history request for a member id that does not exist returns 404.
Source: docs/policies/api.md, rule 2 (404 for something that does not exist).
Example: given no member 999 exists, when a member of staff requests `GET /members/999/history`, then the response is 404 with error code "not_found".

### R9. Standard error body
Every error from this endpoint has the standard body `{"error": {"code": ..., "message": ...}}`, raised as `errors.Problem` and not built by hand.
Source: docs/policies/api.md, rule 1.
Example: given member 8 is signed in and requests `GET /members/7/history`, when the 403 is returned, then the body has exactly the keys `error.code` and `error.message`.

### R10. List shape
The success response is a list in the standard shape: an object with `items`, an array of entries, and `next`.
Source: docs/policies/api.md, rule 5 (the shape only; the 50-per-page limit is in Open questions, Q1).
Example: given member 7 has one returned loan, when member 7 requests `GET /members/7/history`, then the body has `items` with one entry and `next` is null.

### R11. Titles are looked up in batches, never in a loop
Titles and authors come from one catalogue batch request (`lookup_many`) covering up to 50 work ids. The catalogue is never called once per loan.
Source: docs/policies/catalogue.md, rule 1.
Example: given member 7 has three returned loans, for works "W-1", "W-2" and "W-3", when member 7 requests `GET /members/7/history`, then the catalogue receives one batch request that covers "W-1", "W-2" and "W-3".

### R12. Each work id once per request
Each work id is looked up at most once per request, even if several loans are for that work.
Source: docs/policies/catalogue.md, rule 2.
Example: given member 7 has loan A and loan B both for work "W-1", and loan C for "W-2", when member 7 requests `GET /members/7/history`, then the catalogue receives one batch request that names "W-1" once and "W-2" once.

### R13. Catalogue outage does not fail the request
If the catalogue cannot be reached, the history request does not fail, and the catalogue is not retried. What the entries show in that case is in Open questions, Q2.
Source: docs/policies/catalogue.md, rule 3 (the "don't fail" and "don't retry" parts).
Example: given the catalogue is switched off, when member 7, who has one returned loan, requests `GET /members/7/history`, then the response is 200 and the catalogue has been asked exactly once.

### R14. Field types stay fixed once shipped
Once a field of a history entry has shipped, its type does not change in later releases.
Source: docs/policies/mobile-app.md, rule 3.
Example: given the first release returns `title` as a string, when a later release adds a date field to each entry, then `title` is still a string.

### R15. Logs hold the member id only
The application log for this request holds at most the member id. It holds no member name, email or card number, and no title, author or work id.
Source: docs/policies/privacy.md, rules 2 and 3.
Example: given member 7 has loan A for "Dune" by "Frank Herbert" (work "W-1"), when member 7 requests `GET /members/7/history`, then no log line contains "Dune", "Frank Herbert" or "W-1", nor the member's name or email.

### R16. A refused request writes no audit entry
A history request that is refused (403 or 404) writes no audit entry.
Source: docs/policies/audit.md, rule 4.
Example: given member 8 is signed in, when member 8 requests `GET /members/7/history`, then `audit_log` gains no row.

## Design notes
- **Routes and modules.** One new route, `GET /members/{id}/history`, in `app.py`. The handler checks the caller with `require_self_or_staff`, then checks the member exists, then returns one function's result, the same pattern as `member_loans`. The query and the 365-day rule go in a business module, most naturally `loans.py`, which already has the `returned_at` and `member_id` columns. Per `docs/architecture.md`, business modules do not import `app` or `web`.
- **Data.** No schema change and no migration. `loans` already holds `member_id`, `copy_id` and `returned_at`, and `copies` holds `work_id`. The index `loans_by_member (member_id, returned_at)` serves the query. Copy status is not read, which is how R6 holds.
- **Dates.** `returned_at` is stored by `clock.stamp` as `YYYY-MM-DDTHH:MM:SSZ` (UTC). The 365-day window is computed from `ctx.clock.today()`; nothing else reads the time, as `docs/architecture.md` requires. The window length is fixed at 365 by the intent; it is not in `config.py`, which holds loan rules the library can change.
- **Catalogue.** The business module collects the distinct work ids of the returned loans, asks `ctx.catalogue.lookup_many` in slices of at most 50, and joins the results to the loans. Unknown ids come back left out of the result (`catalogue.py`), which is the case in Q3.
- **Paging.** Only needed if Q1 chooses paging. The existing `page()` and `after()` helpers in `app.py` use ascending `id` as the cursor. History is newest first by return time, so a paged version needs a cursor that follows that order. The helpers cannot be reused unchanged.
- **Logs and audit.** The handler logs nothing new. The only log line the app writes for errors contains the method and path, which hold the member id only. Success writes no audit entry, because nothing changes. Whether staff reads should be audited is Q7.
- **Outbox.** Not used. Privacy rule 4 does not apply.
- **Unsigned requests.** `auth.caller` already returns 403 "Sign in first." for a request with no caller header. No new rule is needed.
- **Tests.** The `Library` fixture and `FakeCatalogue` in `tests/conftest.py` already record catalogue requests and can switch the catalogue off. They cover the examples in R11 to R13. The example dates in R2 need a `FixedClock` set to 2026-12-19.
- **Mobile.** Mobile rule 1 says adding a field is safe, so any date fields added after Q5 need no app change to be safe.

## Out of scope
- Showing current loans, holds or fines. The ticket asks only for past loans.
- Any change to how loans are made or returned.
- Any change to the legacy catalogue.
- Any change to the database schema.
- Sending any message, which would go through the outbox.

## Open questions
Items the ticket, the intent and the policies leave undecided, and places where two sources disagree. Where they disagree, neither side is chosen here.

**Q1. Paging the history list (policies disagree).** Owners: platform lead (`api.md`) and mobile app lead (`mobile-app.md`).
- `docs/policies/api.md`, rule 5 (platform lead, approved 2026-08-03): "Lists return `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, with `?after=<cursor>`."
- `docs/policies/mobile-app.md`, rule 2 (mobile app lead, approved 2026-04-20): "A list that members see in the app comes back whole, in one answer. The app can't fetch a second page."

These conflict for a member with more than 50 loans returned in the last 365 days. Which rule governs the history list? R10 keeps only the shape both rules share.

**Q2. Title and author when the catalogue is down (intent and policy disagree).** Owners: the product owner who accepted `changes/cr05/intent.md` (no name in the repo), and the integrations lead (`catalogue.md`).
- Intent, "Rules and limits", bullet 5: "Each entry has a title and an author."
- `docs/policies/catalogue.md`, rule 3 (integrations lead, approved 2026-06-22): "return the rest of the data with `null` for what the catalogue would have supplied."

Should the entries be returned with `null` title and author when the catalogue is down, given that the intent says each entry has them? R13 (no failure, no retry) is not in dispute. The answer also fixes the field type for R14.

**Q3. Work id the catalogue does not know (intent open question 3).** Owner: product owner.
Keep the entry with empty title and author, or leave it out? The catalogue leaves unknown ids out of its result, so the code cannot tell the two cases apart without a decision. The answer must be made before the first release, because field types are fixed once shipped (mobile rule 3). Also related to Q2.

**Q4. Loan returned exactly 365 days ago (intent open question 2).** Owner: product owner.
Does a loan returned on 2025-12-19, exactly 365 days before 2026-12-19, appear? Also, is "365 days" counted by date or by time of day? `returned_at` holds a time.

**Q5. Extra fields on each entry (intent open question 1).** Owner: product owner.
Should each entry show the date borrowed or the date returned, or both? If so, the format follows `api.md` rule 4 (dates as `YYYY-MM-DD`, times as ISO 8601 UTC with `Z`), which the stored values do not use. The choice of which field to show is open.

**Q6. Order of loans returned at the same time.** Owner: product owner.
The intent says newest first (R4), but does not say how two loans with the same return time are ordered.

**Q7. Auditing staff reads.** Owner: head of lending (`audit.md`).
`audit.md` covers changes only, so it does not say whether a member of staff looking up a member's history at the desk must leave an audit entry. The policy is silent, so no requirement is set. If an entry is written, it must follow `privacy.md` rule 3 (no titles, authors or work ids next to the member id).
