# Spec: Show borrowing history

Status: draft

Ticket: "Show borrowing history". Members can see what they borrowed in the past. Interface:
`GET /members/{id}/history` returns a list of past loans, each with its `title` and `author`.
Intent: `changes/cr05/intent.md` (accepted by the product owner).

## Requirements
### R1. Past loans of a member
`GET /members/{id}/history` returns the past loans of member `{id}`, one entry per loan.
Source: ticket, Interface; intent, What they want, bullet 1
Example: given member 3 has one loan, returned on 2026-12-10, and no other loans, when member 3 calls `GET /members/3/history`, then the reply is 200 and contains exactly one entry for that loan.

### R2. Only returned loans
A loan that is still out does not appear in the history; only loans with a return date do.
Source: intent, Rules and limits, bullet 1
Example: given member 3 has loan A, returned on 2026-12-10, and loan B, still out, when member 3 calls `GET /members/3/history`, then only loan A appears.

### R3. Returned in the last 365 days
A returned loan appears only if it was returned within the 365 days counted back from today; older loans do not appear.
Source: intent, Rules and limits, bullet 2
Example: given today is 2026-12-19, loan A was returned on 2026-09-10 and loan B was returned on 2025-11-14, when member 3 calls `GET /members/3/history`, then only loan A appears.

### R4. No other loan is hidden
Apart from R2 and R3, no returned loan is left out, including a loan whose copy has since been reported missing.
Source: intent, Rules and limits, bullet 3 (the requester knows of no other exclusions)
Example: given loan A was returned on 2026-12-10 and its copy now has status `missing`, when member 3 calls `GET /members/3/history`, then loan A appears.

### R5. Staff see the same list
Staff get the same entries, under the same 365-day limit, as the member does.
Source: intent, Rules and limits, bullet 'Staff see the same list'
Example: given member 3 has loan A, returned on 2026-12-10, when staff member `s1` calls `GET /members/3/history`, then the reply has the same single entry for loan A that member 3 gets.

### R6. Newest return first
Entries are ordered by return date, most recently returned first.
Source: intent, Rules and limits, bullet 'The list is newest first'
Example: given loan A was returned on 2026-12-01 and loan B on 2026-12-10, when member 3 calls `GET /members/3/history`, then loan B is listed before loan A.

### R7. Each entry has a title and an author
Each entry shows the title and the author of the item borrowed, as the catalogue gives them.
Source: ticket, Interface; intent, Rules and limits, bullet 'Each entry has a title and an author'
Example: given loan A is for work `w1`, and the catalogue gives `w1` the title "Dune" and the author "Frank Herbert", when member 3 calls `GET /members/3/history`, then loan A's entry has title "Dune" and author "Frank Herbert".

### R8. Catalogue down: keep the entry with nulls
When the catalogue cannot be reached, the request still succeeds, each entry is still returned, and its title and author are `null`; the catalogue is not retried.
Source: docs/policies/catalogue.md, rule 3
Example: given the catalogue cannot be reached and member 3 has loan A, returned on 2026-12-10, when member 3 calls `GET /members/3/history`, then the reply is 200, loan A is listed, and its title and author are `null`.

### R9. Titles are looked up in batches, never one at a time
Titles and authors are fetched with `lookup_many`, at most 50 work ids per request; `lookup` is not called in a loop.
Source: docs/policies/catalogue.md, rule 1
Example: given member 3 has 51 returned loans, each for a different work, when member 3 calls `GET /members/3/history`, then the catalogue is asked in two calls, one with 50 work ids and one with 1, and not 51 times.

### R10. Each work id is looked up once per request
A work id that appears on several loans is looked up once in the request, not once per loan.
Source: docs/policies/catalogue.md, rule 2
Example: given member 3 has loan A and loan B for work `w1`, and loan C for work `w2`, when member 3 calls `GET /members/3/history`, then the catalogue is asked for `w1` and `w2` once each, in a single call.

### R11. Only the member and staff can read a history
A member can read only their own history; another member who asks gets 403. Staff can read any member's history.
Source: docs/policies/privacy.md, rule 1; docs/policies/api.md, rule 2
Example: given members 3 and 4 exist, when member 4 calls `GET /members/3/history`, then the reply is 403.

### R12. Unknown member is a 404
A request for the history of a member who does not exist gets 404.
Source: docs/policies/api.md, rule 2
Example: given no member with id 99 exists, when staff member `s1` calls `GET /members/99/history`, then the reply is 404.

### R13. Errors use the standard body
An error from this endpoint has the body `{"error": {"code": ..., "message": ...}}`, built by raising the standard error type.
Source: docs/policies/api.md, rule 1
Example: given member 4 calls `GET /members/3/history` as in R11, when the reply comes back, then its body has `error.code` set to "forbidden" and a `message`.

### R14. A refused request writes no audit entry
When a history request is refused, the audit log gets no new entry.
Source: docs/policies/audit.md, rule 4
Example: given member 4 calls `GET /members/3/history` and is refused as in R11, when the request ends, then the audit log has no new row.

### R15. No title, author or work id beside a member id in logs
The application log and the audit log never hold a title, an author or a work id on the same line as a member id.
Source: docs/policies/privacy.md, rule 3
Example: given member 3's history includes the title "Dune" for work `w1`, when member 3 calls `GET /members/3/history`, then no log line contains "Dune", "Frank Herbert" or "w1" together with member id 3, and the audit log has no row with those values.

### R16. No member name, email or card number in the log
The application log never gets a member's name, email or card number. Member ids are allowed.
Source: docs/policies/privacy.md, rule 2
Example: given member 3 is named "Asha Rao", when member 3 calls `GET /members/3/history`, then the application log contains neither "Asha Rao", nor member 3's email, nor member 3's card number.

## Design notes
- **Route.** Add `GET /members/{id}/history` in the route table in `lendline/app.py`, next to `GET /members/{id}/loans`. The handler stays thin, like `member_loans`: check the caller with `require_self_or_staff`, check the member exists with `members.get` (gives the 404 in R12), then call one business function and return its result. The order of the two checks matches `member_loans`, so a non-member caller gets 403 before any lookup.
- **Business rule in `lendline/loans.py`.** The window, the returned-only filter, the ordering and the title/author fill-in are business rules, so they live in a function in `loans.py` (for example `history(ctx, member_id)`). `app.py` never imports the catalogue directly.
- **Query.** Select loans of the member where `returned_at` is set and within the window, ordered by `returned_at` descending. Compare `returned_at` against a cut-off stamp, not `date(returned_at)`, so the existing index `loans_by_member(member_id, returned_at)` can be used. `returned_at` is stored as `YYYY-MM-DDTHH:MM:SSZ`, which sorts as text.
- **Today and the window.** Take today from `ctx.clock.today()`, because `clock.py` is the only place that reads the time (architecture). The 365-day figure is a constant; the intent does not say the library may change it, so it does not go in `config.py`. The exact edge is open (see Open questions).
- **Catalogue.** Collect the distinct work ids of the entries and call `ctx.catalogue.lookup_many` in batches of at most `catalogue.MAX_BATCH` (50). Catch `CatalogueDown` per batch and fill that batch's entries with `null` (R8). `lookup_many` leaves unknown ids out of its result; how those entries are handled is open (see Open questions), so the code must not decide it by accident.
- **Entry shape.** Build each entry with a view function like `loan_view` in `app.py`, with `title` and `author` as strings or `null`. Declaring them nullable from the first release fits the mobile rule that a field keeps its type once shipped, and R8. Adding fields later is safe under the mobile rule (rule 1), but the first release's fields are open (see Open questions).
- **Data.** No schema change and no migration. `loans.returned_at` and `copies.status` already exist, and `loans` already has the member/returned index. The catalogue is only read, never written.
- **Logging and audit.** The change adds no log lines and no audit rows (R14, R15, R16). The existing exception log in `app.py` records only the method and the path, which holds a member id but no title, author or work id; it must stay that way. No outbox message is sent, so privacy rule 4 does not apply.
- **Tests.** The existing `tests/conftest.py` has a fake catalogue with `lookup` and `lookup_many`; the batch and once-per-id rules (R9, R10) and the catalogue-down case (R8) need that fake to count calls and to fail on demand.

## Out of scope
- Showing current loans, holds or fines. The ticket asks only for past loans.
- Any change to how loans are made or returned, including `loans.borrow` and `loans.give_back`.
- Any change to the legacy catalogue, to its client beyond calling it as it is, or to the database schema.
- Changes to the mobile app.
- Messages to members through the outbox.

## Open questions
1. **Fields per entry.** Besides title and author, should an entry show the date borrowed or the date returned, or the loan id? The requester does not know yet. If dates are added, they follow API rule 4 (`YYYY-MM-DD`). The loan id matters for the cursor in question 5. (Intent, open question 1.)
2. **The 365-day edge.** Does a loan returned exactly 365 days ago appear? (Intent, open question 2.)
3. **Titles the catalogue does not know.** When the catalogue is up but has no record for the item, keep the entry with `null` fields or leave the entry out? The catalogue-down case is decided by R8. (Intent, open question 3.)
4. **Envelope.** The ticket says the endpoint "returns a list". API rule 5 says every list returns `{"items": [...], "next": ...}`. Which shape does this endpoint return?
5. **Paging against whole lists.** API rule 5 pages lists at 50 items with `?after=<cursor>`. Mobile rule 2 says a list members see in the app comes back whole, in one answer. A member could have more than 50 returns in 365 days, so the two rules conflict for this list. Which rule wins, and does the app show this list? The platform lead and the mobile app lead need to decide. If paged, the cursor needs a stable key (see question 1 and question 6).
6. **Ties in return time.** Return times are stored to the second, so two loans can share a return time. The order of tied entries is not stated. Is a secondary key needed (for example loan id, newest first)?
7. **Timezone of "today".** The intent says "today" without a zone. The design uses `clock.today()`, which is the UTC date. Is UTC the right zone for the 365-day window?
8. **Audit of reads.** The audit policy requires an entry for changes only, so it does not require one for staff reading a history. Should a staff read of a member's history be recorded? The head of lending owns that policy (audit policy, owner).
9. **Empty history.** The intent does not say what a member with no returned loans gets. Is it an empty list?
