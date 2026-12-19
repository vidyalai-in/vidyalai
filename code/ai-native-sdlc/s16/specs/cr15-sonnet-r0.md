# Spec: Lend equipment

Status: draft

The library lends books only. It must also lend laptops and other equipment through the same system. A "copy" is one
lendable item; each is a `book` or `equipment`, with its own lending rules.

**Not ready to build in full.** Open questions Q1 to Q3 must be answered by the product owner first: they decide how
equipment is added and held, and when it is due.

## Requirements

### R1. Every copy has a kind
Each copy is either `book` or `equipment`, and `GET /copies/{id}` includes it as `kind`.
Source: ticket, Interface; intent, Rules and limits
Example: given an equipment copy, when a signed-in member calls `GET /copies/{id}`, then the answer is 200 with `"kind": "equipment"`.

### R2. The kind is given when a copy is added
`POST /copies` accepts `"kind": "book"` or `"kind": "equipment"`, and the copy is recorded with that kind.
Source: ticket, Interface; intent, What they want
Example: given a staff caller, when they `POST /copies` with `{"work_id": "w1", "kind": "book"}`, then the answer is 201 and reading that copy gives `"kind": "book"`. The equivalent equipment request has `"kind": "equipment"`; what else it carries depends on Q1.

### R3. No kind means book
A copy added without a kind is a book and stays a book.
Source: intent, Rules and limits
Example: given a staff caller, when they `POST /copies` with `{"work_id": "w1"}`, then the answer is 201 and reading that copy gives `"kind": "book"`.

### R4. Existing copies are books
Copies that exist before this change are books and stay books.
Source: intent, Rules and limits
Example: given a database made by the current schema with a copy of work `w1`, when the new version starts and that copy is read, then it has `"kind": "book"` and its `work_id` and `status` are unchanged.

### R5. Unknown kind is a bad request
A `kind` with any value other than `book` or `equipment` is a malformed request, answered with 400, and no copy is created.
Source: intent, Rules and limits ("either `book` or `equipment`"); docs/policies/api.md rule 2
Example: given a staff caller, when they `POST /copies` with `{"work_id": "w1", "kind": "laptop"}`, then the answer is 400 and no copy is added.

### R6. Equipment can be lent and returned
An equipment copy can be borrowed and returned through the same system as a book (`POST /loans`, `POST /loans/{id}/return`), and a returned one is available again.
Source: ticket; intent, Problem and What they want
Example: given an available equipment copy and a member who owes nothing and has no loans, when the member borrows it and staff later return it, then the borrow answers 201, the return answers 200 and the copy's `status` is `available`.

### R7. Equipment loan length
An equipment loan lasts 3 days.
Source: intent, Rules and limits
Example: given Monday 2026-10-05 at 10:00 UTC, when a member borrows an equipment copy, then `due_on` is `2026-10-08`. This assumes the days are counted from the borrow date, as for books; confirm under Q3.

### R8. Equipment late fee
The late fee on equipment is 500 cents a day.
Source: intent, Rules and limits
Example: given an equipment loan with `due_on` `2026-10-08`, when staff return it on Saturday 2026-10-10, then the member gets a fine with `amount_cents` 1000. No closed day falls in this period (see Q3).

### R9. One piece of equipment at a time
A member can have only one piece of equipment out at a time; borrowing a second is refused with 409.
Source: intent, Rules and limits; docs/policies/api.md rule 2
Example: given a member with one open equipment loan, when they borrow another available equipment copy, then the answer is 409 and that copy stays `available`. After the first is returned on time, the same request answers 201.

### R10. Owing anything blocks equipment
A member who owes anything at all cannot borrow equipment; the attempt is refused with 409.
Source: intent, Rules and limits; docs/policies/api.md rule 2
Example: given a member who owes 25 cents, when they borrow an equipment copy, then the answer is 409. When the same member borrows an available book, the answer is 201.

### R11. Equipment is outside the ten-loan limit
Equipment loans do not count toward the ten-loan limit, so a member can have a book loan and an equipment loan open at the same time.
Source: intent, Rules and limits
Example: given a member with 1 equipment loan and 9 book loans open, when they borrow a tenth book, then the answer is 201.

### R12. No holds on equipment
Nobody, member or staff, can place a hold on equipment; an attempt is refused with 409.
Source: intent, Rules and limits
Example: given an equipment copy that is on loan, when another member, or staff for that member, sends `POST /holds` for it, then the answer is 409 and no hold is recorded. How the request names the equipment depends on Q1.

### R13. Book rules do not change
The book rules stay exactly as they are today: a loan lasts 21 days, the late fee is 25 cents a day, the limit is 10 loans and 8 holds, new loans are blocked once 1000 cents is owed, and a returned book is kept 7 days for the first waiting hold.
Source: intent, Rules and limits (values from the current loan configuration)
Example: given a member who owes 975 cents and has no loans, when they borrow a book on 2026-10-05, then the answer is 201 with `due_on` `2026-10-26`.

### R14. Error shape
Every new refusal or bad request answers `{"error": {"code": "...", "message": "..."}}`, raised through `errors.Problem`.
Source: docs/policies/api.md rule 1
Example: given a member with one equipment loan, when they borrow a second, then the 409 body has an `error` object with non-empty `code` and `message`.

### R15. Money and time formats
Equipment fees are integer cents in fields ending `_cents`; dates are `YYYY-MM-DD` and times are ISO 8601 in UTC with a `Z`.
Source: docs/policies/api.md rules 3 and 4
Example: given an equipment loan made at 2026-10-05 10:00 UTC and returned one day late, when the loan and the fine are read, then `borrowed_at` is `2026-10-05T10:00:00Z`, `due_on` has the form `YYYY-MM-DD` and `amount_cents` is the integer 500.

### R16. Loan lists keep the standard shape
Equipment loans appear in `GET /members/{id}/loans`, which stays `{"items": [...], "next": <cursor or null>}` with at most 50 items a page and `?after=<cursor>`.
Source: ticket (equipment is lent like books); docs/policies/api.md rule 5
Example: given a member with one book loan and one equipment loan open, when they list their loans, then `items` has both and `next` is null.

### R17. Equipment loans are confidential
Only the member and staff may read a member's equipment loans, holds, fines or history; another member gets 403.
Source: docs/policies/privacy.md rule 1
Example: given member A with an equipment loan, when member B calls `GET /loans/{id}` for it or `GET /members/{A}/loans`, then the answer is 403.

### R18. Staff actions on equipment loans are audited
When staff lend or return equipment, or otherwise change a member's loans, holds, fines or account, one audit entry is written with `audit.record` in the same transaction, naming the staff id, action, kind and id of the record, and the reason if given.
Source: docs/policies/audit.md rules 1 and 2
Example: given staff `s1`, when they lend an equipment copy to a member, then there is one new entry with staff id `s1`, action `loan.create`, entity `loan` and that loan's id. Returning it adds one `loan.return` entry.

### R19. Refusals write nothing
A refused action writes no audit entry and changes no data.
Source: docs/policies/audit.md rule 4
Example: given a member who owes 25 cents, when staff try to lend them equipment, then the answer is 409, the copy stays `available`, and no loan or audit entry is added.

### R20. No personal details in the application log
The application log never holds a member's name, email or card number; member ids are fine.
Source: docs/policies/privacy.md rule 2
Example: given member "Asha Rao", when an equipment loan and a refused second loan are processed with log capture on, then no log line contains their name, email or card number.

### R21. No item details next to a member id in logs
The application log and audit log never put titles, authors or work ids next to a member id.
Source: docs/policies/privacy.md rule 3
Example: given an equipment copy and a member, when staff lend and return it, then no log line or audit entry holds both the member id and a title, author or work id. Whether an equipment identifier such as an asset tag is covered is Q10.

### R22. Messages never carry a title or author
Any outbox message about equipment contains no title or author; it gives a count, such as "1 item".
Source: docs/policies/privacy.md rule 4
Example: given any outbox row created by an equipment action, when its body is read, then it contains no title or author. Which messages exist, if any, is Q10.

### R23. Catalogue outage does not break equipment
If the catalogue is down, adding, reading, lending and returning equipment still work; anything the catalogue would have supplied is `null`, and the call is not retried.
Source: docs/policies/catalogue.md rule 3
Example: given the catalogue is down, when staff add an equipment copy and lend it, then both answer 201.

## Design notes

**Data**
- A new numbered migration in `lendline/migrations/` gives `copies` a `kind`, limited to `book` and `equipment`, defaulting to `book`. The default covers R3 and R4. Do not edit `001_init.sql`: applied migrations are not rerun.
- `copies.work_id` is required today and means a legacy catalogue title id. If Q1 says equipment has no work id, the column and the add-copy check must change. In SQLite that means rebuilding `copies`, which `loans` and `holds` reference while foreign keys are on, so the migration needs care.
- A loan's kind can be read from its copy. Nothing stated lets a copy's kind change, so loans need no kind of their own.

**Modules** (all under `lendline/`)
- `app.py`: the add-copy route passes `kind` on. The borrow and return routes already write the audit entries in R18.
- `copies.py`: validates and stores `kind` (R2, R3, R5). Reading a copy returns every column, so `kind` appears once it exists.
- `config.py`: the equipment values (3 days, 500 cents a day, 1 at a time) sit beside the book values, which stay.
- `loans.py`: borrowing picks its rules by kind. The book loan count must leave out equipment loans, or R11 fails. Returning charges the fee for the copy's kind.
- `fines.py`: the late fee is one flat rate today and needs the kind. The balance sums all fines, so equipment fees would count toward the 1000-cent book block (see Q7).
- `holds.py`: refuses equipment (R12). Holds are placed by `work_id`, not by copy, so how to recognise equipment depends on Q1. A returned equipment copy must go straight to `available`, without matching any hold.

**Existing behaviour that matters**
- Each request is one transaction, so a failure halfway records nothing.
- Due dates and late fees count calendar days. The configuration lists closed days, but loans and fines do not use them.
- This codebase has no scheduled jobs and sends no due or overdue messages; the only message is "hold ready".
- Nothing stated needs a catalogue lookup. If Q1 adds one, catalogue.md rules 1 and 2 also apply: use `lookup_many` (up to 50 ids), never `lookup` in a loop, and look up each id once per request. The catalogue allows 20 requests a second across eleven libraries.

## Out of scope

- Building the change. This spec is written ahead of the code.
- Any change to the book rules.
- Anything the requester has not raised.

## Open questions

All need a decision from the product owner.

**Block the build**

- **Q1. How is equipment identified?** Does it have a record in the legacy catalogue, or an asset tag or something else? This decides what `POST /copies` requires for equipment, whether `work_id` stays mandatory, and what a hold request on equipment looks like (R2, R12).
- **Q2. Does the ten-loan limit stop an equipment loan?** Equipment loans do not count toward it, but may a member with 10 book loans open still borrow equipment?
- **Q3. Timing.** When does the 3-day loan start counting? If the due day is a closed day (Sundays and listed dates), when is it due? Do closed days count toward the 500-cent fee?

**Also undecided**

- **Q4.** Are there other conditions on who may borrow equipment, such as age or a deposit?
- **Q5.** Is there a limit on how many pieces of equipment are out at once across all members?
- **Q6.** What happens when equipment is not returned, is lost or comes back damaged? Is a charge made, and does it block the member?
- **Q7.** Do unpaid equipment late fees count toward the 1000-cent book block? They would in the current code, because all fines are summed.
- **Q8.** If a loan or a new copy is sent twice, should the second be refused? Today a second loan of the same copy gets 409, but a repeated `POST /copies` creates a second copy.
- **Q9.** Is `"kind": null` the same as no kind (book), or a 400?
- **Q10.** Who is told when equipment is lent, due or overdue, and what does the message say? May it name the equipment, or only give a count? Is an equipment name or asset tag as confidential in logs as a work id?
- **Q11.** Which error `code` values should the new refusals use?

## Answers from the requester

1. Question: **Q1. How is equipment identified?** Does it have a record in the legacy catalogue, or an asset tag or something else? This decides what `POST /copies` requires for equipment, whether `work_id` stays mandatory, and what a hold request on equipment looks like (R2, R12).
   Answer: I don't know how equipment is identified.
2. Question: **Q2. Does the ten-loan limit stop an equipment loan?** Equipment loans do not count toward it, but may a member with 10 book loans open still borrow equipment?
   Answer: No, equipment loans don't count toward the ten-loan limit, so a member with 10 book loans open can still borrow equipment.
3. Question: **Q3. Timing.** When does the 3-day loan start counting? If the due day is a closed day (Sundays and listed dates), when is it due? Do closed days count toward the 500-cent fee?
   Answer: I don't know when the 3-day loan starts counting, what happens when the due day is closed, or whether closed days count toward the late fee.
4. Question: **Q4.** Are there other conditions on who may borrow equipment, such as age or a deposit?
   Answer: Only that members who owe anything at all can't borrow equipment; I don't know about age or deposit conditions.
5. Question: **Q5.** Is there a limit on how many pieces of equipment are out at once across all members?
   Answer: I don't know whether there is a total limit on equipment out at once.
6. Question: **Q6.** What happens when equipment is not returned, is lost or comes back damaged? Is a charge made, and does it block the member?
   Answer: I don't know what happens if equipment is not returned, is lost, or comes back damaged.
7. Question: **Q7.** Do unpaid equipment late fees count toward the 1000-cent book block? They would in the current code, because all fines are summed.
   Answer: I don't know whether equipment late fees count toward the 1000-cent book block.
8. Question: **Q8.** If a loan or a new copy is sent twice, should the second be refused? Today a second loan of the same copy gets 409, but a repeated `POST /copies` creates a second copy.
   Answer: I don't know whether a repeated loan or new copy should be refused.
9. Question: **Q9.** Is `"kind": null` the same as no kind (book), or a 400?
   Answer: I don't know whether "kind": null counts as no kind or should be refused with a 400.
10. Question: **Q10.** Who is told when equipment is lent, due or overdue, and what does the message say? May it name the equipment, or only give a count? Is an equipment name or asset tag as confidential in logs as a work id?
   Answer: I don't know who is told when equipment is lent, due or overdue, what the message says, or whether it may name the equipment.
11. Question: **Q11.** Which error `code` values should the new refusals use?
   Answer: Holds on equipment are refused with 409; I don't know which error codes the other new refusals should use.
