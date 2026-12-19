# Spec: Show borrowing history

Status: draft

Ticket: `GET /members/{id}/history` returns a list of past loans, each with its `title` and `author`. The route and
the response shape are fixed by this spec and by `docs/policies/api.md`.

## Requirements

### R1. Only returned loans are listed
The history lists only loans that have been returned (`returned_at` is set). A loan that is still out is never listed,
even if it was borrowed long ago.
Source: intent, Rules and limits, bullet 2.
Example: given member 1 has loan 10 still out and loan 11 returned on 2026-12-10, when member 1 requests `GET /members/1/history`, then only loan 11's entry is listed.

### R2. Last 365 days only
The history lists only loans returned within the last 365 days, counted from today's date by the clock. A loan returned
today is included. There is no other limit on how many loans are listed.
Source: intent, Rules and limits, bullets 3 and 4.
Example: given today is 2026-12-19, member 1 has loan 11 returned on 2026-12-19 and loan 12 returned on 2025-11-01, when member 1 requests `GET /members/1/history`, then only loan 11's entry is listed.

### R3. A member sees only their own history
A member can read the history of their own member id. A member who asks for another member's history gets 403.
Source: intent, Rules and limits, bullet 1; docs/policies/privacy.md rule 1.
Example: given members 1 and 2 exist, when member 2 requests `GET /members/1/history`, then the reply is 403.

### R4. Staff can read a member's history
Staff can read any member's history, given a reason under R5. Which staff may do so is not decided (see Open questions).
Source: intent, What they want (staff can look at a member's history); docs/policies/privacy.md rule 1 (the member and staff may read it).
Example: given member 1 has one returned loan, when staff `s1` requests `GET /members/1/history` with reason "Desk query", then the reply is 200 and lists that loan.

### R5. Staff must give a reason
When staff request a member's history, the request must include a reason. If it has no reason, the reply is 400.
Source: intent, Rules and limits, bullet 7; docs/policies/api.md rule 2 (400 for a malformed request).
Example: given staff `s1` and member 1, when `s1` requests `GET /members/1/history` with no reason, then the reply is 400 and no entries are returned.

### R6. Each staff look writes an audit entry for the member
Every time staff read a member's history successfully, one new audit entry is written for that member. The entry holds the
staff id, the member id as the record's kind and id, and the reason given. A second look always writes a second entry,
even for the same member and reason. Member reads write no audit entry; the audit log records staff actions only.
Source: intent, Rules and limits, bullet 8 and What they want; docs/policies/audit.md rule 2; docs/architecture.md (`audit.py`: the audit log of staff actions).
Example: given staff `s1` has looked at member 1's history once with reason "Desk query", when `s1` looks again with reason "Phone call", then the audit log has two entries for member 1 with staff id `s1` and reasons "Desk query" and "Phone call".

### R7. A refused or failed look writes no audit entry
If a history request is refused or fails (400, 403, 404), it writes no audit entry. The audit entry is written in the same
transaction as the read, so a failed request leaves no entry behind.
Source: docs/policies/audit.md rule 4; docs/architecture.md (an error rolls the whole request back).
Example: given staff `s1` and member 1, when `s1` requests `GET /members/1/history` with no reason, then the reply is 400 and the audit log has no new entry.

### R8. Each entry shows title and author
Each entry in the history shows the title and the author of the borrowed item. Nothing else is required in an entry
(see Open questions for dates).
Source: intent, Rules and limits, bullet 5; intent, Problem (titles and authors come from the legacy catalogue).
Example: given loan 11 is a loan of copy 7, whose work is `w1`, returned on 2026-12-10, and the catalogue gives title "Dune" and author "Frank Herbert" for `w1`, when member 1 requests the history, then the entry shows title "Dune" and author "Frank Herbert".

### R9. One catalogue batch per request, one lookup per work
Titles and authors are looked up in the legacy catalogue with one batch request per history page. Each work id is looked up
once per request, even when several loans in the page share it. The single-work `lookup` is never called in a loop.
Source: docs/policies/catalogue.md rules 1 and 2.
Example: given member 1's returned loans in the history are for works `w1`, `w1` and `w2`, when member 1 requests the history, then the catalogue is called once, with `w1` and `w2` in that one batch.

### R10. Catalogue down: the page still works
If the catalogue cannot be reached, the history is still returned with HTTP 200. Title and author are `null` for each entry.
The catalogue is not retried, and the request does not fail.
Source: docs/policies/catalogue.md rule 3.
Example: given the catalogue cannot be reached and member 1 has one returned loan, when member 1 requests the history, then the reply is 200, the entry's title and author are both `null`, and the catalogue was tried only once.

### R11. Most recently returned first
Entries are sorted by return time, the most recently returned loan first.
Source: intent, Rules and limits, bullet 6.
Example: given loan 5 returned on 2026-12-01 and loan 6 returned on 2026-12-10, both within the last 365 days, when member 1 requests the history, then loan 6's entry comes first.

### R12. Same order each time
If nothing has changed, the history comes back in the same order every time, including for loans returned within the same second.
Source: docs/policies/mobile-app.md rule 2.
Example: given loans 5 and 6 were returned within the same second and nothing else changes, when member 1 requests the history twice, then both replies list loans 5 and 6 in the same order.

### R13. Pages of at most 50 with a cursor
The history uses the standard list shape: `{"items": [...], "next": <cursor or null>}`, at most 50 items a page. The next page
is requested with `?after=<cursor>`. When there are no more items, `next` is `null`.
Source: docs/policies/api.md rule 5; the ticket says "a list", and the list shape in the API policy governs its form.
Example: given member 1 has 51 loans returned within the last 365 days, when member 1 requests the history and then requests it again with `after` set to `next` from the first reply, then the first reply has 50 items and a non-null `next`, and the second reply has the last item and `next` `null`.

### R14. Unknown member gives 404
If the member id does not exist, the reply is 404.
Source: docs/policies/api.md rule 2.
Example: given no member 999 exists, when staff `s1` requests `GET /members/999/history` with reason "Desk query", then the reply is 404.

### R15. No titles or work ids in the audit log or the application log
Titles, authors and work ids are never written to the audit log, and never written to the application log next to a member id.
Source: docs/policies/privacy.md rule 3.
Example: given member 1 has a returned loan of work `w1` titled "Dune", when staff `s1` looks at member 1's history with reason "Desk query", then neither the audit entry nor any application log line from that request contains "Dune" or `w1`.

### R16. No member name, email or card number in the application log
The application log never holds a member's name, email or card number. Member ids are allowed.
Source: docs/policies/privacy.md rule 2.
Example: given member 1 is named "Test Member", has email "<email>" and card number "CARD-0001", when member 1 requests the history, then the application log contains none of those three values.

## Design notes

- **Route.** Add `GET /members/{id}/history` to the route table in `lendline/app.py`, next to `GET /members/{id}/loans`.
  The handler stays thin and follows the same pattern as `member_loans`: check the caller first (R3, R4), then that the
  member exists (R14), then the reason for staff (R5), then read the page, then write the audit entry last (R6, R7).
- **Data.** No schema change and no migration. `loans` already has `returned_at`, `copies` already has `work_id`, and
  `audit_log` already has `reason`. The loans table has an index on `(member_id, returned_at)`, which fits the query.
- **Loans module.** Add one read function to `lendline/loans.py` that returns one page of returned loans in the window,
  joined to `copies` for the work id. It sorts by return time, then by a second key so the order is stable (R11, R12).
  The window is computed from `ctx.clock.today()`, not from `datetime.now`, because `clock.py` is the only place that
  reads the time. Stored times use the `YYYY-MM-DDTHH:MM:SSZ` form from `clock.stamp`, so the cutoff must be in that same form.
- **Cursor.** `app.py`'s `page()` uses the last item's `id` as the cursor, and `after()` accepts only digits. This list
  sorts by return time, so its cursor must carry both the return time and the loan id. The two helpers cannot be reused
  unchanged; the cursor is opaque to clients (R13).
- **Catalogue.** `lendline/catalogue.py` already has `lookup_many`, which takes up to 50 ids (`MAX_BATCH`). Collect the
  distinct work ids of the items on the page only, not of the extra row fetched to learn whether `next` exists. Catch
  `CatalogueDown` where titles and authors are attached, and fill in `null` (R9, R10). The catalogue is reached through
  `ctx.catalogue`, so tests can pass a fake through `create_app(catalogue=...)`.
- **Audit.** Call `audit.record` with the entity `member`, the member id, and the reason. Use the request's transaction
  so a later error rolls it back (R7). The action name is open (see Open questions). Do not pass work ids or titles (R15).
- **Config.** `lendline/config.py` holds the loan rules that the library can change. The 365 days is currently a fixed
  rule in the intent; whether it belongs in config is open.
- **Outbox.** `lendline/outbox.py` is not touched. If a notice to the member is decided (see Open questions), its body
  must follow `docs/policies/privacy.md` rule 4: no titles, no authors, and counts only ("1 item", "3 items").
- **Policies checked.** docs/policies/mobile-app.md rule 1 (new fields are safe) and rule 3 (a field keeps its type)
  matter only once the entry fields ship; see Open questions. docs/policies/audit.md rule 3 (scheduled jobs) does not
  apply. docs/policies/catalogue.md rule 1 is covered by R9.
- **Tests.** Each requirement's example can become a test. The `lib` fixture used in `tests/test_loans.py` already
  provides a clock, members, copies and loans. The catalogue fake and the "catalogue down" case need their own setup.

## Out of scope

The intent does not rule anything out. The following are not asked for, so this change does not include them:

- Any change to `GET /members/{id}/loans`, `GET /loans/{id}` or the holds and fines routes.
- Any change to the legacy catalogue service.
- Filters, search or date ranges on the history.
- Any change to the mobile app.

## Open questions

Taken from the intent (its questions, as recorded by the requester):

1. Should each entry show when the item was borrowed and when it was returned? (Entries show only title and author until this is answered. Any dates must use the format in docs/policies/api.md rule 4.)
2. Which staff may look at a member's history: any member of staff, or only some of them? (R4 depends on this.)
3. Is the member told when staff look at their history? If yes, how, and what should the message say? (Any message must follow docs/policies/privacy.md rule 4.)
4. Does a loan returned exactly 365 days ago count? (R2 is written so that it does not depend on this.)
5. Is the reason free text or a fixed list? The intent says staff pass it as `reason` in the request, but not whether it goes in the query string or the body. Does a blank or whitespace-only reason count as "no reason" under R5?
6. If a member has no loans returned in the last 365 days, what should they see?

Raised while writing this spec:

7. What action name should the audit entry for a staff look carry? docs/policies/audit.md rule 2 requires an action, and the existing names have the form `<kind>.<verb>`, such as `loan.return`, but the intent sets none.
8. In what order are loans returned within the same second? R12 needs a stable order, and the timestamps have one-second precision, so a second sort key is needed. Which one?
9. If the catalogue is reachable but does not know a work id, should that entry's title and author be `null`? docs/policies/catalogue.md rule 3 covers only the case where the catalogue is down.
10. docs/policies/mobile-app.md rule 3 says a field keeps its type once it has shipped. docs/policies/catalogue.md rule 3 sends `null` for title and author when the catalogue is down. Is `null` an allowed value for the title and author fields in the app?
11. Is the 365 days a fixed rule or something the library can change (which would put it in `lendline/config.py`)?
