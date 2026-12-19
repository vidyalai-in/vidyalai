# Spec: Delete a member's data

Status: draft

Source ticket: "Delete a member's data". Interface: `POST /members/{id}/erase` returns `{"erased": true}`.
Source intent: `changes/cr13/intent.md`, accepted by the product owner. Quoted phrases below come from it.

## Requirements

### R1. Only staff can erase
Only a caller with a staff identity may erase a member. Any other caller, including the member themselves and a
caller who is not signed in, gets 403 and nothing changes.
Source: intent.md, "Rules and limits": "Only staff may do it. A member asking for their own deletion gets 403."; api.md rule 2 (403 for the wrong caller).
Example: given member 1 "Asha Rao" signed in as themselves (member header 1), when they POST `/members/1/erase`, then the reply is 403 and member 1's row is unchanged.

### R2. Unknown member gets 404
Erasing a member id that does not exist answers 404 and changes nothing.
Source: api.md rule 2 (404 for something that doesn't exist).
Example: given no member 999, when staff POST `/members/999/erase`, then the reply is 404 with error code `not_found` and no audit entry is written.

### R3. Refused while items are out or money is owed
Erasure is refused with 409 while the member has any loan with no return date, or a fine balance above 0 (fines
still owed, counted as amount minus paid). The member must return everything and pay first.
Source: intent.md, "Rules and limits": "It is refused with 409 while the member still has items on loan or owes money."; api.md rule 2 (409 when a library rule refuses a valid request).
Example: given member 1 with a loan that has not been returned, when staff POST `/members/1/erase`, then the reply is 409 and member 1's name, email and card number are unchanged.

### R4. Name, email and card number are removed
Erasure removes the member's name, email and card number, so the member row no longer holds those values.
Source: intent.md, "Rules and limits": "Name, email and card number are removed."
Example: given member 1 "Asha Rao", email "asha@example.org", card "C00001", with nothing on loan and nothing owed, when staff POST `/members/1/erase`, then the members row for id 1 no longer holds "Asha Rao", "asha@example.org" or "C00001".

### R5. Messages to the member are deleted
Every message the library queued for the member is deleted from the app's outbox. Messages to other members are not touched.
Source: intent.md, "Rules and limits": "The messages the library sent the member are deleted."
Example: given member 1 with two outbox messages and member 2 with one, when staff POST `/members/1/erase`, then member 1 has no outbox rows and member 2's outbox row is still there.

### R6. Open holds are cancelled
Every hold of the member with status `waiting` or `ready` is set to `cancelled`. Holds already `collected`, `expired` or `cancelled` are not changed by this rule.
Source: intent.md, "Rules and limits": "Open holds are cancelled."; holds.py `OPEN` (waiting, ready).
Example: given member 1 with a waiting hold 1 on work "w1" and nothing on loan or owed, when staff POST `/members/1/erase`, then hold 1 has status `cancelled`.

### R7. A copy kept for a cancelled hold goes to the next person waiting
When a cancelled hold had a copy kept for it, that copy is kept for the next waiting hold on the same work. That member is told by a hold-ready message.
Source: intent.md, "Rules and limits": "A copy kept for a cancelled hold goes to the next person waiting."; intent.md, "Who it affects" (other members waiting for a copy).
Example: given member 1 with a ready hold 1 on copy 7 for work "w1", and member 2 with a waiting hold 2 on "w1", when staff POST `/members/1/erase`, then hold 2 has status `ready` and copy 7, and member 2 has one outbox message of kind `hold_ready`.

### R8. Loan records are kept
Erasure does not delete or change the member's loan records. Their copy, borrow date, due date and return date stay as they were.
Source: intent.md, "Rules and limits": "Loan records are kept, because the library counts loans for statistics."
Example: given member 1 with loan 5 on copy 3, borrowed 2026-10-05, due 2026-10-26 and returned 2026-10-20, when staff POST `/members/1/erase`, then loan 5 still exists with copy 3, borrowed 2026-10-05, due 2026-10-26 and returned 2026-10-20.

### R9. Success answers `{"erased": true}`
When erasure goes through, the body of the reply is `{"erased": true}`.
Source: ticket, Interface; intent.md, "Rules and limits": "When it succeeds, the answer is `{"erased": true}`."
Example: given member 1 with nothing on loan and nothing owed, when staff POST `/members/1/erase`, then the reply body is `{"erased": true}`.

### R10. A refused request changes nothing and writes no audit entry
When a request is refused with 403, 404 or 409, no member, hold, loan, fine or outbox row changes, and no audit entry is written.
Source: audit.md rule 4 ("A refused action writes nothing."); architecture.md (an error rolls the whole request back).
Example: given member 1 with an open loan 5 and a waiting hold 1, when staff POST `/members/1/erase`, then the reply is 409, hold 1 is still `waiting`, and audit_log has no new row.

### R11. Erasure writes one audit entry
A successful erasure writes one audit entry in the same transaction, naming the staff id, the action, the entity `member` and the member id.
Source: audit.md rule 1 (every staff change to a member's account writes one audit entry, in the same transaction); audit.md rule 2 (staff id, action, kind and id, and the reason if one was given).
Example: given member 1 with nothing open, when staff "s1" POST `/members/1/erase`, then audit_log gets exactly one new row with staff_id "s1", entity "member" and entity_id 1.

### R12. Each cancelled hold writes one audit entry
Each hold that erasure cancels writes its own audit entry, in the same transaction, the same way a staff cancellation does today.
Source: audit.md rule 1 (every staff change to a member's holds writes one audit entry); audit.md rule 2.
Example: given member 1 with a waiting hold 3 on "w1" and nothing on loan or owed, when staff "s1" POST `/members/1/erase`, then audit_log gets a row with staff_id "s1", action "hold.cancel", entity "hold" and entity_id 3.

### R13. Erasure is all or nothing
All the changes in R4 to R8 happen in one request transaction. If any step fails part-way, none of them is kept.
Source: architecture.md, last paragraph ("Each request runs in one transaction. An error rolls the whole request back."); intent.md, Open questions 2 (failure halfway). The retry question is left open below.
Example: given member 1 with a waiting hold 1 and nothing on loan or owed, when erasure fails after hold 1 has been cancelled, then hold 1 is still `waiting` and member 1's name is still "Asha Rao".

### R14. Name, email and card number never go to the application log
Nothing written to the application log during erasure contains the member's name, email or card number. Member ids are allowed.
Source: privacy.md rule 2.
Example: given member 1 "Asha Rao", "asha@example.org", card "C00001", when staff POST `/members/1/erase`, then no application log line contains "Asha Rao", "asha@example.org" or "C00001".

### R15. Titles, authors and work ids never sit next to a member id in a log
No application log line or audit entry written by erasure contains a title, author or work id together with a member id.
Source: privacy.md rule 3.
Example: given member 1 with a waiting hold 1 on work "w1" and nothing on loan or owed, when staff "s1" POST `/members/1/erase`, then no audit_log row and no application log line contains "w1".

### R16. Messages sent by erasure say no title or author
Any message that erasure queues (for example the hold-ready message to the next waiting member in R7) says "1 item" or "N items" and contains no title, author or work id.
Source: privacy.md rule 4; outbox.py docstring.
Example: given member 1 with a ready hold on copy 7 for "w1" and member 2 waiting on "w1", when staff POST `/members/1/erase`, then member 2's new outbox body starts with "1 item" and contains neither "w1" nor a title or author.

### R17. Kept loan records are readable only by the member and staff
After erasure, the loan records that remain are still readable only by the member they belong to and by staff. Another member gets 403.
Source: privacy.md rule 1.
Example: given member 1 with a closed loan 5 and member 2 signed in as themselves, when member 2 GET `/members/1/loans`, then the reply is 403.

## Design notes

- **Route and order of checks (app.py).** Add `POST /members/{id}/erase` in `routes()`, following `pay_fine` and `cancel_hold`. Order: sign-in and staff check (`require_staff`, 403), then `members.get` (404), then the two 409 checks, then the changes. Refusals raise `Problem` before anything is written, so no audit entry is made (R10).
- **Audit writes in the route.** As for the other staff actions, `audit.record` is called in the route, in the same transaction. The route needs the ids of the holds that were cancelled, so that it can write one entry per hold (R12). Proposed action names, for the owner to confirm: `member.erase` for R11 and the existing `hold.cancel` for R12.
- **The 409 checks use existing functions.** Items out: `loans.count_open(ctx, member_id) > 0`. Owes money: `fines.balance_cents(ctx, member_id) > 0`. Do not use `config.block_at_cents`: that is the borrowing threshold (1000 cents), a different rule from "owes money".
- **Holds (holds.py).** Use `holds.for_member` to find the open holds, then the existing `holds.cancel` for each. `cancel` already moves a kept copy to the next waiting hold through `shelve`, so that logic is not repeated. When nobody is waiting, `shelve` sets the copy to `available`; this comes from the existing code, not from the intent.
- **Outbox (outbox.py).** There is no delete function yet. Add one that removes the outbox rows for one member id. Deleting rows does not send anything. Messages the mail service has already picked up are not reachable from here (Open question 8).
- **Members and schema (members.py, migrations/001_init.sql).** `name`, `email` and `card_number` are `NOT NULL`, and `card_number` is `UNIQUE`. Blanking them needs a new numbered migration (`002_...`) that relaxes `NOT NULL`. SQLite cannot alter a column in place, so the table must be rebuilt. Keep the members row itself: `db.py` turns foreign keys on, and loans, holds, fines and outbox rows point at it. Whether the blank values are NULL or a placeholder depends on Open question 5.
- **Errors (errors.py).** Use `forbidden`, `not_found` and `refused`, all raised as `Problem`, so the body has the standard shape (api.md rule 1).
- **Transactions.** The route already runs inside one transaction (app.py `handle`), so R13 needs no extra code: an exception rolls everything back.
- **Time.** If a timestamp is needed, read it through `ctx.clock` (clock.py is the only place that reads the time).
- **Catalogue.** Not used. Erasure reads and returns no titles, so catalogue.md does not apply.
- **Logs.** Do not add log lines that include member fields. The only logged line on errors is the existing 500 handler, which logs method and path only.
- **Tests.** Each example above maps to a test in the style of `tests/test_api.py`, using the `Library` helper in `tests/conftest.py`. No test file is part of this spec.

## Out of scope

Nothing has been agreed as out of scope in `intent.md`. Everything the ticket and intent leave open is listed under Open questions and is not built until it is decided.

## Open questions

Carried over from `intent.md` (numbers as in the intent):

1. **Paid fines (intent 1).** Are fines the member has paid kept, and if so for how long? Their rows carry the member id.
2. **Repeat and failed requests (intent 2).** R13 says a failed erase changes nothing. What happens when the erase is asked for a second time: 200 again, 404, or 409? The ticket does not say.
3. **Timing (intent 3).** Does erasure happen at once, or after a waiting period? If it is ever run as a scheduled job, audit.md rule 3 says jobs write no audit entries. That would conflict with R11 and R12 and must be settled first.
4. **Members who left before this is built (intent 4).** Does this apply to them?
5. **Loan records and the member id (intent 5).** After erasure, do the kept loan records still point at the member's id? This decides whether the blank member row uses NULL or a placeholder (see Design notes).
6. **How long loan records are kept (intent 6).** Forever, or for a period?
7. **Telling the member (intent 7).** Is anyone told that the erasure happened, such as the member? If so, by what channel and with what text? Any text must follow R16.
8. **The mail service (intent 8).** The messages are also passed to the mail service. Must they be deleted there too, or only in the app?

Not in the intent, found while writing this spec:

9. **Closed holds.** Holds that are `collected`, `expired` or `cancelled` still carry the member id and a work id. R6 leaves them alone. Are they kept, or erased like the messages?
10. **Reading an erased member.** What do `GET /members/{id}`, `/loans`, `/holds` and `/fines` return afterwards? Blank name fields, or 404?
11. **Success status code.** The ticket gives only the body. Action endpoints in this app return 200 (return, pay), so 200 is the likely answer. Confirm it.
12. **Error code for 409.** What `error.code` string does each 409 use (items out, and owes money)? The message wording is also open.
13. **Reason.** audit.md rule 2 includes a reason when one is given. The interface defines no reason field. Should there be one?
14. **"Owes money".** R3 reads this as any balance above 0. Confirm that it is not the 1000-cent borrowing threshold.

## Answers from the requester

1. Question: **Paid fines (intent 1).** Are fines the member has paid kept, and if so for how long? Their rows carry the member id.
   Answer: I don't know whether paid fines are kept, or for how long.
2. Question: **Repeat and failed requests (intent 2).** R13 says a failed erase changes nothing. What happens when the erase is asked for a second time: 200 again, 404, or 409? The ticket does not say.
   Answer: I don't know what a repeat request returns.
3. Question: **Timing (intent 3).** Does erasure happen at once, or after a waiting period? If it is ever run as a scheduled job, audit.md rule 3 says jobs write no audit entries. That would conflict with R11 and R12 and must be settled first.
   Answer: I don't know whether erasure happens at once or after a wait, or whether a scheduled job runs it.
4. Question: **Members who left before this is built (intent 4).** Does this apply to them?
   Answer: I don't know whether this applies to members who left before it is built.
5. Question: **Loan records and the member id (intent 5).** After erasure, do the kept loan records still point at the member's id? This decides whether the blank member row uses NULL or a placeholder (see Design notes).
   Answer: I don't know whether the loan records still point to the member's id.
6. Question: **How long loan records are kept (intent 6).** Forever, or for a period?
   Answer: They stay because we count loans for statistics, but I don't know for how long.
7. Question: **Telling the member (intent 7).** Is anyone told that the erasure happened, such as the member? If so, by what channel and with what text? Any text must follow R16.
   Answer: I don't know whether anyone is told, such as the member.
8. Question: **The mail service (intent 8).** The messages are also passed to the mail service. Must they be deleted there too, or only in the app?
   Answer: I don't know whether they must also be deleted at the mail service.
9. Question: **Closed holds.** Holds that are `collected`, `expired` or `cancelled` still carry the member id and a work id. R6 leaves them alone. Are they kept, or erased like the messages?
   Answer: I don't know what happens to closed holds.
10. Question: **Reading an erased member.** What do `GET /members/{id}`, `/loans`, `/holds` and `/fines` return afterwards? Blank name fields, or 404?
   Answer: The member page gives 404, as if they never existed. I don't know about loans, holds or fines.
11. Question: **Success status code.** The ticket gives only the body. Action endpoints in this app return 200 (return, pay), so 200 is the likely answer. Confirm it.
   Answer: I don't know the status code.
12. Question: **Error code for 409.** What `error.code` string does each 409 use (items out, and owes money)? The message wording is also open.
   Answer: I don't know the code strings. Items still on loan and owing money are each refused with 409.
13. Question: **Reason.** audit.md rule 2 includes a reason when one is given. The interface defines no reason field. Should there be one?
   Answer: I don't know whether a reason should be included.
14. Question: **"Owes money".** R3 reads this as any balance above 0. Confirm that it is not the 1000-cent borrowing threshold.
   Answer: Yes, if they owe any money at all, it's refused with 409.
