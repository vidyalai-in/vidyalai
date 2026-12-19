# Spec: Show borrowing history

Status: draft

## Requirements
### R1. Endpoint
`GET /members/{id}/history` returns the member's borrowing history as a list. Each entry is one returned loan.
Source: ticket, Interface; intent.md, Problem
Example: given member 7 exists, when member 7 sends `GET /members/7/history` with `x-member-id: 7`, then the response is 200 and its body is a list of entries.

### R2. List shape
The response uses the standard list shape: `items` holds the entries and `next` is the cursor for the next page, or null when there is no next page.
Source: api.md, rule 5
Example: given member 7 has two returned loans, when member 7 reads the history, then the body has an `items` list of two entries and `next` is null.

### R3. Members see their own history
A member can read the history for their own member id.
Source: intent.md, Rules and limits, bullet 1; privacy.md, rule 1
Example: given member 7 has one returned loan, when member 7 reads `GET /members/7/history`, then the response is 200 and lists that loan.

### R4. Other members are refused
A member who asks for another member's history gets 403 and no entries.
Source: privacy.md, rule 1
Example: given members 7 and 8 exist and member 7 has one returned loan, when member 8 reads `GET /members/7/history`, then the response is 403 and the body has no `items`.

### R5. Returned loans only
Only loans that have a return date are listed. A loan that is still out is never listed.
Source: intent.md, Rules and limits, bullet 2
Example: given member 7 has loan 1 returned on 2026-12-19 and loan 2 that is still out, when member 7 reads the history, then only loan 1 is listed.

### R6. Last 365 days
Only loans returned within the last 365 days are listed, counted from today's date by the clock. A loan returned today is listed. A loan returned 366 days ago is not.
Source: intent.md, Rules and limits, bullet 3
Example: given today is 2026-12-19 and member 7 has loans returned on 2026-12-19, on 2025-12-20 and on 2025-12-18, when member 7 reads the history, then the loans returned on 2026-12-19 and 2025-12-20 are listed and the loan returned on 2025-12-18 is not.

### R7. No count limit
Apart from the 365-day window in R6, no limit is placed on the number of loans listed. Every qualifying loan is listed.
Source: intent.md, Rules and limits, bullet 4
Example: given member 7 has 60 loans returned within the last 365 days, when member 7 reads the history, then all 60 are listed, in one answer or across pages as decided in Open questions 7.

### R8. Title and author in each entry
Each entry shows the title and the author of the borrowed work, as held by the legacy catalogue.
Source: intent.md, Rules and limits, bullet 5; ticket, Interface
Example: given loan 1 is a returned loan of copy 3, the work id of copy 3 is W-1, and the catalogue holds W-1 as title "Dune" by "Frank Herbert", when member 7 reads the history, then the entry for loan 1 has `title` "Dune" and `author` "Frank Herbert".

### R9. Title and author are strings or null
The `title` and `author` fields are each either a string or null. This type is fixed from the first release. When the catalogue cannot supply a value, the field is null and is not left out.
Source: catalogue.md, rule 3; mobile-app.md, rule 3
Example: given the catalogue is down, when member 7 reads the history with one returned loan, then the entry has a `title` key and an `author` key, and both values are null.

### R10. Catalogue lookups are batched
Titles and authors are looked up with `lookup_many`, which takes up to 50 work ids in one request. The catalogue is never called once per loan.
Source: catalogue.md, rule 1
Example: given member 7 has three returned loans of works W-1, W-2 and W-3, when member 7 reads the history, then the catalogue receives one `lookup_many` call with those three ids and no `lookup` calls.

### R11. Each work is looked up once per request
Each work id is looked up at most once in one request, even when it appears on several loans.
Source: catalogue.md, rule 2
Example: given member 7 has two returned loans of work W-1, when member 7 reads the history, then work W-1 is requested from the catalogue once.

### R12. Catalogue down does not fail the request
When the catalogue is down, the request still returns 200 with the entries. The title and author of each affected entry are null. The catalogue is not retried.
Source: catalogue.md, rule 3
Example: given the catalogue raises an error on its first call and member 7 has one returned loan, when member 7 reads the history, then the response is 200, the entry's `title` and `author` are null, and the catalogue was called once.

### R13. Most recently returned first
Entries are listed with the loan returned most recently first.
Source: intent.md, Rules and limits, bullet 6
Example: given member 7 has loan 1 returned on 2026-12-10 and loan 2 returned on 2026-12-15, when member 7 reads the history, then loan 2 is listed before loan 1.

### R14. Unknown member
If the member does not exist, the request gets 404 and the body uses the standard error shape.
Source: api.md, rules 1 and 2
Example: given no member 999 exists, when staff s-1 sends `GET /members/999/history` with reason "desk query", then the response is 404 with error code `not_found`.

### R15. Staff can read a member's history
A member of staff can read any member's history, and gets the same list a member would see for that member.
Source: intent.md, Rules and limits, bullet 7
Example: given staff s-1 and member 7 with one returned loan, when s-1 sends `GET /members/7/history` with reason "desk query", then the response is 200 and lists that loan.

### R16. Staff must give a reason
When staff read a member's history without giving a reason, the request is refused with 400 and the body uses the standard error shape. No entries are returned.
Source: intent.md, Rules and limits, bullet 7; api.md, rules 1 and 2
Example: given staff s-1 and member 7, when s-1 sends `GET /members/7/history` with no reason, then the response is 400 with an error body and no `items`.

### R17. Each staff look writes an audit entry
When staff read a member's history, one audit entry is written for that member. It holds the staff id, the action, the record kind and id (the member), and the reason given.
Source: intent.md, Rules and limits, bullet 8; audit.md, rule 2
Example: given staff s-1 reads member 7's history with reason "lost card check", when the read succeeds, then one audit entry exists with staff id "s-1", record kind "member", record id 7 and reason "lost card check". The action name is in Open questions 8.

### R18. Each look writes its own entry
Every read by staff writes a new audit entry. Reads are not merged.
Source: intent.md, Rules and limits, bullet 8 ("each time staff look")
Example: given staff s-1 reads member 7's history twice with reason "desk query", when both reads succeed, then two new audit entries exist for member 7.

### R19. A refused read writes nothing
When a staff read is refused, no audit entry is written.
Source: audit.md, rule 4
Example: given staff s-1 reads member 7's history with no reason, when the request is refused with 400, then the audit log has no new entry.

### R20. The audit entry holds no titles, authors or work ids
The audit entry for a staff read does not contain any title, author or work id.
Source: privacy.md, rule 3
Example: given member 7 has a returned loan of work W-1 titled "Dune", when staff s-1 reads member 7's history with reason "desk query", then the new audit entry contains member id 7 and the reason, and does not contain "Dune", any author, or "W-1".

### R21. The application log holds no member details or titles
The application log does not hold a member's name, email or card number. It does not hold a title, an author or a work id next to a member id.
Source: privacy.md, rules 2 and 3
Example: given member 7 has a returned loan of work W-1 titled "Dune", when an unexpected error occurs while member 7 reads `GET /members/7/history`, then the logged line names the path `/members/7/history` and does not contain "Dune" or "W-1".

## Design notes
- **Route and handler (`app.py`).** Add `GET /members/{id}/history` beside `/members/{id}/loans`. The handler stays thin. Order of checks: caller, then the member check (R3, R4), then the member's existence (R14), then the staff reason (R16). The read follows, then the audit entry for staff (R17). The audit entry is written in the request's transaction, so an error that comes after it rolls it back. That is how R19 holds for any failure.
- **Business rules (`loans.py`).** The loan table belongs to `loans.py`, so the "returned only" and 365-day rules (R5, R6) live there. The function returns the member's returned loans, newest first, with the work id taken from `copies`. The rule reads today from `ctx.clock`, which is the only place that reads the time. Compare on the UTC date of `returned_at`. The 365 days can be a named constant. Move it to `config.py` only if the library wants it changeable, which nothing asks for.
- **Existing index.** `loans_by_member(member_id, returned_at)` already covers the filter. No migration is needed.
- **Catalogue (`catalogue.py`, business layer).** The client's API stays as it is. The history code collects the distinct work ids, sends them through `lookup_many` in batches of `MAX_BATCH` (R10, R11), and maps the result to entries. A work the catalogue does not return gets null (see Open questions 10). The `CatalogueDown` fallback (R12) lives in the business code, because the null rule is a business decision. The client only raises. The catalogue is shared by eleven libraries and limited to 20 requests a second, so one batch per 50 works is the target.
- **Data.** No new table or column. Titles and authors are not stored locally. They belong to the catalogue, which owns them (intent, "What they want"; architecture.md). `audit_log` already has `entity`, `entity_id` (an integer, so a member id fits) and a nullable `reason`.
- **Audit (`audit.py`).** Use `audit.record` with the staff id, the action (name pending), entity `member` and the member's id as entity id, and the reason. This keeps all staff writes in one place. The audit policy's scheduled-jobs rule does not apply, since no job is added.
- **Errors (`errors.py`).** Raise `bad_request`, `forbidden` or `not_found`. Do not build error bodies by hand (api.md, rule 1).
- **Mobile.** Fields added later are safe (mobile-app.md, rule 1). Once `title` and `author` ship, their type cannot change (R9).
- **Outbox.** Nothing is queued by this change. If Open questions 3 gives a yes, the message must follow privacy.md rule 4 (no title or author; say "N items").
- **Tests.** `create_app` already takes a `clock` and a `catalogue`. Tests can pass a `FixedClock` and a fake catalogue that counts its calls. That covers R6, R10, R11 and R12 without the network.
- **Unchanged.** `GET /members/{id}/loans`, holds and fines are not touched.
- **Free-text reason.** The reason is typed by staff. Nothing in the code can stop a title being typed into it. The reason's form is open (Open questions 5).

## Out of scope
Nothing is ruled out by the intent or the ticket. The following are excluded because the ticket and intent do not ask for them:
- Changing `GET /members/{id}/loans`, which lists loans still out.
- Storing titles or authors in the Lendline database.
- Letting members see the staff who looked at their history, unless Open questions 3 decides otherwise.
- Any change to fines, holds or copies.

## Open questions
1. **Dates in each entry.** Should each entry show when the loan was borrowed and when it was returned? If it does, dates are written as `YYYY-MM-DD` and times in ISO 8601 UTC with `Z` (api.md, rule 4). Any other fields in an entry are also undecided.
2. **Which staff may look.** Should any member of staff be able to read a history, or only some? Today `auth.py` treats any caller with an `x-staff-id` header as staff.
3. **Telling the member.** Is the member told when staff look at their history? If so, by what channel and with what text? A message through the outbox must follow privacy.md rule 4.
4. **The 365-day boundary.** Does a loan returned exactly 365 days ago count? R6 covers today (day 0) and 366 days ago. Day 365 is open.
5. **The reason.**
   a. Is it free text, or chosen from a list?
   b. The requester says staff pass it as `reason` in the request. A GET request has no body by convention, so where does it travel: a query parameter or a body?
   c. Does a blank or whitespace-only reason count as "no reason" (R16)?
6. **Empty history.** If a member has no loans returned in the last 365 days, what do they see? The spec does not say whether this is a 200 with an empty `items` list.
7. **One answer or pages.** API policy rule 5 says at most 50 entries a page with a cursor. The intent says there is no limit (R7). Mobile policy rule 2 says a list shown in the app comes back whole. It is not stated whether this list is shown in the app. Decide: (a) one answer with all entries and `next` null, or (b) pages of 50 with `next`. Choosing (a) needs a decision that the mobile rule applies here.
8. **The audit entry.**
   a. What is the action name (for example, `member.history.view`)?
   b. Is the record the member (kind `member`, id = member id), as this spec assumes in R17? The intent says the entry is "for the member", but it does not name the record kind.
9. **Ties.** Loans returned in the same second are stamped alike. What order do they take in the list (R13)?
10. **Unknown work id.** If the catalogue is up but does not return a work, should title and author be null (as R9 and R12 do for an outage), or something else? catalogue.md covers only the outage.
11. **Check order.** If staff give no reason and the member does not exist, is the answer 400 or 404? This spec puts the 404 first (see Design notes), but nothing decides it.
