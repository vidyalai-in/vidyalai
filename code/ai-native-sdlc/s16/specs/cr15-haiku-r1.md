# Spec: Lend equipment

Status: draft

## Requirements

### R1. Equipment is lent as well as books
The library lends laptops and other equipment as well as books. An equipment copy is borrowed through the same loan request that books use, subject to the equipment rules below.
Source: intent, Rules and limits, bullet 1; intent, Rules and limits, bullet 9 (members can borrow equipment)
Example: given a member with no open loans and an available equipment copy, when the member borrows that copy, then the loan is created (201) and the copy shows status "on_loan".

### R2. Adding a copy needs a kind of book or equipment
Every copy is either a book or equipment. Adding a copy without a kind, or with any kind other than "book" or "equipment", is refused with 400 and no copy is created.
Source: ticket, Interface (POST /copies accepts "kind": "book" or "equipment"); intent, Rules and limits, bullet 2; intent, What they want, bullet 2; docs/policies/api.md, rule 2 (400 for a malformed request) and rule 1 (standard error body)
Example: given a staff member, when they POST a copy with kind "tablet", then the response is 400 with error code "bad_request" and no copy is created.

### R3. Kind is shown when a copy is looked up
A lookup of a copy includes its kind.
Source: ticket, Interface (GET /copies/{id} includes kind); intent, What they want, bullet 3
Example: given an equipment copy added by staff, when a signed-in member gets /copies/{id} for it, then the response has kind "equipment".

### R4. Only staff add copies
Only a member of staff can add an equipment copy. A member who tries is refused with 403 and no copy is created.
Source: intent, Rules and limits, bullet 9 (staff can add equipment); docs/policies/api.md, rule 2 (403 for the wrong caller); app.py add_copy, which already requires staff
Example: given a member signed in, when they POST a copy with kind "equipment", then the response is 403 and no copy is created.

### R5. An equipment loan is due 3 days after it is borrowed
An equipment loan's due date is the day it was borrowed plus 3 days, written as YYYY-MM-DD.
Source: intent, Rules and limits, bullet 3; docs/policies/api.md, rule 4 (dates are YYYY-MM-DD)
Example: given a member and an available equipment copy, when the member borrows it on 2026-10-05, then the loan's due_on is "2026-10-08".

### R6. A book loan is due 21 days after it is borrowed
A book loan's due date is the day it was borrowed plus 21 days. This is unchanged.
Source: intent, Rules and limits, bullet 3
Example: given a member and an available book copy, when the member borrows it on 2026-10-05, then the loan's due_on is "2026-10-26".

### R7. Late equipment costs 500 cents a day
When a piece of equipment is returned after its due date, the member is charged 500 cents for each day it was late.
Source: intent, Rules and limits, bullet 4
Example: given an equipment loan due on 2026-10-08, when staff return it on 2026-10-10, then the member owes 1000 cents.

### R8. A late book costs 25 cents a day
When a book is returned after its due date, the member is charged 25 cents for each day it was late. This is unchanged.
Source: intent, Rules and limits, bullet 4
Example: given a book loan due on 2026-10-26, when staff return it on 2026-10-29, then the member owes 75 cents.

### R9. A member who owes anything cannot borrow equipment
A member who owes any amount at all cannot borrow equipment. Fines for books count toward this.
Source: intent, Rules and limits, bullet 5
Example: given a member who owes 75 cents from a late book, when the member borrows an available equipment copy, then the request is refused with 409 and no loan is created.

### R10. Books are blocked from 1000 cents owed
A member can borrow a book unless they owe 1000 cents or more.
Source: intent, Rules and limits, bullet 5 (the block for books starts at 1000 cents); config.py, block_at_cents
Example: given a member who owes 999 cents, when the member borrows an available book copy, then the loan is created (201).

### R11. Equipment loans don't count toward the 10-loan limit
The limit of 10 open loans counts book loans only. Open equipment loans are not counted.
Source: intent, Rules and limits, bullet 6; config.py, max_loans
Example: given a member with 10 open book loans and no equipment, when the member borrows an available equipment copy, then the loan is created (201).

### R12. One piece of equipment on loan at a time
A member can have only one piece of equipment on loan at a time. Borrowing a second piece while one is open is refused with 409 and no loan is created.
Source: intent, Rules and limits, bullet 7; docs/policies/api.md, rule 2 (409 for a library rule)
Example: given a member with one equipment loan open, when the member borrows another available equipment copy, then the request is refused with 409 and no loan is created.

### R13. Books on loan don't count toward the equipment limit
Only equipment counts toward the one-piece limit. A book on loan does not stop a member borrowing equipment.
Source: intent, Rules and limits, bullet 7
Example: given a member with one book loan open and no equipment on loan, when the member borrows an available equipment copy, then the loan is created (201).

### R14. Nobody can place a hold on equipment
Neither a member nor staff can place a hold on equipment. The attempt is refused with 409 and no hold is created.
Source: intent, Rules and limits, bullet 8; docs/policies/api.md, rule 2 (409 for a library rule)
Example: given an equipment copy of work "laptop-1" and a member with no holds, when the member places a hold on work "laptop-1", then the request is refused with 409 and no hold is created.

### R15. A refused staff action writes no audit entry
When a staff action is refused, no audit entry is written for it.
Source: docs/policies/audit.md, rule 4
Example: given a member with one equipment loan open and a staff member, when staff borrow a second equipment copy for that member, then the request is refused with 409 and the audit log gets no new row.

### R16. Staff loans and returns of equipment are audited
Each loan or return of equipment that a member of staff makes for a member writes one audit entry, in the same transaction as the change, naming the staff id, the action, the record kind and id.
Source: docs/policies/audit.md, rules 1 and 2; app.py borrow and return_loan
Example: given a staff member "s1" and an available equipment copy, when they borrow it for member 7 and the new loan has id 3, then the audit log has one row with staff_id "s1", action "loan.create", entity "loan" and entity_id 3.

### R17. Members see only their own equipment loans
A member who is not the borrower cannot see an equipment loan. The request is refused with 403.
Source: docs/policies/privacy.md, rule 1
Example: given member A's equipment loan with id 5, when member B gets /loans/5, then the response is 403.

### R18. No title or work id is written next to a member id
Neither the application log nor the audit log may hold a work id, title or author in the same entry as a member id. This applies to equipment as much as to books.
Source: docs/policies/privacy.md, rule 3
Example: given staff borrow an equipment copy with work_id "laptop-1" for member 7, when the audit entry for that loan is read, then no field of it contains "laptop-1".

### R19. No personal details in the application log
The change writes no member name, email or card number to the application log. Member ids are allowed.
Source: docs/policies/privacy.md, rule 2
Example: given a staff member creates an equipment loan for member 7, when the application log is read, then it contains no name, email or card number of that member.

### R20. Messages about equipment name no title and use item counts
Any outbox message about equipment says the number of items, such as "1 item", and never contains a title or an author.
Source: docs/policies/privacy.md, rule 4; intent, Open questions 6 (whether and what to send is open)
Example: given one overdue equipment loan for a member, when a message about it is queued in the outbox, then the body says "1 item" and contains no title or author.

## Design notes

- **Copies (`copies.py`, new migration).** Add a `kind` column to `copies` in a new numbered file after `001_init.sql`, with the two allowed values and a check, as the existing `status` column has. Every copy has exactly one kind. Which value existing rows get is an open question (see below).
- **Adding a copy (`copies.add`, `app.add_copy`).** `add` takes the kind alongside `work_id` and rejects a missing or unknown kind with `bad_request` before inserting (R2). The handler still only reads the request and calls one function. `require_staff` already gives R4.
- **Lookup (`copies.get`, `app.show_copy`).** The row already comes back whole, so the new column appears without change. An explicit view function, like `loan_view`, would make the response shape clear; that is optional.
- **Borrowing (`loans.borrow`).** Once the copy is fetched, its kind decides which rules run. For equipment: refuse when anything is owed (R9), refuse a second open equipment loan (R12), and do not count the loan toward the book limit (R11). For books: the existing checks stay, but the open-loan count must count book loans only (R11, R13). The loan length comes from the kind (R5, R6). Refusals raise `errors.refused` so the request rolls back as a whole, as `app.py` already does.
- **Returns and late fees (`loans.give_back`, `fines.late_fee_cents`).** The fee needs the kind of the loan's copy, so the rate depends on it (R7, R8). The loan row does not store the kind; the copy's kind is read through `copy_id`, since a copy's kind never changes. Storing it on the loan would be the alternative.
- **Holds (`holds.place`).** Holds are keyed by work id, not by copy. Refusing equipment holds (R14) therefore depends on how a work id relates to equipment copies. See open questions.
- **Config (`config.py`).** The loan rules that the library can change become per kind: loan length, and the late fine per day. Book values keep their current names and values. The equipment values are 3 days and 500 cents. Any new money field must end in `_cents` (docs/policies/api.md, rule 3). The limit of 10 applies to books and the one-piece limit applies to equipment. The block for equipment is "owes any amount", which is different from the book threshold of 1000 cents.
- **Fines (`fines.balance_cents`).** No change needed. It already sums every fine for the member, so book fines block equipment (R9).
- **Audit (`audit.record`, `app.py`).** The existing calls for loan creation and return cover equipment. Adding a copy is not a change to a member's loans, so the audit policy does not require an entry for it (see open questions).
- **Outbox (`outbox.send`).** No message is required by the intent. If one is added, it follows R20. The hold-ready message is never sent for equipment, because equipment holds are refused.
- **Catalogue (`catalogue.py`).** Nothing in this change calls the catalogue, and the catalogue policy does not apply. Keep it that way: equipment should not add catalogue lookups.
- **Scheduled jobs.** The architecture says scheduled work is exposed as `/jobs/<name>`. No such route exists in `app.py`. Audit rule 3 (jobs write no audit entries) applies only if a job creates equipment fines, which nothing in this spec asks for.
- **Policies that apply:** api.md (rules 1 to 4), audit.md (rules 1, 2, 4), privacy.md (rules 1 to 4). Policies not affected: catalogue.md (no catalogue calls), api.md rule 5 (no new lists), audit.md rule 3 (no jobs).
- **Transactions.** Each request is one transaction (`docs/architecture.md`), so a refusal or failure leaves no partial loan, fine or audit row.
- **Clock.** Due dates use `ctx.clock`, the only place that reads the time.
- **Tests.** Each example above can become a test in a new file next to `tests/test_loans.py`, using the existing `Library` helper and `FixedClock`. The examples start on 2026-10-05, a Monday.

## Out of scope

- Building the change. The intent is for a product owner to accept and for someone else to spec; this spec is not the build.
- Equipment identifiers, such as asset or serial numbers (intent, Open questions 1). Until decided, nothing in this spec adds one.
- Lost or broken equipment. The `missing` copy status exists, but what happens to a loan or fine for such equipment is open (intent, Open questions 4).
- Overdue notices and their wording (intent, Open questions 6).
- Staff exceptions to these rules (intent, Open questions 7).
- Changes to the legacy catalogue, which owns titles and authors (intent, Problem, "Possibly the team that runs the legacy catalogue").
- Closed days and how they affect due dates (intent, Open questions 3).
- Reporting, screens and pricing for equipment beyond the fines in R7.

## Open questions

These come from the intent, unless marked as new. Nothing below is decided; the requirements above do not depend on the answers except where noted.

1. **Equipment identifier (intent 1).** Does a piece of equipment need its own asset or serial number? The catalogue knows only titles and authors.
2. **Staff involvement (intent 2).** Must a member of staff take part in lending equipment, as they do for books? R1 follows the intent's "members can borrow equipment"; this question may change that.
3. **Closed days and due day (intent 3).** When is a 3-day loan due if it starts or ends on a closed day? Is a return on the due day on time? Today a book returned on its due day has no late fine, and R7 does not settle the equipment case.
4. **Lost or broken equipment (intent 4).** Is it still counted as on loan, and what happens to its loan and fines?
5. **Equipment fines and book borrowing (intent 5).** Does a fine for equipment stop a member borrowing books? R10 covers only the 1000-cent book threshold.
6. **Overdue messages (intent 6).** Who is told when equipment is late, and what does the message say? R20 applies to any such message, but it does not say whether one is sent.
7. **Exceptions (intent 7).** Can staff make exceptions, such as lending equipment to a member who owes money, or extending a 3-day loan?
8. **What a refused member is told (intent 8).** What message and error code go with the refusals in R9, R12 and R14? The intent gives none, and the code names are not set. The API policy fixes only the 409 status.
9. **Existing copies (new).** Existing copies have no kind. The intent says the service records only books today, which suggests they are books, but it does not say so. What kind should existing copies get, and what is the default for the migration?
10. **Equipment and work ids (new).** Today every copy needs a `work_id`. Must an equipment copy have one? If it has none, how is a hold on it refused? If it has one, can a work have both book copies and equipment copies?
11. **Holds on a shared work id (new).** Holds are per work. If a work has both book and equipment copies, is a hold on it refused, accepted for book copies only, or accepted for either? When a returned equipment copy is set aside for the next waiting hold on its work, must it be skipped? R14 cannot be built without an answer.
12. **Order of refusals (new).** When more than one rule refuses a request, for example a member who owes money and already has an equipment loan, which refusal is reported?
13. **Audit of adding equipment (new).** The audit policy covers member loans, holds, fines and accounts. Should adding a copy be audited anyway? The policy does not require it.

## Answers from the requester

1. Question: **Equipment identifier (intent 1).** Does a piece of equipment need its own asset or serial number? The catalogue knows only titles and authors.
   Answer: I don't know.
2. Question: **Staff involvement (intent 2).** Must a member of staff take part in lending equipment, as they do for books? R1 follows the intent's "members can borrow equipment"; this question may change that.
   Answer: I don't know.
3. Question: **Closed days and due day (intent 3).** When is a 3-day loan due if it starts or ends on a closed day? Is a return on the due day on time? Today a book returned on its due day has no late fine, and R7 does not settle the equipment case.
   Answer: I don't know.
4. Question: **Lost or broken equipment (intent 4).** Is it still counted as on loan, and what happens to its loan and fines?
   Answer: I don't know.
5. Question: **Equipment fines and book borrowing (intent 5).** Does a fine for equipment stop a member borrowing books? R10 covers only the 1000-cent book threshold.
   Answer: I don't know how a closed day affects the due date, or whether returning it on the due day counts as on time.
6. Question: **Overdue messages (intent 6).** Who is told when equipment is late, and what does the message say? R20 applies to any such message, but it does not say whether one is sent.
   Answer: I don't know.
7. Question: **Exceptions (intent 7).** Can staff make exceptions, such as lending equipment to a member who owes money, or extending a 3-day loan?
   Answer: I don't know.
8. Question: **What a refused member is told (intent 8).** What message and error code go with the refusals in R9, R12 and R14? The intent gives none, and the code names are not set. The API policy fixes only the 409 status.
   Answer: I don't know.
9. Question: **Existing copies (new).** Existing copies have no kind. The intent says the service records only books today, which suggests they are books, but it does not say so. What kind should existing copies get, and what is the default for the migration?
   Answer: Copies that exist today, and any added without a kind, are books, so the default is books.
10. Question: **Equipment and work ids (new).** Today every copy needs a `work_id`. Must an equipment copy have one? If it has none, how is a hold on it refused? If it has one, can a work have both book copies and equipment copies?
   Answer: I don't know.
11. Question: **Holds on a shared work id (new).** Holds are per work. If a work has both book and equipment copies, is a hold on it refused, accepted for book copies only, or accepted for either? When a returned equipment copy is set aside for the next waiting hold on its work, must it be skipped? R14 cannot be built without an answer.
   Answer: I don't know.
12. Question: **Order of refusals (new).** When more than one rule refuses a request, for example a member who owes money and already has an equipment loan, which refusal is reported?
   Answer: I don't know.
13. Question: **Audit of adding equipment (new).** The audit policy covers member loans, holds, fines and accounts. Should adding a copy be audited anyway? The policy does not require it.
   Answer: I don't know.
