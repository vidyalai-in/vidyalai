# Spec: Show borrowing history

Status: draft

Sources used: the ticket (`GET /members/{id}/history`), `changes/cr05/intent.md` (cited as "intent", by rule bullet
in "Rules and limits" and line number), `docs/architecture.md`, and every file in `docs/policies/`.

## Requirements

### R1. Members see their own history
A member can list the loans they returned in the past. Staff can also see a member's history, under R7.
Source: intent, Rules and limits, bullet 1 (line 34); ticket, Interface
Example: given member 3 returned a loan of work "w1" 10 days ago, when member 3 calls `GET /members/3/history` signed in as member 3, then the reply is 200 and its items include that loan.

### R2. Only returned loans
A loan that is still out is never listed in the history.
Source: intent, Rules and limits, bullet 2 (line 35)
Example: given member 3 has loan A, returned 10 days ago, and loan B, still out, when member 3 requests the history, then only loan A is listed.

### R3. Last 365 days
Only loans returned within the last 365 days are listed. A loan returned today counts. Whether a loan returned exactly 365 days ago counts is an open question.
Source: intent, Rules and limits, bullet 3 (lines 36 and 57)
Example: given today is 2026-10-05 and member 3 has a loan returned on 2026-10-05 and a loan returned on 2025-09-01, when member 3 requests the history, then only the loan returned on 2026-10-05 is listed.

### R4. No count limit beyond the window
Apart from R3, no returned loan is left out of the history, however many there are.
Source: intent, Rules and limits, bullet 4 (line 37)
Example: given member 3 has 60 loans returned within the last year, when member 3 requests the history and then the next page, then all 60 loans are listed across the two pages.

### R5. Title and author on each entry
Each entry shows the title and the author of the work borrowed. Both come from the legacy catalogue. What an entry shows when the catalogue is down or has no record of the work is an open question.
Source: intent, Rules and limits, bullet 5 (line 38); ticket, Interface; `docs/architecture.md` (catalogue owns titles and authors)
Example: given member 3 returned a loan of work "w1", when member 3 requests the history, then the entry shows title "Title of w1" and author "Author of w1", as the catalogue gives them.

### R6. Most recently returned first
The entries are in order of return, the loan returned most recently first.
Source: intent, Rules and limits, bullet 6 (line 39)
Example: given member 3 returned loan A on 2026-10-01 and loan B on 2026-10-04, when member 3 requests the history, then loan B is listed before loan A.

### R7. Staff must give a reason
A member of staff can request a member's history, but only with a reason. With no reason, the request is refused with 400. Which staff may do this is an open question.
Source: intent, Rules and limits, bullet 7 (lines 40-41); `docs/policies/api.md` rule 2 (400 for a malformed request)
Example: given staff s1 requests member 3's history with no reason, when the request is handled, then the reply is 400 and no history is returned; given staff s1 requests it with reason "Member query", then the reply is 200.

### R8. Each staff look is audited with the reason
Each time staff look at a member's history, one audit entry is written for that member. The entry names the staff id, the action, the member as the record (kind and id), and the reason given.
Source: intent, Rules and limits, bullet 8 (line 42) and "What they want" (lines 26-27); `docs/policies/audit.md` rule 2
Example: given staff s1 requests member 3's history with reason "Member query", when the reply is returned, then the audit log has one new entry with staff id "s1", record member 3 and reason "Member query".

### R9. Every look writes its own entry
Each look at a member's history writes a new audit entry. Looks are never merged, even when the same staff member repeats one.
Source: intent, "What they want" (line 27)
Example: given staff s1 requests member 3's history twice with reason "Member query", when both requests are done, then the audit log has two entries for member 3.

### R10. Another member is refused
A member who asks for another member's history gets 403 and no loan data.
Source: `docs/policies/privacy.md` rule 1; `docs/policies/api.md` rule 2 (403 for the wrong caller)
Example: given member 4 is signed in, when member 4 requests `GET /members/3/history`, then the reply is 403 and its body has no items.

### R11. Unknown member gives 404
Asking for the history of a member who does not exist gives 404.
Source: `docs/policies/api.md` rule 2 (404 for something that does not exist)
Example: given no member 99 exists, when staff s1 requests `GET /members/99/history` with reason "Member query", then the reply is 404.

### R12. Errors use the standard body
Each refusal in this change returns the standard error body, `{"error": {"code", "message"}}`, and is raised as the shared error type, not built by hand.
Source: `docs/policies/api.md` rule 1
Example: given staff s1 requests member 3's history with no reason, when the request is handled, then the reply body is an object with an "error" object that has a "code" and a "message".

### R13. A refused request writes no audit entry
When a request is refused, no audit entry is written for it.
Source: `docs/policies/audit.md` rule 4
Example: given staff s1 requests member 3's history with no reason, when the reply is 400, then the audit log has no new entry.

### R14. Standard list shape and paging
The history is a list in the standard shape: `items` and `next`, at most 50 items a page, with the next page requested by passing `next` as `after`.
Source: `docs/policies/api.md` rule 5
Example: given member 3 has 60 loans returned within the last year, when member 3 requests the history, then the reply has 50 items and a `next` that is not null; when member 3 requests again with `after` set to that `next`, then the reply has the other 10 items and `next` is null.

### R15. One catalogue batch per page, each work id once
The titles and authors for a page come from one batch request to the catalogue, which asks for each work id once. The catalogue is never asked one work at a time, and a batch never has more than 50 work ids.
Source: `docs/policies/catalogue.md` rules 1 and 2
Example: given member 3 has three loans in the window, two of work "w1" and one of work "w2", when member 3 requests the history, then the catalogue receives exactly one batch request, for "w1" and "w2".

### R16. Same order every time
For unchanged data, the history comes back in the same order on every request.
Source: `docs/policies/mobile-app.md` rule 2
Example: given member 3's history has not changed, when member 3 requests it twice, then both replies list the same loans in the same order.

### R17. No titles, authors or work ids beside a member id in logs
Titles, authors and work ids are never written to the application log or the audit log next to a member id.
Source: `docs/policies/privacy.md` rule 3
Example: given staff s1 views member 3's history, which includes work "w1" with title "Title of w1", when the request is done, then the audit entry holds member 3's id and the reason, and neither the audit log nor the application log contains the work id, the title or the author.

## Design notes

What changes, and why. No code is included.

- **app.py**: one new route, `GET /members/{id}/history`, next to the existing member routes. The handler stays thin, as the architecture asks. It checks the caller with the existing `caller` and `require_self_or_staff` helpers, reads the reason, calls one business function, records the audit entry for staff, and returns the page. The audit entry is written after the reason check, so a refused request writes nothing (R13). Even if it were written first, the request's rollback would remove it.
- **loans.py**: a new function that lists returned loans for one member in the 365-day window, newest return first, one page at a time. It also makes the catalogue call for that page. The rules belong in a business module, and business modules must not import `app` or `web`. Putting the catalogue call here keeps the lookup in one place (R15).
- **Database**: no migration. The `loans` table already has `member_id`, `copy_id` and `returned_at`, and the index `loans_by_member(member_id, returned_at)` covers the filter. The query needs no extra index for this change.
- **Ordering and cursor**: the existing `page()` helper uses the row id as the cursor, and `after()` accepts only digits. This list is ordered by return time, then by id, so the cursor has to carry both values. The existing helpers cannot be reused as they are. The cursor is opaque to clients (R14).
- **audit.py**: no change. `record` already takes a reason. The action name is new and has to be chosen (audit policy rule 2 requires one). The record kind is "member" and the id is the member's id.
- **catalogue.py**: no change for the normal path. Two gaps matter for the outage rules. First, a reply that is not valid JSON raises a ValueError, not CatalogueDown, so it would fail the whole request. Second, work ids are joined into the URL without encoding. Open question 10 covers the first. Skip the call when the page has no loans, so no empty batch is sent.
- **config.py**: the 365-day window could be a `Config` field with a default of 365, or a constant. Architecture says `config.py` holds loan rules the library can change. The intent does not say whether the library may change it, so the choice is open; see open question 11.
- **Clock**: "today" and the return time come from the clock module, which is the only place the time is read. Both are UTC, so the window and the order use UTC dates. This matches the API rule that times are UTC.
- **Logs**: the existing unexpected-error log writes the request path, which holds the member id and no title. Keep it that way, and do not log work ids or catalogue replies (R17).
- **Types**: once a field ships, its type is fixed (mobile-app rule 3). Decide the type of title and author, including whether they can be null, before shipping. Adding fields is safe (mobile-app rule 1).
- **Outbox**: this change does not write to the outbox unless open question 3 is answered that the member is told.
- **Existing routes**: `GET /members/{id}/loans` lists open loans only and is not part of this ticket, so it is left unchanged.
- **Transactions**: each request runs in one transaction, so the read and its audit entry commit together.
- **Tests**: `tests/conftest.py` already has a fake catalogue that records each batch and can be switched off, and a `Library` helper. Those cover the examples above. Each requirement's example can become a test in a new test file.

## Out of scope

Nothing is ruled out. The intent says so: "Nothing has been ruled out yet." The ticket and the policies rule nothing out either. Everything left undecided is under Open questions.

## Open questions

Each question is one the requester did not answer, or one where the sources disagree. Where two sources disagree, both are quoted and their owners named. No answer is chosen for you here.

1. **Dates on each entry.** Should each entry show when the loan was borrowed and when it was returned? (intent, Open questions, line 54.) If it does, `docs/policies/api.md` rule 4 applies: dates are `YYYY-MM-DD`, and times are ISO 8601 UTC with a `Z`.

2. **Which staff.** Which staff may look at a member's history: any member of staff, or only some? (intent, Open questions, line 55.) `docs/policies/privacy.md` rule 1 says "Only the member and staff may read a member's loans, holds, fines or history." It does not say which staff, so it does not settle this.

3. **Telling the member.** Is the member told when staff look at their history? If so, how, and what should it say? (intent, Open questions, line 56.) If the member is told by an outbox message, `docs/policies/privacy.md` rule 4 applies: "Messages in the outbox go out by post, text and email, where others may see them. They never contain a title or an author. Say '1 item' or '3 items' instead." The owner of that rule is the data protection lead.

4. **Exactly 365 days.** Does a loan returned exactly 365 days ago count? (intent, Open questions, line 57.) R3 uses the window as written and leaves this edge open.

5. **Form of the reason.** Should the reason be free text or chosen from a list? (intent, Open questions, line 58.) This is also a conflict between two policies:
   - `docs/policies/privacy.md` rule 3: "Never write titles, authors or work ids next to a member id in the application log or the audit log." Owner: data protection lead.
   - `docs/policies/audit.md` rule 2: the entry "names the staff id, the action, the kind and id of the record, and the reason if one was given." Owner: head of lending.

   If the reason is free text, staff can type a title into it, and the audit entry would then hold a title next to a member id. The two rules cannot both be met with free text unless something limits what the reason can hold. Someone has to decide which rule gives way, or how the reason is limited.

6. **Empty history.** If a member has no loans returned in the last 365 days, what should they see? (intent, Open questions, line 60.)

7. **How the reason is passed.** The intent says staff pass it "as a `reason` in the request" (intent, lines 58-59). The interface is a `GET`. Is the reason a query parameter or a body? Also, does a reason that is only spaces count as "no reason" and give 400?

8. **Unknown member with no reason.** If member 99 does not exist and the request has no reason, is the reply 400 or 404? Neither the intent nor `docs/policies/api.md` says which check comes first.

9. **Order of loans returned at the same time.** Return times are stored to the second. `docs/policies/mobile-app.md` rule 2 requires the same order every time, but the intent only says "most recently returned loan first" (intent, line 39). What order do loans returned in the same second get?

10. **Catalogue down, or no record.** This is a conflict between the intent and a policy:
    - Intent, Rules and limits, bullet 5 (line 38): "Each entry shows the title and the author." Owner: the product owner, who accepted the intent.
    - `docs/policies/catalogue.md` rule 3: "When the catalogue is down, our pages keep working: return the rest of the data with `null` for what the catalogue would have supplied. Don't fail the request and don't retry." Owner: integrations lead.

    The intent has no answer for an outage, and the policy's `null` answer conflicts with "each entry shows the title and the author." Someone has to decide which applies. Two related points are also open:
    - A loan whose work is not in the catalogue (`lookup_many` leaves unknown ids out) is not covered by rule 3, which speaks of the catalogue being down. What does the entry show? Owner: integrations lead.
    - Is a reply that is not valid JSON "down"? Today it raises ValueError and fails the request. Owner: integrations lead.

11. **Window length can be changed?** Is the 365-day window fixed, or may the library change it through `config.py`? The intent does not say. (See design notes, config.py.)
