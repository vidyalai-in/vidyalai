# Spec: Show borrowing history

Status: draft

Sources used: the ticket (`GET /members/{id}/history`), `changes/cr05/intent.md`, `docs/architecture.md`, `docs/policies/api.md`, `docs/policies/audit.md`, `docs/policies/catalogue.md`, `docs/policies/mobile-app.md`, `docs/policies/privacy.md`, and the modules named in the design notes.

## Requirements

### R1. Endpoint and list shape
`GET /members/{id}/history` returns the member's history as one list in the standard list shape.
Source: ticket, Interface; docs/policies/api.md rule 5
Example: given member 1 with one loan returned today, when a member of staff asks for `GET /members/1/history` with reason "customer query", then the reply is 200 with `items` holding one entry and `next` null.

### R2. Only returned loans
The history lists only loans that have been returned; a loan that is still out is never listed.
Source: intent, Rules and limits, bullet 2
Example: given member 1 has loan A of work w1 still out and loan B of work w2 returned today, when member 1 asks for their history, then only loan B is listed.

### R3. Last 365 days, no other cap
The history lists only loans returned within the last 365 days, counting from today, and a loan returned today is included. Apart from that window the history has no limit on how many loans it shows.
Source: intent, Rules and limits, bullets 3 and 4
Example: given today is 2026-10-05 and member 1 has loan A returned today and loan B returned on 2025-10-04 (366 days earlier), when member 1 asks for their history, then only loan A is listed.

### R4. Title and author in each entry
Each entry carries the title and the author of the work borrowed, taken from the legacy catalogue.
Source: intent, Rules and limits, bullet 5; ticket, Interface
Example: given member 1 returned a loan of work w1 today and the catalogue gives w1 the title "Title of w1" and the author "Author of w1", when member 1 asks for their history, then the entry has title "Title of w1" and author "Author of w1".

### R5. Most recently returned first
Entries are ordered by return time, the most recently returned loan first.
Source: intent, Rules and limits, bullet 6
Example: given member 1 returned work w1 on 2026-10-01 and work w2 on 2026-10-03, when member 1 asks for their history, then the entry for w2 comes before the entry for w1.

### R6. Who may read a history
Only the member whose history it is, or a member of staff, may read a member's history; any other caller, including a signed-in member asking for someone else, gets 403.
Source: docs/policies/privacy.md rule 1; intent, What they want (members and staff can look)
Example: given member 2 is signed in, when member 2 asks for `GET /members/1/history`, then the reply is 403 with error code "forbidden".

### R7. Staff must give a reason
A member of staff who asks for a history without a reason is refused with 400, and nothing is returned or written.
Source: intent, Rules and limits, bullet 7; docs/policies/api.md rules 1 and 2
Example: given staff s1 and member 1, when s1 asks for `GET /members/1/history` with no reason, then the reply is 400 with error code "bad_request", and the audit log gains no row.

### R8. Each staff read is audited with its reason
Each successful read of a member's history by a member of staff writes one new audit entry for that member, naming the staff id, the action, the member, and the reason given.
Source: intent, Rules and limits, bullet 8 and What they want; docs/policies/audit.md rule 2
Example: given staff s1 and member 1, when s1 asks for member 1's history twice, each time with reason "customer query", then both replies are 200 and the audit log gains two rows, each with staff_id "s1", entity "member", entity_id 1 and reason "customer query".

### R9. Unknown member
A history for a member that does not exist is refused with 404.
Source: docs/policies/api.md rule 2
Example: given no member 999 exists, when staff s1 asks for `GET /members/999/history` with reason "customer query", then the reply is 404 with error code "not_found".

### R10. Catalogue outage keeps the list
When the legacy catalogue cannot be reached, the history is still returned with status 200, the title and author of each entry are null, and the catalogue is not retried.
Source: docs/policies/catalogue.md rule 3
Example: given the catalogue is switched off and member 1 has a loan of work w1 returned today, when member 1 asks for their history, then the reply is 200 and the entry has title null and author null.

### R11. Catalogue calls in batches
Titles and authors are fetched with one batched catalogue request per up to 50 distinct work ids, and each work id is looked up once per request even when several loans share it.
Source: docs/policies/catalogue.md rules 1 and 2; src `lendline/catalogue.py` (MAX_BATCH = 50)
Example: given member 1 returned two loans of work w1 and one loan of work w2, when member 1 asks for their history, then the catalogue receives one request that asks for w1 and w2 together.

### R12. No titles, authors or work ids beside a member id in logs
Neither the audit log nor the application log may hold a title, an author or a work id written next to a member id as a result of this change.
Source: docs/policies/privacy.md rule 3
Example: given member 1 has a loan of work w1 titled "Title of w1", when staff s1 reads member 1's history with reason "customer query", then the new audit row and any application log line for the request contain neither "Title of w1" nor "w1".

### R13. No names, emails or card numbers in the application log
The application log never receives a member's name, email or card number from this change; a member id is allowed.
Source: docs/policies/privacy.md rule 2
Example: given member 1 named "Asha Rao" with email "m1@example.org" and card "C00001", when staff s1 reads member 1's history with reason "customer query", then no application log line contains "Asha Rao", "m1@example.org" or "C00001".

## Design notes

**Modules that change**

- `lendline/app.py`: one new route, `GET /members/{id}/history`, and a thin handler. The handler reads the caller, applies the access check, reads the reason for staff, calls one business function, writes the audit entry, and returns the page. It holds no business rule.
- `lendline/loans.py` (or a new `lendline/history.py`, which fits "one module per table family"): the query and the rules that choose the loans (returned, window, order) and fetch titles and authors. Business rules stay here, not in `app.py` (architecture: handlers stay thin).
- `lendline/audit.py`: unchanged. The handler calls the existing `audit.record` with entity `"member"` and the member id.
- `lendline/members.py`: reused (`members.get`) for the 404 check.
- `lendline/catalogue.py`: unchanged. It is called through `ctx.catalogue.lookup_many`, which the tests replace with the fake.
- Tests: a new file under `tests/` (for example `tests/test_history.py`), using the `Library` helper in `tests/conftest.py`.

**Data**

- No migration. Titles and authors are not in the database. The title and author come from the catalogue, looked up by `copies.work_id`, so the query joins `loans` to `copies`.
- The existing index `loans_by_member (member_id, returned_at)` covers the member and return-time filter.
- `returned_at` is stored as `YYYY-MM-DDTHH:MM:SSZ`. The window compares its date part with the date 365 days before `ctx.clock.today()`. Read the time only through `ctx.clock` (architecture: the clock is the only place that reads the time).

**Paging**

- The existing `page()` helper in `app.py` uses the last item's `id` as the cursor, and the existing loan lists are ordered by `id`. History is ordered by return time, so a cursor for it would need to carry the return time. This only matters if the paging question below is answered "page it".

**Reason**

- The reason is read the same way the other GET endpoints read parameters (`request.query`), most likely as `?reason=`. The ticket leaves the details of the endpoint to the spec writer, so this is a proposal, not a requirement. If the reason is free text, it is the only input that could carry a title into the audit log; R12 applies to it.

**Audit**

- The audit policy's rule 1 covers changes to loans, holds, fines and accounts. A read is not a change, so the policy neither requires nor forbids this entry. The entry comes from the intent (R8). Its action name is a naming choice to make in the build, in the dotted style of the existing entries (`loan.return`, `hold.cancel`).
- The entry is written in the same request transaction, after the lookup succeeds. Refused requests (R7, R9, R6) write nothing (audit policy rule 4).

**Catalogue**

- The catalogue call happens inside the request transaction. `CatalogueDown` must be caught where the titles are fetched. If it escapes, `App.handle` rolls back and returns 500, which breaks R10.
- Requests to the catalogue carry work ids in the URL. Nothing about those requests is logged (R12).

**Response fields**

- Each entry carries at least the title and the author. The intent names no other field, so none is added here (see the open question on dates).
- Mobile policy rule 3 says field types stay fixed once shipped. Title and author are strings, and null during a catalogue outage (R10). Both have to be nullable from the first release.

**Scope of the change**

- No change to the existing loan, hold or fine endpoints or their data.

## Out of scope

The intent does not rule anything out, so this list is what the requirements above leave alone:

- Changes to what `GET /members/{id}/loans` shows. That endpoint still lists only loans that are out.
- Any write endpoint, and any change to loans, holds, fines or copies.
- Any change to the legacy catalogue or to the mobile app. Whether the app shows this list is an open question.

## Open questions

Each question below is undecided by the ticket, the intent, or the policies. Where a policy decides part of it, the policy is quoted.

**From the intent (the requester will not be asked again; the product owner decides)**

1. **Dates per entry.** Should each entry show when it was borrowed and when it was returned? If yes, docs/policies/api.md rule 4 applies: dates as `YYYY-MM-DD`, times as ISO 8601 in UTC with a `Z`.
2. **Which staff may read a history.** Any member of staff, or only some? docs/policies/privacy.md rule 1 says "Only the member and staff may read a member's loans, holds, fines or history." It names "staff" without narrowing it, so it does not decide this. The current code lets any staff id through `require_staff`.
3. **Does the member hear about a staff read?** If yes, how, and what does it say? The outbox is the only route to members (`lendline/outbox.py`). If a message is sent, docs/policies/privacy.md rule 4 applies: "Messages in the outbox go out by post, text and email, where others may see them. They never contain a title or an author. Say "1 item" or "3 items" instead."
4. **Exactly 365 days.** Does a loan returned exactly 365 days ago count? Under R3 the window is "within the last 365 days", so 2025-10-05 is the boundary for 2026-10-05.
5. **Reason format.** Should the reason be free text or chosen from a list? Is a blank or whitespace-only reason "no reason" (R7)?
6. **Empty history.** If a member has no loans returned in the last 365 days, what do they see? An empty `items` list with `next` null fits docs/policies/api.md rule 5. Is that what the product owner means?

**Found while checking the policies against each other and against the intent**

7. **Paging a member's list: policies disagree.** Quoted in full:
   - docs/policies/api.md rule 5 (owner: platform lead, last approved 2026-08-03): "Lists return `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, with `?after=<cursor>`."
   - docs/policies/mobile-app.md rule 2 (owner: mobile app lead, last approved 2026-04-20): "A list that members see in the app comes back whole, in one answer. The app can't fetch a second page."

   The two conflict only if the history is shown in the app, and the intent does not say whether it is. A member can have more than 50 returned loans in 365 days, and the intent says there is no limit beyond the window (R3). Whether the list is paged, and how, is for the platform lead and the mobile app lead to settle between them. This spec does not choose.

8. **Work ids the catalogue does not know.** `lookup_many` leaves unknown ids out of its reply. docs/policies/catalogue.md rule 3 covers an outage ("`null` for what the catalogue would have supplied") but not an id the catalogue does not know. Should those entries carry null, or be left out? Owner: integrations lead.

9. **A read of a member who does not exist.** Does a 404 count as a "look" that is audited? The intent says "Each time staff look at a member's history, an audit entry with the reason is written for the member" (intent, Rules and limits, bullet 8). docs/policies/audit.md rule 4 says "A refused action writes nothing." Owner of the audit policy: head of lending.

10. **Ties in return time.** Return times are stored to the second (`stamp`). Two loans returned in the same second have no defined order under R5. Should a tie be broken by loan id, or some other way? Owner: product owner.

11. **Is 365 fixed or a setting?** `lendline/config.py` holds the "Loan rules that the library can change". The intent gives 365 days as a fixed rule and does not say whether the library may change it. Owner: product owner.
