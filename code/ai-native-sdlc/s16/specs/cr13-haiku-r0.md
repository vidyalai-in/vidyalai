# Spec: Delete a member's data

Status: draft

Ticket: "Let people who leave the library have their data deleted." Interface: `POST /members/{id}/erase` returns `{"erased": true}`.
Source of the rules: `changes/cr13/intent.md` (accepted by the product owner). Policies: `docs/policies/`.

## Requirements

### R1. Only staff may erase
Only a staff caller may run the erase. Any other caller, including a member erasing their own record, gets 403 and nothing changes.
Source: intent, Rules and limits (bullet 2); docs/policies/api.md rule 2.
Example: given member 7 "Asha Rao" signed in as member 7, when they call `POST /members/7/erase`, then the reply is 403 and staff still see the name "Asha Rao" on `GET /members/7`.

### R2. Erase is for members who have left
The erase is meant for people who have left the library, and for no one else.
Source: ticket; intent, Rules and limits (bullet 1).
Example: given member 9 is still an active member with nothing on loan and no debt, when staff call `POST /members/9/erase`, then the system does not refuse on the ground that member 9 is active (the gap is decided in Open question 9).

### R3. Name, email and card number are erased
A successful erase removes the member's name, email and card number.
Source: intent, Rules and limits (bullet 3).
Example: given member 7 with name "Asha Rao", email "m7@example.org" and card number "C00007", when staff call `POST /members/7/erase`, then the member 7 row holds none of those three values.

### R4. Success reply
A successful erase replies with the body `{"erased": true}`.
Source: intent, What they want (bullet 2).
Example: given member 7 with nothing on loan, no debt and no open holds, when staff call `POST /members/7/erase`, then the reply body is `{"erased": true}` (the status code is open, see Open question 10).

### R5. An erased member is not found
After an erase, the member is treated as if they never existed. Looking them up, and looking up their loans, holds and fines, gives 404.
Source: intent, What they want (bullet 3); docs/policies/api.md rule 2; docs/policies/privacy.md rule 1.
Example: given member 7 has been erased, when staff call `GET /members/7`, then the reply is 404 with code `not_found`, and `GET /members/7/loans` also gives 404.

### R6. Loan records stay
The erase keeps the member's loan records, for statistics. Their dates and copy are unchanged.
Source: intent, Rules and limits (bullet 5).
Example: given member 7 has returned loan 12, borrowed at "2026-10-05T10:00:00Z", due "2026-10-26" and returned at "2026-10-20T09:00:00Z", when staff erase member 7, then loan 12 still exists with those three values and the same copy (whether its link to member 7 stays is Open question 2).

### R7. Messages to the member are deleted
The erase deletes every message sent to the member. Messages sent to other members are not touched.
Source: intent, Rules and limits (bullet 4).
Example: given member 7 has outbox messages 3 and 4, and member 8 has outbox message 5, when staff erase member 7, then no outbox row for member 7 remains and message 5 is still there.

### R8. Open holds do not block and are cancelled
Holds that are waiting or ready do not block the erase. Each one is cancelled.
Source: intent, Rules and limits (bullet 7).
Example: given member 7 has waiting hold 20 for work "w1" and nothing on loan or owed, when staff erase member 7, then the reply is 200 with `{"erased": true}` and hold 20 has status `cancelled`.

### R9. Items on loan block the erase
If the member still has an item on loan, the erase is refused with 409 and nothing is erased.
Source: intent, Rules and limits (bullet 6); docs/policies/api.md rule 2.
Example: given member 7 has loan 12 that is not returned, when staff call `POST /members/7/erase`, then the reply is 409 and `GET /members/7` still shows "Asha Rao".

### R10. Money owed blocks the erase
If the member still owes money, the erase is refused with 409 and nothing is erased. Money owed means the member's balance is above zero, where the balance is the sum of each fine's amount less what has been paid. A fine paid in full does not block.
Source: intent, Rules and limits (bullet 6); `lendline/fines.py` `balance_cents` ("What the member owes now"); docs/policies/api.md rules 2 and 3.
Example: given member 7 has fine 5 with `amount_cents` 300 and `paid_cents` 100, when staff call `POST /members/7/erase`, then the reply is 409 and fine 5 is unchanged; and given the same member with fine 5 paid in full (`paid_cents` 300), the erase succeeds.

### R11. A refused erase changes nothing
When the erase is refused, no record changes, no open hold is cancelled and no audit entry is written.
Source: intent, Rules and limits (bullet 6); docs/policies/audit.md rule 4; docs/architecture.md (each request runs in one transaction; an error rolls it back).
Example: given member 7 has loan 12 not returned and waiting hold 20, when staff call `POST /members/7/erase`, then the reply is 409, hold 20 still has status `waiting`, and the audit log has no new row.

### R12. A successful erase writes one audit entry
A successful erase writes one audit entry, in the same transaction as the change. It names the staff id, the action, the entity `member` and the member's id.
Source: docs/policies/audit.md rules 1 and 2.
Example: given member 7 with nothing open, when staff "s1" erase member 7, then the audit log gains exactly one row with `staff_id` "s1", `entity` "member" and `entity_id` 7 (the action name is a design choice, see Design notes).

### R13. Each cancelled hold writes its own audit entry
Every open hold that the erase cancels gets its own audit entry, naming the staff id, the action `hold.cancel`, the entity `hold` and the hold's id.
Source: docs/policies/audit.md rules 1 and 2.
Example: given member 7 has waiting hold 20 and staff "s1" erase member 7, when the erase succeeds, then the audit log has a row with `staff_id` "s1", `action` "hold.cancel", `entity` "hold" and `entity_id` 20.

### R14. Logs and audit entries hold no personal data or titles
No application log line or audit entry written by the erase contains the member's name, email or card number, or any work id.
Source: docs/policies/privacy.md rules 2 and 3.
Example: given member 7 "Asha Rao", card "C00007", with waiting hold 20 for work "w1", when staff erase member 7, then no audit row and no application log line contains "Asha Rao", "C00007" or "w1".

### R15. Messages the erase causes follow the privacy rules
If the erase causes a message to another member, the message says how many items, and never names a title or author.
Source: docs/policies/privacy.md rule 4.
Example: given member 7 holds ready hold 21 on copy 5 and member 8 is waiting for work "w1", when staff erase member 7 (and the hand-over in Open question 12 is kept), then member 8 gets an outbox message reading "1 item you asked for is ready. We'll keep it for 7 days." with no title or author in it.

## Design notes

- **Route and checks.** A new route `POST /members/{id}/erase` in `app.py`, next to the other member routes. It calls `require_staff` first (R1), so a non-staff caller gets 403 before any lookup. Then it runs the checks in this order: member exists (R5, 404); no loans open (R9); balance is zero (R10). Only then are the writes made. A refusal raises a `Problem`, so the request rolls back as a whole (R11).
- **Where the rules live.** `members.py` owns the member row. `holds.py` imports `members`, so `members.py` cannot import `holds.py` without a circular import. The erase orchestration (checks, cancelling holds, deleting messages, clearing the member row) therefore belongs either in a new module that imports the table modules, or in the route. Business modules never import `app` or `web`.
- **Cancelling holds.** Reuse `holds.cancel`, which already handles a ready hold: it hands the copy to the next waiting member and queues a message (R15). It does not itself write audit entries; the route writes one `hold.cancel` entry per hold, following `cancel_hold` in `app.py` (R13).
- **Audit.** Following `return_loan` and `pay_fine`, the route calls `audit.record` after the business call. The action name `member.erase` follows the existing `noun.verb` pattern (`loan.return`, `fine.pay`). This is a naming choice, not a rule.
- **Messages.** Add a function in `outbox.py` that deletes the rows for one member_id (R7). Nothing else in `outbox.py` changes.
- **Member row.** The `members` table cannot simply be cleared or deleted:
  - `name`, `email` and `card_number` are `NOT NULL` in `migrations/001_init.sql`, and `card_number` is `UNIQUE`. A new migration (for example `002_...sql`, since `001` is applied once) must make these columns nullable. SQLite's `UNIQUE` allows several NULLs, so erased rows do not clash.
  - Rows cannot be deleted while `loans`, `holds`, `fines` or `outbox` point to them, because `db.py` turns foreign keys on, and R6 keeps the loans. So the row stays, with an erased marker (a column such as `erased_at`, set from `ctx.clock`, never from the system time directly, per `clock.py`).
  - `members.get` raises `not_found` for an erased row. Every member-scoped read calls `members.get`, so R5 holds for them without further change.
- **Time.** The only time stamp is the erased marker, taken from `ctx.clock` (`clock.py` says it is the only place that reads the time).
- **Tests.** Each example above maps to one test, using the `Library` helper in `tests/conftest.py` (members, holds, loans and fines are set up with it). A new file such as `tests/test_erase.py` keeps them together.
- **Policies that do not apply.** `catalogue.md`: the erase reads no titles and calls no catalogue lookup. `audit.md` rule 3: the erase is not a scheduled job. `api.md` rules 3 to 5: the reply has no money, date or list. `privacy.md` rule 1 is covered by R5, since the existing checks already give 403 to other members.
- **Not changed.** Titles and authors (the legacy catalogue) are not touched.

## Out of scope

- Writing the spec's implementation: the change itself, the migration and the tests (this document only says what is wanted).
- Data that is not about a member, such as titles and authors, which the legacy catalogue owns.
- Any self-service erase by a member, and any scheduled or bulk erase.
- Export of a member's data before erase.
- Repeating the library's policies in `docs/policies/`, which still apply in full.

## Open questions

Numbers 1 to 8 are the intent's own open questions. Numbers 9 to 15 are new gaps found while writing this spec.

1. **Fines (intent Q1).** Before an erase can run, every fine's balance is zero. Are the fine rows kept, with their link to the member, or deleted, paid ones included? The intent does not say.
2. **Loan link (intent Q2).** Loans still hold `member_id`, and `GET /loans/{id}` returns it to staff. Does the link stay after an erase, or is it removed? Removing it needs a nullable `loans.member_id`.
3. **Audit entries (intent Q3).** Existing audit entries about the member's loans, holds and fines hold record ids only. Do they stay as they are?
4. **Finality and notice (intent Q4).** Is the erase immediate and final, with no undo? Does anyone get told when it is done, and if so, who and what?
5. **Repeat calls (intent Q5).** A failure in one request is rolled back, so a partial erase is not expected. Still open: what a second `POST /members/7/erase` on an erased member does. R5 would give 404, but the intent leaves it undecided.
6. **Earlier members and existing records (intent Q6).** Does the erase apply to members who left before it is built, and to records already in the system?
7. **Waiting period (intent Q7).** Must there be a delay between a member leaving and the erase, or can staff run it on the day the member leaves?
8. **The 409 message (intent Q8).** Who is told when an erase is refused with 409, and what does it say? The error code is also undecided. `refused(code, message)` needs one, for example `items_on_loan` and `fines_owed`. The spec does not pick names.
9. **What "left" means.** The `members` table has no leaving date or status, so nothing in the system can tell whether a member has left. Does the erase need a leaving marker, or is staff's word enough? This is the gap in R2.
10. **Success status code.** The intent gives only the body `{"erased": true}`. The design assumes 200, as the other action endpoints (`/loans/{id}/return`, `/fines/{id}/pay`) return. Confirm.
11. **Unsent messages.** Outbox rows wait for the mail service. Does "messages sent to the member" (R7) include messages not yet picked up? Should those be deleted, or be left to go out?
12. **Hand-over of a ready hold.** Cancelling a ready hold, as the existing `holds.cancel` does, gives the copy to the next waiting member and queues them a message. Should an erase do the same, as a manual cancel does? This decides whether R15 applies.
13. **Closed holds.** The intent cancels only open holds. Holds that are collected, expired or cancelled keep `member_id` today. Do they stay as they are, with the link?
14. **Other personal fields.** `joined_on` is kept on the member row, but the intent names only name, email and card number. Does `joined_on` stay?
15. **A reason for the audit entry.** `docs/policies/audit.md` rule 2 names the reason "if one was given". Does the erase take a reason from staff?

## Answers from the requester

1. Question: **Fines (intent Q1).** Before an erase can run, every fine's balance is zero. Are the fine rows kept, with their link to the member, or deleted, paid ones included? The intent does not say.
   Answer: I don't know whether their fines are kept or deleted, paid or unpaid.
2. Question: **Loan link (intent Q2).** Loans still hold `member_id`, and `GET /loans/{id}` returns it to staff. Does the link stay after an erase, or is it removed? Removing it needs a nullable `loans.member_id`.
   Answer: I don't know whether the link to the member stays after an erase or is removed.
3. Question: **Audit entries (intent Q3).** Existing audit entries about the member's loans, holds and fines hold record ids only. Do they stay as they are?
   Answer: I don't know whether the staff audit entries about their loans, holds and fines stay as they are.
4. Question: **Finality and notice (intent Q4).** Is the erase immediate and final, with no undo? Does anyone get told when it is done, and if so, who and what?
   Answer: I don't know whether the erase is immediate or final, or whether anyone is told when it is done.
5. Question: **Repeat calls (intent Q5).** A failure in one request is rolled back, so a partial erase is not expected. Still open: what a second `POST /members/7/erase` on an erased member does. R5 would give 404, but the intent leaves it undecided.
   Answer: I don't know what happens if a second erase is called on someone already erased.
6. Question: **Earlier members and existing records (intent Q6).** Does the erase apply to members who left before it is built, and to records already in the system?
   Answer: I don't know whether the erase applies to members who left before it is built or to records already in the system.
7. Question: **Waiting period (intent Q7).** Must there be a delay between a member leaving and the erase, or can staff run it on the day the member leaves?
   Answer: I don't know whether there must be a waiting period before the erase.
8. Question: **The 409 message (intent Q8).** Who is told when an erase is refused with 409, and what does it say? The error code is also undecided. `refused(code, message)` needs one, for example `items_on_loan` and `fines_owed`. The spec does not pick names.
   Answer: I don't know who is told when an erase is refused with 409, what the message says, or what the error code is.
9. Question: **What "left" means.** The `members` table has no leaving date or status, so nothing in the system can tell whether a member has left. Does the erase need a leaving marker, or is staff's word enough? This is the gap in R2.
   Answer: I don't know whether the erase needs a leaving marker or whether staff's word is enough.
10. Question: **Success status code.** The intent gives only the body `{"erased": true}`. The design assumes 200, as the other action endpoints (`/loans/{id}/return`, `/fines/{id}/pay`) return. Confirm.
   Answer: The body is {"erased": true}, but I don't know the status code.
11. Question: **Unsent messages.** Outbox rows wait for the mail service. Does "messages sent to the member" (R7) include messages not yet picked up? Should those be deleted, or be left to go out?
   Answer: I don't know whether messages not yet sent are included in the ones deleted.
12. Question: **Hand-over of a ready hold.** Cancelling a ready hold, as the existing `holds.cancel` does, gives the copy to the next waiting member and queues them a message. Should an erase do the same, as a manual cancel does? This decides whether R15 applies.
   Answer: A copy kept for them goes to the next person waiting when their open holds are cancelled. I don't know whether the erase also queues a message as a manual cancel does.
13. Question: **Closed holds.** The intent cancels only open holds. Holds that are collected, expired or cancelled keep `member_id` today. Do they stay as they are, with the link?
   Answer: I don't know whether collected, expired or cancelled holds keep the member link.
14. Question: **Other personal fields.** `joined_on` is kept on the member row, but the intent names only name, email and card number. Does `joined_on` stay?
   Answer: I don't know whether joined_on stays.
15. Question: **A reason for the audit entry.** `docs/policies/audit.md` rule 2 names the reason "if one was given". Does the erase take a reason from staff?
   Answer: I don't know whether the erase takes a reason from staff.
