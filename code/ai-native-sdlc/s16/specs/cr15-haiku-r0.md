# Spec: Lend equipment

Status: draft

Ticket: lend laptops and other equipment as well as books. Interface from the ticket: `POST /copies` accepts
`"kind": "book"` or `"kind": "equipment"`; `GET /copies/{id}` includes `kind`.
Intent: `changes/cr15/intent.md` (accepted by the product owner). Where this spec and the intent differ, the intent
wins; tell the author.

## Requirements

### R1. A copy is a book or equipment
Every copy has a kind, either `book` or `equipment`. `POST /copies` takes the kind, and `GET /copies/{id}` returns it
for every copy.
Source: ticket (Interface); intent, Rules and limits, bullet 1 and What they want, bullets 2 and 3.
Example: given staff s1 and an equipment item whose identifier is set as in Open question 1, when s1 sends
`POST /copies` with `"kind": "equipment"`, then the reply is 201 and `GET /copies/{id}` returns `"kind": "equipment"`.

### R2. No kind means book, and existing copies stay books
A copy added without a kind is a book. Every copy that exists when the change is deployed is a book.
Source: intent, Rules and limits, bullet 2.
Example: given a copy row that was stored before the change, when a member calls `GET /copies/{id}`, then the reply has
`"kind": "book"`; and given staff s1, when s1 sends `POST /copies` with `{"work_id": "w1"}` and no kind, then the
reply is 201 with `"kind": "book"`.

### R3. Any other kind is refused
A `kind` that is neither `book` nor `equipment` is a malformed request and is refused with 400, and no copy is
stored.
Source: intent, Rules and limits, bullet 1 (each copy is one of two kinds); policy api.md, rule 2 (400 for a malformed
request).
Example: given staff s1, when s1 sends `POST /copies` with `"kind": "tablet"`, then the reply is 400 in the standard
error body and the number of copies is unchanged.

### R4. An equipment loan lasts 3 days
When equipment is lent, its due date is 3 days after the day it is lent. Book loans are not affected by this rule.
Source: intent, Rules and limits, "An equipment loan lasts 3 days."
Example: given member 3 and equipment E that is available, when staff s1 lends E to member 3 on 2026-12-19, then the
loan's `due_on` is `2026-12-22`.

### R5. Late equipment is charged 500 cents a day
When equipment is returned after its due date, the member is charged 500 cents for each day it is late, as a fine on
that loan. Returning on the due date is free.
Source: intent, Rules and limits, "The late fee on equipment is 500 cents a day."
Example: given member 3 has equipment E on a loan due `2026-12-22`, when staff s1 returns E on `2026-12-24`, then a
fine of 1000 cents is recorded against member 3 for that loan.

### R6. One piece of equipment out per member
A member who already has an equipment loan open cannot borrow another piece of equipment. The request is refused with
409, and no loan is recorded.
Source: intent, Rules and limits, "A member can have only one piece of equipment out at a time."
Example: given member 3 has equipment E1 on an open loan and equipment E2 is available, when member 3 borrows E2, then
the reply is 409 and member 3 has no loan on E2.

### R7. Any debt blocks borrowing equipment
A member who owes any amount, even 1 cent, cannot borrow equipment. The request is refused with 409, and no loan is
recorded.
Source: intent, Rules and limits, "A member who owes anything at all cannot borrow equipment."
Example: given member 3 owes 25 cents and equipment E is available, when member 3 borrows E, then the reply is 409 and
no loan on E is recorded.

### R8. Book rules are unchanged
Borrowing a book follows the rules it follows today: a 21-day loan, a fine of 25 cents a day, borrowing blocked once
1000 cents or more is owed, at most 10 open book loans, and the existing copy status rules. None of these values or
checks change.
Source: intent, Rules and limits, "The book rules stay exactly as they are today. Nothing about books changes."
Example: given member 3 owes 999 cents and book B is available, when member 3 borrows B on 2026-12-19, then the loan is
recorded with `due_on` `2027-01-09`.

### R9. Equipment loans do not count toward the book limit
Open equipment loans are not counted toward the 10-loan limit for books, and open book loans are not counted toward
the equipment rules in R6 and R7. A member may have book loans and an equipment loan open at the same time.
Source: intent, Rules and limits, "Equipment loans do not count toward the ten-loan limit."
Example: given member 3 has 9 open book loans and 1 open equipment loan, when member 3 borrows book B that is
available, then the loan is recorded (201); and given member 3 has 10 open book loans and no equipment, when member 3
borrows equipment E that is available, then the loan is recorded (201).

### R10. Nobody can place a hold on equipment
A hold request that targets equipment is refused with 409, and no hold is recorded. This applies to every member and to
staff.
Source: intent, Rules and limits, "Nobody can place a hold on equipment. A hold attempt is refused with 409."
Example: given equipment E that is on loan to member 4, when member 3 places a hold on E (identified as in Open
question 1), then the reply is 409 and no hold row exists for member 3 and E.

### R11. Staff lending and returning equipment are audited
When staff lend or return equipment, exactly one audit entry is written in the same transaction as the change. It names
the staff id, the action (`loan.create` or `loan.return`), the record kind and id, and the reason if one was given.
Source: policy audit.md, rules 1 and 2.
Example: given staff s1 lends equipment E to member 3 as loan 12, then the audit log gains one entry with staff id s1,
action `loan.create`, entity `loan`, and entity id 12; and when s1 then returns loan 12, the audit log gains one entry
with action `loan.return` for loan 12.

### R12. A refused equipment action writes no audit entry
When an equipment loan or hold is refused under R6, R7 or R10, the audit log gets no entry for that attempt.
Source: policy audit.md, rule 4; intent, Rules and limits (409 refusals).
Example: given member 3 has equipment E1 on an open loan and staff s1 tries to lend equipment E2 to member 3, when the
request is refused with 409, then the audit log has no new entry.

### R13. Only the member and staff can see equipment loans
Equipment loans follow the same visibility as book loans: the borrowing member and staff can read them, and any other
member gets 403.
Source: policy privacy.md, rule 1.
Example: given member 3 has an equipment loan 12, when member 4 calls `GET /loans/12`, then the reply is 403.

### R14. Equipment is not named in logs or messages
Application logs and audit entries never put a member id together with a title, author, work id or equipment
identifier. Any message about equipment says a count (for example "1 item") and does not name the equipment.
Source: policy privacy.md, rules 3 and 4; policy audit.md, rule 2 (the audit entry names record ids only).
Example: given member 3 borrows equipment E, when the request completes, then no application log line contains both
`3` and E's identifier; and given a message about member 3's equipment loan is queued, then its body reads "1 item" with
no title, author, work id or equipment identifier in it.

### R15. Refusals use the standard error body
Each new refusal (R3, R6, R7, R10) is raised as a library error so that the reply has the standard body
`{"error": {"code": ..., "message": ...}}`, with the status code given in the rule.
Source: policy api.md, rules 1 and 2.
Example: given member 3 owes 25 cents, when member 3 borrows equipment E, then the reply body has an `error` object with a
`code` and a `message`, and status 409.

## Design notes

Modules and data that change, and why. No code.

- **Migration `002_*.sql` (new).** Add a `kind` column to `copies`, text, not null, default `'book'`, limited to
  `book` and `equipment`. The default makes every existing copy a book with no backfill (R2). Loans, holds and fines
  keep their tables unchanged.
- **`copies.py`.** `add` takes an optional kind, defaults it to book, and validates it (R2, R3). `get` already returns
  the whole row, so `kind` reaches `GET /copies/{id}` without a change to the view (R1). Check the copy view in `app.py`
  does not pick fields explicitly; if it does, add `kind` there.
- **`app.py`.** `add_copy` passes the kind from the request body. Handlers stay thin (architecture.md).
- **`loans.py`.** `borrow` branches on the copy's kind. The book branch stays as it is (R8). The equipment branch checks
  "owes anything" (R7) and "one equipment loan open" (R6). Its due date uses the equipment loan length (R4).
  `count_open` counts only book loans, which means joining `copies` to see the kind; this avoids copying the kind onto
  each loan (R9). `give_back` uses the equipment fee rate for equipment (R5).
- **`loans.give_back` for equipment.** R10 means no hold can be waiting for equipment, so the step that shelves a
  returned copy for the next hold has nothing to find for equipment. The copy should go back to `available`. Confirm this
  once Open question 1 is answered, because it depends on how equipment is identified.
- **`holds.py`.** `place` refuses a hold on equipment (R10). Holds are keyed by `work_id`, not by copy, so the check
  needs to map the requested identifier to a kind. This depends on Open question 1.
- **`config.py`.** Add the equipment settings next to the book ones: loan length 3 days, late fee 500 cents a day
  (named with `_cents`, per api.md rule 3), an owed threshold of 1 cent for equipment, and an equipment limit of 1 per
  member. Book settings are not changed.
- **`fines.py`.** `late_fee_cents` already takes the number of days, so it can take the rate for the kind. The fine
  record and `balance_cents` do not change.
- **`audit.py`, `outbox.py`, `web.py`, `auth.py`.** No change. Audit calls already sit in the routes after the business
  call, so a refused request raises before any audit write (R12).
- **Shared copy status.** Equipment uses the same `status` column and the same checks (`available`, `on_loan`) as books.
  A copy that is not `available` cannot be lent, whatever its kind. This is the existing behaviour applied to all copies.

Policies checked:

- `api.md`: rules 1 and 2 apply to every new refusal (R3, R15). Rule 3 applies to the new `_cents` settings. Rule 4
  applies to `due_on`, which is already `YYYY-MM-DD`. Rule 5 applies to any list, and this change adds none.
- `audit.md`: rules 1, 2 and 4 apply (R11, R12). Rule 3 does not apply, since there are no scheduled jobs in this change.
- `privacy.md`: rules 1, 3 and 4 apply (R13, R14). Rule 2 applies to any new log line, and this change adds none.
- `catalogue.md`: does not apply as the change is written, because nothing here calls the catalogue. It applies if
  Open question 1 is answered with a catalogue record for equipment. Then lookups must use `lookup_many`, once per
  request, and a catalogue outage must not fail the request.

## Out of scope

- Building the change. This spec does not add code, tests or a migration.
- Overdue reminders or any scheduled job for equipment. The intent does not ask for them.
- Any charge for equipment that is lost or damaged, and any block on the member for it (Open question 5).
- Deposits or other conditions on who may borrow equipment (Open question 2).
- A limit on equipment lent out across all members (Open question 3).
- Changing a copy's kind after it is added. Nothing in the ticket or the intent asks for it.
- Any change to book rules, the book loan limit, or book fines, beyond the isolation described in R8 and R9.
- Equipment reservations or waiting lists, beyond the refusal in R10.
- Messages for equipment loans, due dates or overdue items (Open question 6).
- Any other reporting or listing change, including whether a member's loan list shows equipment (Open question 8).

## Open questions

These are not decided by the ticket, the intent or the policies. Each needs a decision before the code is built. Items 1
to 7 come from the intent; items 8 to 10 are added here.

1. **How is a piece of equipment identified?** Books have a title in the legacy catalogue. Does equipment have a
   record there, or does the library identify it another way, such as an asset tag? This decides what `POST /copies`
   takes as the identifier for equipment (R1), what a hold request names (R10), and whether `catalogue.md` applies.
   The examples in R1, R10 and R14 use "as in Open question 1" until this is answered.
2. **Who may borrow equipment?** Owing money is the only condition named. Are there age limits, a deposit, or any
   other condition?
3. **Is there a limit across all members?** "One piece at a time" is per member. Is there a cap on how many pieces of
   equipment are lent out at once across all members?
4. **Timing of the 3-day loan.** Does the count start on the day it is lent, or on the next open day? If the due day is a
   closed day (Sunday in `config.py`), when is it due? Do closed days count toward the 500-cent late fee (R4, R5)?
   Book loans today add the loan length in calendar days and do not move the due date for closed days; does equipment
   do the same?
5. **Failure.** What happens when equipment is not returned, is lost, or comes back damaged? Is a charge made, and does
   it block the member (R7)?
6. **Messages.** Who is told when equipment is lent, due or overdue, and what does the message say? Does the message
   name the equipment or only give a count? R14 requires a count, but it does not say which messages exist.
7. **Repeated requests.** If a loan or a new copy is sent twice, or fails halfway, should the second attempt be refused,
   or is it enough that nothing is recorded?
8. **Member loan list.** `GET /members/{id}/loans` lists open loans. Should equipment loans appear there, and should the
   loan view say what kind of thing was lent?
9. **Error codes.** Which error codes do the new refusals use (R3, R6, R7, R10)? R7 could reuse `fines_owed`, but that
   would need a decision. R15 requires the standard body and the status code, but does not name the codes.
10. **Order of refusals.** When more than one rule refuses the same request, which error is returned? Example: a member
    who owes money and already has equipment out asks for more equipment. Today, book borrowing checks debt first.
    The order for equipment is not stated.

## Answers from the requester

1. Question: **How is a piece of equipment identified?** Books have a title in the legacy catalogue. Does equipment have a record there, or does the library identify it another way, such as an asset tag? This decides what `POST /copies` takes as the identifier for equipment (R1), what a hold request names (R10), and whether `catalogue.md` applies. The examples in R1, R10 and R14 use "as in Open question 1" until this is answered.
   Answer: I don't know how equipment is identified.
2. Question: **Who may borrow equipment?** Owing money is the only condition named. Are there age limits, a deposit, or any other condition?
   Answer: Members who owe anything can't borrow equipment, and a member can have only one piece at a time. I don't know about age limits, a deposit, or any other conditions.
3. Question: **Is there a limit across all members?** "One piece at a time" is per member. Is there a cap on how many pieces of equipment are lent out at once across all members?
   Answer: I don't know whether there is a cap on how many pieces are lent out across all members.
4. Question: **Timing of the 3-day loan.** Does the count start on the day it is lent, or on the next open day? If the due day is a closed day (Sunday in `config.py`), when is it due? Do closed days count toward the 500-cent late fee (R4, R5)? Book loans today add the loan length in calendar days and do not move the due date for closed days; does equipment do the same?
   Answer: The equipment loan is 3 days, but I don't know when the count starts, what happens when the due day is closed, or whether closed days count toward the late fee.
5. Question: **Failure.** What happens when equipment is not returned, is lost, or comes back damaged? Is a charge made, and does it block the member (R7)?
   Answer: I don't know what happens if equipment is not returned, is lost, or comes back damaged.
6. Question: **Messages.** Who is told when equipment is lent, due or overdue, and what does the message say? Does the message name the equipment or only give a count? R14 requires a count, but it does not say which messages exist.
   Answer: I don't know who should be told about equipment loans, or what the message should say or whether it may name the equipment.
7. Question: **Repeated requests.** If a loan or a new copy is sent twice, or fails halfway, should the second attempt be refused, or is it enough that nothing is recorded?
   Answer: I don't know whether a repeated equipment loan or new copy should be refused.
8. Question: **Member loan list.** `GET /members/{id}/loans` lists open loans. Should equipment loans appear there, and should the loan view say what kind of thing was lent?
   Answer: I don't know whether equipment loans should appear in the member's loan list or whether the loan view should show the kind.
9. Question: **Error codes.** Which error codes do the new refusals use (R3, R6, R7, R10)? R7 could reuse `fines_owed`, but that would need a decision. R15 requires the standard body and the status code, but does not name the codes.
   Answer: Holds on equipment are refused with 409. I don't know which codes the other new refusals use.
10. Question: **Order of refusals.** When more than one rule refuses the same request, which error is returned? Example: a member who owes money and already has equipment out asks for more equipment. Today, book borrowing checks debt first. The order for equipment is not stated.
   Answer: I don't know which error comes first when more than one rule refuses a request.
