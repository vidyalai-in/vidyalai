# Spec: Lend equipment

Status: draft

Sources: the ticket (`POST /copies` accepts `"kind": "book"` or `"kind": "equipment"`; `GET /copies/{id}` includes `kind`), `changes/cr15/intent.md` (accepted by the product owner), and the policies in `docs/policies/`. Where the three leave something open, it is under Open questions, not in the requirements.

## Requirements

### R1. Kind on creation
`POST /copies` accepts a kind of "book" or "equipment", and the new copy is stored with that kind.
Source: ticket, Interface; intent, What they want, bullet 2 ("Each item is either a book or equipment").
Example: given a staff member, when they POST `/copies` with `work_id` "W-EQ-1" and kind "equipment", then the response is 201 and its kind is "equipment". (Whether equipment still needs a `work_id` is OQ3.)

### R2. Missing kind means book
A copy created without a kind is a book.
Source: intent, This change only adds equipment, sentence 1 ("copies added without a kind, stay books").
Example: given a staff member, when they POST `/copies` with only `work_id` "W-BK-1", then the response kind is "book".

### R3. Existing copies are books
Every copy that exists before this change is a book.
Source: intent, This change only adds equipment, sentence 1 ("Existing copies ... stay books").
Example: given copy 3 was stored before this change with no kind, when a signed-in caller GETs `/copies/3`, then its kind is "book".

### R4. Other kinds are refused
A kind other than "book" or "equipment" is a malformed request: the response is 400 and no copy is added.
Source: ticket, Interface (only those two values are accepted); api.md rule 2 (400 for a malformed request).
Example: given a staff member, when they POST `/copies` with kind "laptop", then the response is 400 with the standard error body, and no copy row is added.

### R5. Kind is shown on a copy
`GET /copies/{id}` returns the copy's kind.
Source: ticket, Interface.
Example: given equipment copy 7, when a signed-in member GETs `/copies/7`, then the body's kind is "equipment".

### R6. Only staff add copies
Only a member of staff can add a copy, equipment included; a member gets 403 and no copy is added.
Source: intent, Who it affects ("Library staff, who add equipment items to the records"); existing rule in `app.py` (add copy requires staff); api.md rule 2 (403 for the wrong caller).
Example: given a member with id 5, when they POST `/copies` with kind "equipment", then the response is 403 and no copy is added.

### R7. Equipment can be borrowed
A member can borrow an available equipment copy through `POST /loans`, and the copy then goes on loan.
Source: intent, What they want, bullet 1 ("Lend laptops and other equipment as well as books").
Example: given available equipment copy 7, and member 5 who owes nothing and has no open equipment loan, when member 5 borrows copy 7, then the response is 201 and copy 7's status is "on_loan".

### R8. Equipment loans last 3 days
An equipment loan's due date is 3 days after it is borrowed; the 21-day book loan does not apply to it.
Source: intent, Rules and limits, bullet 1 ("An equipment loan lasts 3 days"); api.md rule 4 (dates are `YYYY-MM-DD`).
Example: given member 5 borrows equipment copy 7 on 2026-12-14, when the loan is created, then its `due_on` is "2026-12-17". (How the count starts, and what happens when the due date is a closed day, is OQ4.)

### R9. Late equipment returns cost 500 cents a day
When an equipment loan comes back after its due date, a fine of 500 cents for each day late is charged to the member on that loan.
Source: intent, Rules and limits, bullet 2 ("A late equipment return costs 500 cents a day"); api.md rule 3 (money is an integer in a `_cents` field).
Example: given equipment loan 9 for member 5 with `due_on` "2026-12-17", when staff return loan 9 on 2026-12-19, then a fine for loan 9 with `amount_cents` 1000 is charged to member 5.

### R10. Equipment loans don't count toward the 10-loan limit
Only open book loans count toward the limit of 10 open loans, and the limit never refuses an equipment loan.
Source: intent, Rules and limits, bullet 3 ("Equipment loans do not count toward the limit of 10 open loans") and the sentence "These rules for equipment apply instead of the book rules."
Example: given member 5 has 10 open book loans, owes nothing, and available equipment copy 7 exists, when member 5 borrows copy 7, then the response is 201.

### R11. One piece of equipment at a time
A member who has an open equipment loan cannot borrow another equipment copy; the response is 409, and the other copy stays available.
Source: intent, Rules and limits, bullet 4 ("A member can have only one piece of equipment at a time"); api.md rule 2 (409 when a library rule refuses a valid request).
Example: given member 5 has an open equipment loan on copy 7, when member 5 borrows available equipment copy 8, then the response is 409, copy 8 stays "available", and no loan is created.

### R12. No holds on equipment
A hold cannot be placed on equipment; the request is refused with 409 and no hold is created.
Source: intent, Rules and limits, bullet 5 ("Nobody can place a hold on equipment"); api.md rule 2.
Example: given equipment copy 7 recorded under work "W-EQ-1" and no book copy of "W-EQ-1", when member 5 places a hold on "W-EQ-1", then the response is 409 and no hold is created. (The hold is on a work, not a copy, so what counts as a hold on equipment when a work has both kinds is OQ10.)

### R13. Returned equipment is not put on the hold shelf
When an equipment copy comes back, it becomes available and is not set aside for a waiting hold, even if one exists for its work.
Source: derived from intent, Rules and limits, bullet 5 (no hold may be placed on equipment), since a hold shelf entry for a copy is a hold on that copy; current behaviour in `loans.give_back`, which sets a returned copy aside for a waiting hold on its work.
Example: given equipment copy 7 on loan to member 5 as loan 9, and member 6 has a waiting hold on copy 7's work, when staff return loan 9, then copy 7's status is "available" and member 6's hold is still "waiting".

### R14. Owing anything blocks equipment
A member who owes any amount (fines unpaid, above 0 cents) cannot borrow equipment; the response is 409 and no loan is created.
Source: intent, Rules and limits, bullet 6 ("A member who owes anything cannot borrow equipment"); "owes" is the existing balance in fines.py; api.md rule 2.
Example: given member 5 has an unpaid fine of 25 cents, when member 5 borrows available equipment copy 7, then the response is 409 and no loan is created.

### R15. Book rules stay the same
Book loans keep the existing rules: 21 days, 10 open loans, 25 cents a day late, and no new book loan once the member owes 1000 cents or more.
Source: intent, Rules and limits (the book rules as they are today) and "The book rules do not change."; `config.py`.
Example: given member 5 owes 1000 cents, when member 5 borrows available book copy 2, then the response is 409 with error code "fines_owed".

### R16. Staff changes to equipment loans are audited
When staff lend an equipment copy to a member, return it, or pay a fine on it, one audit entry is written in the same transaction as the change, naming the staff id, the action, the record's kind and id, and the reason if one was given.
Source: audit.md rule 1 and rule 2.
Example: given staff member "st-1" and available equipment copy 7, when "st-1" lends copy 7 to member 5, then the loan is created and the audit log has one new entry with staff_id "st-1", action "loan.create", entity "loan" and entity_id equal to the new loan's id.

### R17. A refused action writes no audit entry
When a staff member's equipment action is refused, the audit log gets no entry for it.
Source: audit.md rule 4 ("A refused action writes nothing").
Example: given staff member "st-1" and member 5 who owes 25 cents, when "st-1" lends available equipment copy 7 to member 5, then the response is 409 and the audit log has no new entry.

### R18. Another member cannot read an equipment loan
Only the member and staff can read an equipment loan or a member's loan list; another member gets 403.
Source: privacy.md rule 1.
Example: given equipment loan 9 for member 5, when member 6 GETs `/loans/9`, then the response is 403.

### R19. Logs carry no name, email or card number
No application log line written for this change contains a member's name, email or card number; member ids are allowed.
Source: privacy.md rule 2.
Example: given member 5 named "Ana Example" with card number "C-0042", when member 5 borrows equipment copy 7 and the application log is read, then the log contains neither "Ana Example" nor "C-0042".

### R20. Logs never pair a work with a member
No application log entry and no audit entry written for this change contains a title, author or work id next to a member id.
Source: privacy.md rule 3.
Example: given staff member "st-1" lends equipment copy 7 (work "W-EQ-1") to member 5, when the application log and the audit log are read, then no single entry contains both "W-EQ-1" and member id 5.

### R21. Messages about equipment give a count, not a title
Any outbox message this change queues about equipment says how many items ("1 item", "3 items") and contains no title, author or work id.
Source: privacy.md rule 4. Applies only once a message is specified (OQ8).
Example: given member 5 has one overdue equipment loan and the library queues a reminder for it, when the outbox row is read, then its body begins "1 item" and contains no title, author or work id.

## Design notes

- **`migrations/002_equipment.sql` (new).** Add `kind` to `copies`: text, not null, default 'book', limited to 'book' and 'equipment'. Existing rows become books with no backfill, and copies added without a kind become books (R2, R3). Loans and holds do not store a kind; a loan's kind is its copy's kind, read through `copy_id`, so there is one source of truth.
- **`copies.py`.** `add` takes the kind, defaults it to book, and refuses other values with a 400 (R1, R2, R4). Validation lives here, not in `app.py`, because business rules stay in business modules. `get` already returns the whole row, so kind appears on GET without a change (R5). `set_status` is unchanged.
- **`app.py`.** `add_copy` passes the kind from the request body to `copies.add`. No new routes. Staff check stays (R6). `show_copy` and the loan and hold views are unchanged (see OQ12).
- **`config.py`.** Put the equipment numbers beside the book ones: loan length 3 days and fine 500 cents a day. The architecture says this file holds the loan rules the library can change, so the numbers do not go into code. The intent does not ask for these to be changeable; this is a choice. The "owes anything" check needs no number: any balance above 0.
- **`loans.py`, `borrow`.** After loading the member and copy, branch on the copy's kind. The book path stays as it is (R15). The equipment path refuses a balance above 0 (R14) and a second open equipment loan (R11), and sets the due date from the equipment length (R8). `count_open` must count only book loans, so it joins to `copies` on kind (R10). The order in which refusal reasons are checked is not decided (OQ9); the implementer must pick one and note it.
- **`loans.py`, `give_back`.** Use the equipment fee rate for equipment (R9). For an equipment copy, set the copy to available instead of calling the hold shelf step (R13).
- **`fines.py`.** `late_fee_cents` takes the per-day rate from the caller, so the rate can be chosen by kind. `balance_cents` is used as it is for the equipment check (R14). No new table.
- **`holds.py`.** `place` refuses a hold on equipment (R12). Holds store a work id, not a copy id, so the exact test depends on OQ10. `shelve` stays for books; an equipment copy never reaches it (R13).
- **`audit.py`, `outbox.py`.** No change. The staff loan, return and fine-payment audit entries already exist (R16). Any equipment message goes through the existing outbox (R21).
- **Transactions.** No change. Each request is one transaction and a refusal raises before the audit call, so a refused equipment action leaves no rows and no audit entry (R17).
- **Policies checked.** api.md applies (R4, R8, R9, R11, R12, R14). audit.md applies (R16, R17); its rule 3 on scheduled jobs does not, since this change adds no job. privacy.md applies (R18 to R21). catalogue.md does not apply to what this change builds, because it adds no catalogue call; it applies as soon as a title or author is shown for an equipment item (OQ3).
- **Architecture.** Handlers stay thin, business rules stay in the business modules, and no code reads the time except through the clock.

## Out of scope

The ticket does not say what is out of scope. From the intent:

- Any change to the book rules, or to existing copies (intent, This change only adds equipment).
- Anything the open questions cover, until they are answered: who may take items out of the records, damage and non-return handling, reminders, staff overrides, a late-fee cap, and any title or author shown for an equipment item.
- Scheduled jobs for overdue equipment. This change adds none.

## Open questions

1. **Why is it wanted, and what happens today when a member asks for a laptop or other equipment?** The requester does not know. (intent)
2. **Who may take equipment items out of the records?** The requester does not know. (intent)
3. **What must the library record for each equipment item?** Titles and authors come from the legacy catalogue, and `POST /copies` requires a `work_id` today. Does an equipment item need a `work_id`? If titles are shown, the catalogue policy applies. (intent; ticket)
4. **When does the 3-day equipment loan start counting?** From the day it is borrowed, or the day after? If it falls due on a closed day (Sundays today), does it move to the next open day? For example, a loan made Thursday 2026-12-17 would fall due Sunday 2026-12-20. (intent)
5. **Is there a cap on the late fee for one equipment loan,** or a point after which a late item is handled differently? (intent)
6. **Can staff ever lend equipment outside these rules,** such as a second piece or to a member who owes money? If so, who decides? (intent)
7. **What happens to the item and to the member when equipment comes back damaged or does not come back?** This includes what status the copy takes. (intent)
8. **Should a member be told when an equipment loan is due or late, and what should the message say?** Any message must follow R21. (intent)
9. **What is a member told when they can't borrow equipment, and in what order are the reasons checked when more than one applies** (already has one piece, owes money, item already out)? The new error codes for these refusals are also undecided; this spec assumes 409 and the standard error body, as api.md requires. (intent; my addition on the codes)
10. **What happens when a work has both book and equipment copies?** Holds name a work, not a copy, so it is unclear whether a hold on that work is a hold on equipment (R12), and whether a returned equipment copy could be set aside for a book hold. (my addition)
11. **Do closed days count as late days** in the 500-cent-a-day fee (R9)? The intent asks about the due date only. (my addition)
12. **Should the loan and hold views show kind,** such as `GET /loans/{id}` and `GET /members/{id}/loans`? The ticket only asks for kind on `GET /copies/{id}`. (my addition)
13. **Can a copy's kind change after it is created?** The ticket does not say. (my addition)

## Answers from the requester

1. Question: **Why is it wanted, and what happens today when a member asks for a laptop or other equipment?** The requester does not know. (intent)
   Answer: I don't know why it's wanted or what happens today when a member asks to borrow equipment.
2. Question: **Who may take equipment items out of the records?** The requester does not know. (intent)
   Answer: I don't know who may take equipment items out of the records.
3. Question: **What must the library record for each equipment item?** Titles and authors come from the legacy catalogue, and `POST /copies` requires a `work_id` today. Does an equipment item need a `work_id`? If titles are shown, the catalogue policy applies. (intent; ticket)
   Answer: I don't know what must be recorded for each equipment item or whether it needs a work_id.
4. Question: **When does the 3-day equipment loan start counting?** From the day it is borrowed, or the day after? If it falls due on a closed day (Sundays today), does it move to the next open day? For example, a loan made Thursday 2026-12-17 would fall due Sunday 2026-12-20. (intent)
   Answer: I don't know whether the 3 days count from the day it is borrowed or the day after, or whether a due date on a closed day moves.
5. Question: **Is there a cap on the late fee for one equipment loan,** or a point after which a late item is handled differently? (intent)
   Answer: I don't know of any cap on the late fee for one equipment loan or any point where a late item is handled differently.
6. Question: **Can staff ever lend equipment outside these rules,** such as a second piece or to a member who owes money? If so, who decides? (intent)
   Answer: I don't know whether staff can lend equipment outside these rules, or who would decide.
7. Question: **What happens to the item and to the member when equipment comes back damaged or does not come back?** This includes what status the copy takes. (intent)
   Answer: I don't know what happens to the item, the member, or the copy's status when equipment comes back damaged or doesn't come back.
8. Question: **Should a member be told when an equipment loan is due or late, and what should the message say?** Any message must follow R21. (intent)
   Answer: I don't know whether a member should be told when an equipment loan is due or late, or what it should say.
9. Question: **What is a member told when they can't borrow equipment, and in what order are the reasons checked when more than one applies** (already has one piece, owes money, item already out)? The new error codes for these refusals are also undecided; this spec assumes 409 and the standard error body, as api.md requires. (intent; my addition on the codes)
   Answer: I don't know what a member is told when they can't borrow equipment, or in what order the reasons are checked.
10. Question: **What happens when a work has both book and equipment copies?** Holds name a work, not a copy, so it is unclear whether a hold on that work is a hold on equipment (R12), and whether a returned equipment copy could be set aside for a book hold. (my addition)
   Answer: Nobody can place a hold on equipment, but I don't know how holds on a work with both book and equipment copies work.
11. Question: **Do closed days count as late days** in the 500-cent-a-day fee (R9)? The intent asks about the due date only. (my addition)
   Answer: I don't know whether closed days count as late days for the late fee.
12. Question: **Should the loan and hold views show kind,** such as `GET /loans/{id}` and `GET /members/{id}/loans`? The ticket only asks for kind on `GET /copies/{id}`. (my addition)
   Answer: I don't know whether loan and hold views should show a copy's kind.
13. Question: **Can a copy's kind change after it is created?** The ticket does not say. (my addition)
   Answer: I don't know whether a copy's kind can change after it is created.
