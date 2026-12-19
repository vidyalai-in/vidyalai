# Spec: Delete a member's data

Status: draft

Ticket: "Delete a member's data". Interface: `POST /members/{id}/erase` returns `{"erased": true}`.
Intent: `changes/cr13/intent.md` (accepted by the product owner). The intent's rules are its "Rules and limits"
bullets, numbered here in the order they appear. Policy rules are cited as `docs/policies/<file>` rule number.

## Requirements

### R1. Only staff can start an erasure
Only a member of staff may erase a member. Any other caller, including the member being erased, gets 403 and nothing
changes. A request with no sign-in headers also gets 403.
Source: intent, "Rules and limits" bullet 1; `docs/policies/api.md` rule 2 (403 for the wrong caller); `lendline/auth.py`
(`require_staff`, `caller`).
Example: given member 5 signed in with their own member id 5, when they `POST /members/5/erase`, then the reply is 403 and
member 5's record is unchanged.

### R2. Unknown member gives 404
Erasing a member id that does not exist gives 404 with code `not_found`, and nothing changes.
Source: `docs/policies/api.md` rule 2 (404 for something that doesn't exist).
Example: given no member 99, when staff `POST /members/99/erase`, then the reply is 404 with error code `not_found`.

### R3. Open loans refuse the erasure
If the member has any loan that has not been returned, the erasure is refused with 409 and nothing changes. The intent
names no exception to this rule.
Source: intent, "Rules and limits" bullet 2; `docs/policies/api.md` rule 2 (409 when a library rule refuses).
Example: given member 5 with loan 9 that has no `returned_at`, when staff `POST /members/5/erase`, then the reply is 409
and member 5's name is still set.

### R4. Money owed refuses the erasure
If the member owes any money (fine amounts minus amounts paid, summed, is above zero), the erasure is refused with 409
and nothing changes. A member whose fines are all paid in full is not refused.
Source: intent, "Rules and limits" bullet 2; `docs/policies/api.md` rule 2; `lendline/fines.py` `balance_cents`.
Example: given member 5 with fine 1 of 300 cents and 0 paid, when staff erase member 5, then the reply is 409 and fine 1
is unchanged; and given the same fine with 300 paid, when staff erase member 5, then the reply is not 409.

### R5. Holds do not block the erasure
An open hold does not refuse the erasure. Open means `waiting` or `ready`, the statuses `holds.OPEN` counts.
Source: intent, "Rules and limits" bullet 3 (a waiting hold does not block) and "What they want" (open holds are
cancelled); `lendline/holds.py` `OPEN`.
Example: given member 5 with waiting hold 7 on work "w-42" and no loans or fines, when staff erase member 5, then the
reply body is `{"erased": true}`.

### R6. Open holds are cancelled
Every open hold of the member ends with status `cancelled`. A cancelled ready hold releases its copy the same way a
cancel does today: the copy goes to the next waiting hold on that work, or becomes `available`.
Source: intent, "Rules and limits" bullet 7 and "What they want"; `lendline/holds.py` `cancel` and `shelve`.
Example: given member 5 with ready hold 7 on copy 3 (work "w-42") and no other hold on "w-42", when staff erase member 5,
then hold 7 has status `cancelled` and copy 3 has status `available`.

### R7. Name, email address and card number are removed
The erasure removes the member's name, email address and card number. No field of the member's record keeps those values.
Source: intent, "Rules and limits" bullet 4.
Example: given member 5 with name "Ada Lovelace", email "ada@example.org" and card number "C-1001", when staff erase member 5,
then no column of member 5 holds "Ada Lovelace", "ada@example.org" or "C-1001".

### R8. Messages to the member are deleted
Every outbox row addressed to the member is deleted. Outbox rows for other members are not changed.
Source: intent, "Rules and limits" bullet 5; `lendline/outbox.py` and `001_init.sql` (`outbox.member_id`).
Example: given member 5 with two outbox rows and member 6 with one, when staff erase member 5, then the outbox has one row,
and it is addressed to member 6.

### R9. Loan records are kept
The member's loan records are not deleted or changed by the erasure. They keep the member id they point to.
Source: intent, "Rules and limits" bullet 6 (kept for statistics).
Example: given member 5 with loan 9 that was returned on 2026-11-01, when staff erase member 5, then loan 9 still exists
with the same member id, copy id, `borrowed_at`, `due_on` and `returned_at`.

### R10. Kept loan records stay protected
A kept loan record of an erased member can be read only by staff or by the member it belongs to. Any other member gets 403.
Source: `docs/policies/privacy.md` rule 1; `lendline/app.py` `show_loan` (`require_self_or_staff`).
Example: given erased member 5 with kept loan 9, when member 6 calls `GET /loans/9`, then the reply is 403.

### R11. The erased member's page gives 404
After an erasure, `GET /members/{id}` for that member gives 404 with code `not_found`.
Source: intent, "Rules and limits" bullet 8 and "What they want".
Example: given member 5 has been erased, when staff call `GET /members/5`, then the reply is 404 with error code `not_found`.

### R12. Successful erasure replies with the ticket body
When the erasure succeeds, the reply body is `{"erased": true}`.
Source: ticket, "Interface".
Example: given member 5 with no loans, fines or holds, when staff `POST /members/5/erase`, then the reply body is `{"erased": true}`.

### R13. Erasure writes one audit entry
A successful erasure writes one audit entry, in the same transaction, that names the staff id, the record kind `member`
and the member id.
Source: `docs/policies/audit.md` rules 1 and 2.
Example: given staff s1 and member 5 with no open holds, when s1 erases member 5, then the audit log gains exactly one entry
with staff id s1, entity `member` and entity id 5.

### R14. Each cancelled hold writes one audit entry
For each open hold the erasure cancels, one audit entry is written, in the same transaction, with the staff id, action
`hold.cancel`, entity `hold` and that hold's id. This is the same entry the existing cancel route writes.
Source: `docs/policies/audit.md` rules 1 and 2; `lendline/app.py` `cancel_hold`.
Example: given staff s1 and member 5 with waiting hold 7, when s1 erases member 5, then the audit log gains an entry with staff
id s1, action `hold.cancel`, entity `hold`, entity id 7, in addition to the entry from R13.

### R15. A refused or failed request writes nothing
When the erasure is refused (403, 404 or 409), it changes no row and writes no audit entry.
Source: `docs/policies/audit.md` rule 4; `docs/policies/api.md` rule 2.
Example: given member 5 with an open loan, when staff erase member 5, then the reply is 409, the audit log has no new entry
and member 5's name is still set.

### R16. The erasure is all or nothing
All the changes of one erasure happen in one request transaction. If any step fails, none of them is kept.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back.").
Example: given member 5 with waiting hold 7, and a failure injected after the hold is cancelled, when staff erase member 5,
then member 5's name is still set and hold 7 is still `waiting`.

### R17. No personal data in the application log
The erasure does not write a member's name, email address or card number to the application log. Member ids may be written.
Source: `docs/policies/privacy.md` rule 2.
Example: given member 5 with name "Ada Lovelace", email "ada@example.org" and card number "C-1001", when staff erase member 5,
then no application log line contains "Ada Lovelace", "ada@example.org" or "C-1001".

### R18. No titles next to a member id in logs or audit
No application log line and no audit entry that names a member id also names a title, an author or a work id.
Source: `docs/policies/privacy.md` rule 3; `docs/policies/audit.md` rule 2.
Example: given member 5 with waiting hold 7 on work "w-42", when staff erase member 5, then no application log line and no
audit entry contains "w-42".

### R19. Messages queued by the erasure carry no titles
Any message the erasure queues is worded in counts, such as "1 item", and never contains a title, an author or a work id.
Source: `docs/policies/privacy.md` rule 4.
Example: given member 5 with ready hold 7 on copy 3 (work "w-42"), and member 6 with waiting hold 8 on "w-42", when staff erase
member 5, then member 6 gets one new outbox row whose body starts with "1 item" and does not contain "w-42".

## Design notes

Modules and data that change, and why. No code.

- **Route.** Add `POST /members/{id}/erase` to `routes()` in `lendline/app.py`. The handler stays thin, as
  `docs/architecture.md` asks: read the caller, call `require_staff`, call one erasure function, return `{"erased": True}`.
  Put `require_staff` before the member lookup, as the other staff-only routes do (`return_loan`, `pay_fine`), so a member
  asking about an unknown id gets 403, not 404.
- **Business logic.** I'd put it in a new module, `lendline/erasure.py`, not in `members.py`. `loans.py` and `holds.py`
  already import `members.py`, so `members.py` importing loans, holds, fines, outbox and audit would create an import
  cycle. The new module calls the existing functions: `loans.count_open` (R3), `fines.balance_cents` (R4),
  `holds.for_member` and `holds.cancel` (R5, R6), `outbox` deletion (R8), `audit.record` (R13, R14).
  This is my choice, not a rule from the docs; the product owner or the platform lead can redirect it.
- **Order inside the erasure.** Caller check, then member lookup (404), then the two refusals (409), then the writes. Refusals
  come before any write, so a refusal leaves nothing behind (R15). The writes are: cancel open holds, delete outbox rows,
  clear the member's fields, write audit entries. The request transaction in `app.py` covers all of them (R16).
- **Data: the member row stays.** `loans`, `holds`, `fines` and `outbox` have foreign keys to `members(id)`, and foreign keys
  are on (`db.connect`). Loans are kept (R9), so the member row cannot be deleted. It stays with its id. Its name, email and
  card number are cleared, so that no personal data is left in it (R7).
- **Schema (new migration, not an edit to `001_init.sql`).** `name`, `email` and `card_number` are `NOT NULL`, and
  `card_number` is `UNIQUE`. Two ways to clear them:
  1. Write placeholder values: `''` for name and email, and a value that cannot be a card number, such as `erased-<id>`, for
     card number. No table rebuild is needed. This is my recommendation.
  2. Make the columns nullable. SQLite cannot drop `NOT NULL` with `ALTER TABLE`, so this needs a table rebuild while foreign
     keys point at `members`, which is risky.
  Either way, add a column such as `erased_at TEXT` (`ALTER TABLE ... ADD COLUMN`) to mark erased members. The marker is needed
  for R11.
- **404 after erasure (R11).** `members.get` is the one lookup that every member route uses (`show_member`, the member's
  loans, holds and fines lists, `borrow`, `place`). If it treats an erased member as missing, the page and those routes all give
  404. That is a side effect to confirm, see open questions.
- **Holds.** `holds.cancel` on a `ready` hold calls `shelve`. That gives the copy to the next waiting hold, and that hold's
  member gets the existing "1 item ... is ready" message (R19 is met by the existing wording). The copy becomes `available`
  when nobody is waiting.
- **Money.** "Owes money" is read as balance above zero (R4). Do not reuse `config.block_at_cents`: that is the loan-block
  threshold, not the erasure rule.
- **Audit.** Use `audit.record`, which takes its time from `ctx.clock`. `clock.py` is the only place that reads the time
  (`docs/architecture.md`), so the erasure must not call `datetime.now` itself.
- **Logs.** The erasure code writes no log lines of its own. The existing error path logs only method and path, which hold the
  member id (`app.py`), so it complies with R17 and R18.
- **Catalogue.** The erasure reads no titles, so it does not call the catalogue and `docs/policies/catalogue.md` does not apply.
- **Policies checked.** `api.md` (R1, R2, R3, R4, R12, R15), `audit.md` (R13, R14, R15), `privacy.md` (R10, R17, R18, R19),
  `catalogue.md` (not applicable). `architecture.md` (R16, and the handler and clock rules above).
- **Tests.** Each Example above can become a test. The existing tests in `tests/test_api.py` use a `lib` fixture with helpers for
  members and loans; the examples fit a new `tests/test_erasure.py` built on the same fixture.

## Out of scope

The intent names no out-of-scope items. These are proposed boundaries for the product owner to confirm:

- Sending messages. Outbox rows are picked up by the mail service (`docs/architecture.md`); this change deletes and queues rows,
  and sends nothing.
- Scheduled erasure. Erasure is done by staff at the desk ("staff delete their data at the desk", intent). No `/jobs` entry.
- Sign-in. The gateway sets the `x-staff-id` and `x-member-id` headers (`lendline/auth.py`); this change does not alter them.
- Exporting a member's data before erasure.
- Changing the statistics reports that use the kept loan records.

## Open questions

Not decided by the ticket, the intent or the policies. Nothing here has been assumed in a requirement above.

1. **Fines.** Are the member's fine records kept or deleted? They refer to the member and to loans. (Intent, open question.)
2. **Audit entries about the member.** Are existing audit entries about the member's loans, holds or fines kept or deleted? (Intent, open question.)
3. **Undo.** Can an erasure be undone? (Intent, open question.)
4. **Timing.** Does the erasure take effect as soon as staff ask, or from a date counted from something, such as the last loan
   being returned? Can it be asked for on a day when the library is closed? `config.py` has `closed_weekdays` and `closed_dates`,
   but the intent does not say whether they apply. (Intent, open question.)
5. **Notification.** Is anyone told that the data was deleted, or that an erasure was refused? If so, what should the message say
   or show? (Intent, open question.)
6. **Re-joining.** Can a person whose data was erased join again later with the same name, email address or card number?
   (Intent, open question.) This depends on how the card number is cleared (see design notes).
7. **Repeat and failure responses.** What does the caller get when an erasure is asked for twice? The intent leaves this open.
   The current code would give 404 on a second call, because the member is no longer found after R11. Is that what the product
   owner wants? What the caller gets after a failure is also open; R16 only fixes that nothing is kept. (Intent, open question.)
8. **Success status code.** The ticket gives the reply body but not the status code. Existing action routes (`return`, `pay`)
   reply 200. Should this one?
9. **Refusal codes.** Refusals need error codes (R3, R4). The ticket names none. Which codes should they have?
10. **Joined date.** The member record has `joined_on`. Is it kept or cleared? The intent names only name, email address and card
    number.
11. **Queued messages.** The intent says "messages sent to them" are deleted. Are messages still waiting in the outbox, not yet
    picked up by the mail service, deleted too?
12. **Ready holds.** The intent says a waiting hold does not block (R5). It says nothing about a ready hold, where the copy is
    already on the shelf. This spec reads the blocking list as loans and money only, so ready holds do not block. Confirm this.
13. **Kept loans and statistics.** The loan records keep the member id they point to. Should that link stay, or should the loans be
    made anonymous? Who uses these records for statistics is not named. (Intent: "the ticket does not name them.")
14. **Sub-lists.** The intent names only the member's page as giving 404 (R11). Should the member's loans, holds and fines lists
    also give 404 after erasure? The design notes assume they will, because they share the lookup.
15. **Audit action name.** What is the action name for the erasure's own audit entry (R13)? The existing names are
    `loan.create`, `loan.return`, `hold.create`, `hold.cancel` and `fine.pay`. A name such as `member.erase` would fit, but the
    product owner or the head of lending should choose.

## Answers from the requester

1. Question: **Fines.** Are the member's fine records kept or deleted? They refer to the member and to loans. (Intent, open question.)
   Answer: I don't know whether fine records are kept or deleted.
2. Question: **Audit entries about the member.** Are existing audit entries about the member's loans, holds or fines kept or deleted? (Intent, open question.)
   Answer: I don't know whether existing audit entries about their loans, holds or fines are kept or deleted.
3. Question: **Undo.** Can an erasure be undone? (Intent, open question.)
   Answer: I don't know whether an erasure can be undone.
4. Question: **Timing.** Does the erasure take effect as soon as staff ask, or from a date counted from something, such as the last loan being returned? Can it be asked for on a day when the library is closed? `config.py` has `closed_weekdays` and `closed_dates`, but the intent does not say whether they apply. (Intent, open question.)
   Answer: I don't know whether it takes effect as soon as staff ask, or whether it can be asked for on a day the library is closed.
5. Question: **Notification.** Is anyone told that the data was deleted, or that an erasure was refused? If so, what should the message say or show? (Intent, open question.)
   Answer: I don't know whether anyone is told about the erasure or a refusal, or what it would say.
6. Question: **Re-joining.** Can a person whose data was erased join again later with the same name, email address or card number? (Intent, open question.) This depends on how the card number is cleared (see design notes).
   Answer: I don't know whether a person whose data was erased can join again with the same name, email address or card number.
7. Question: **Repeat and failure responses.** What does the caller get when an erasure is asked for twice? The intent leaves this open. The current code would give 404 on a second call, because the member is no longer found after R11. Is that what the product owner wants? What the caller gets after a failure is also open; R16 only fixes that nothing is kept. (Intent, open question.)
   Answer: I don't know what the caller gets if the erasure is asked for twice or if it fails partway.
8. Question: **Success status code.** The ticket gives the reply body but not the status code. Existing action routes (`return`, `pay`) reply 200. Should this one?
   Answer: I don't know whether the success response should be 200 or another status code.
9. Question: **Refusal codes.** Refusals need error codes (R3, R4). The ticket names none. Which codes should they have?
   Answer: Refusals return 409 when they have items on loan or owe money. I don't know which error codes they should have.
10. Question: **Joined date.** The member record has `joined_on`. Is it kept or cleared? The intent names only name, email address and card number.
   Answer: I don't know whether their joined date is kept or cleared.
11. Question: **Queued messages.** The intent says "messages sent to them" are deleted. Are messages still waiting in the outbox, not yet picked up by the mail service, deleted too?
   Answer: Messages we sent them are deleted too. I don't know about messages still waiting in the outbox.
12. Question: **Ready holds.** The intent says a waiting hold does not block (R5). It says nothing about a ready hold, where the copy is already on the shelf. This spec reads the blocking list as loans and money only, so ready holds do not block. Confirm this.
   Answer: Yes. Only items on loan and money owed block a deletion, so a ready hold does not.
13. Question: **Kept loans and statistics.** The loan records keep the member id they point to. Should that link stay, or should the loans be made anonymous? Who uses these records for statistics is not named. (Intent: "the ticket does not name them.")
   Answer: Loan records stay for statistics. I don't know whether the link to the member should stay or the loans should be made anonymous.
14. Question: **Sub-lists.** The intent names only the member's page as giving 404 (R11). Should the member's loans, holds and fines lists also give 404 after erasure? The design notes assume they will, because they share the lookup.
   Answer: The member page gives 404 after deletion. I don't know whether their loans, holds or fines lists should also give 404.
15. Question: **Audit action name.** What is the action name for the erasure's own audit entry (R13)? The existing names are `loan.create`, `loan.return`, `hold.create`, `hold.cancel` and `fine.pay`. A name such as `member.erase` would fit, but the product owner or the head of lending should choose.
   Answer: I don't know what the audit action name for the erasure should be.
