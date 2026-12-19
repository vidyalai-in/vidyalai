# Spec: One payment for everything owed

Status: draft

Ticket: "One payment for everything owed". Interface: `POST /members/{id}/payments` with `{"amount_cents": 500, "receipt_no": "R-1"}` returns `{"paid_cents": 500, "balance_cents": 0}`.
Intent: `changes/cr14/intent.md`. "Rules and limits" bullets are cited below by number (1 to 9, top to bottom), since the intent does not number them.

## Requirements

### R1. One payment against the whole balance
A payment is taken against the member's balance across all of their unpaid fines. The request names the member, not a fine.
Source: intent, Rules and limits, bullet 1; ticket, Interface.
Example: given member 7 owes 700 cents across fine 1 (300 cents) and fine 2 (400 cents), when staff POST 500 cents with receipt_no "R-1" to /members/7/payments, then the response is paid_cents 500 and balance_cents 200.

### R2. Every payment carries a receipt number
Each payment must carry a receipt_no. A request without one is malformed: it is refused with 400 and nothing is taken.
Source: intent, Rules and limits, bullet 2; api.md rule 2.
Example: given member 7 owes 500 cents, when staff POST {"amount_cents": 500} with no receipt_no, then the response is 400 and member 7 still owes 500 cents.

### R3. The result says what was paid and what is still owed
A taken payment returns paid_cents (the amount taken) and balance_cents (what the member still owes after it).
Source: intent, Rules and limits, bullet 3; ticket, Interface.
Example: given member 7 owes 500 cents, when staff POST 500 cents with receipt_no "R-1", then the response is {"paid_cents": 500, "balance_cents": 0}.

### R4. Only desk staff take a payment
Only a member of staff may take a payment. Any other caller, including the member whose balance it is, is refused with 403 and nothing is taken.
Source: intent, Rules and limits, bullet 4; api.md rule 2.
Example: given member 7 is signed in and owes 500 cents, when member 7 POSTs 500 cents with receipt_no "R-1" to /members/7/payments, then the response is 403 and member 7 still owes 500 cents.

### R5. A partial payment is at least 100 cents
A payment that leaves something owing must be at least 100 cents. A smaller one is refused with 409 and nothing is taken.
Source: intent, Rules and limits, bullet 5; api.md rule 2 (409 when a library rule refuses a valid request).
Example: given member 7 owes 500 cents, when staff POST 99 cents with receipt_no "R-1", then the response is 409 and member 7 still owes 500 cents.

### R6. A payment that clears the whole balance may be under 100 cents
A payment equal to the whole balance is allowed at any positive amount below 100 cents.
Source: intent, Rules and limits, bullet 5 (the exception).
Example: given member 7 owes 50 cents, when staff POST 50 cents with receipt_no "R-1", then the response is {"paid_cents": 50, "balance_cents": 0}.

### R7. A payment above the balance is refused
A payment larger than the member's balance is refused with 409 and nothing is taken. This includes a member who owes nothing.
Source: intent, Rules and limits, bullet 6; api.md rule 2.
Example: given member 7 owes nothing, when staff POST 100 cents with receipt_no "R-1", then the response is 409 and member 7's balance stays 0.

### R8. The oldest fine is paid first
The payment is applied to the oldest unpaid fine first. Any money left over goes to the next oldest, and so on.
Source: intent, Rules and limits, bullet 7.
Example: given fine A (id 1, created 2026-04-01, 400 cents owed) and fine B (id 2, created 2026-03-01, 300 cents owed), when staff POST 350 cents with receipt_no "R-1", then fine B has 300 cents paid and fine A has 50 cents paid.

### R9. A receipt number that was already used takes nothing
If a receipt_no has already been used for a taken payment, the new request takes nothing and gets the same answer the first payment got.
Source: intent, Rules and limits, bullet 8.
Example: given staff took 500 cents from member 7 (owing 800 cents) with receipt_no "R-1", when staff POST 500 cents with receipt_no "R-1" again, then the response is {"paid_cents": 500, "balance_cents": 300} and member 7 still owes 300 cents.

### R10. The member is told what was paid and what is still owed
After a payment is taken, member 7 is sent one message stating the amount paid and the balance still owed, each written like $5.00.
Source: intent, Rules and limits, bullet 9, and "What they want"; privacy.md rule 4 (the outbox).
Example: given member 7 owes 800 cents, when staff POST 500 cents with receipt_no "R-1", then member 7 gets one outbox message whose text includes "$5.00" and "$3.00".

### R11. The message names no title, author or work id
The message for a payment contains only the amounts. It names no title, author or work id, even when the member has loans.
Source: privacy.md rules 3 and 4.
Example: given member 7 has an open loan of a copy of work "W-42" and owes 800 cents, when staff POST 500 cents with receipt_no "R-1", then the outbox message for member 7 contains "$5.00" and "$3.00" and does not contain "W-42".

### R12. A taken payment writes one audit entry
Each taken payment writes exactly one audit entry, in the same transaction as the payment. The entry names the staff id and the action. It names a reason only if one was given, and this interface takes none.
Source: audit.md rules 1 and 2.
Example: given staff s1 takes 500 cents from member 7 with receipt_no "R-1", when the payment is taken, then the audit log gains one entry with staff_id "s1" and no reason.

### R13. A refused payment changes nothing
A refused payment writes no fine change, no audit entry and no outbox message.
Source: audit.md rule 4; intent, Rules and limits, bullet 6 ("nothing is taken").
Example: given member 7 owes 500 cents, when staff POST 501 cents with receipt_no "R-1", then the response is 409, member 7 still owes 500 cents, and the audit log and the outbox gain no rows.

### R14. An unknown member is not found
A payment for a member who does not exist is refused with 404 and nothing is taken.
Source: api.md rule 2.
Example: given no member 99 exists, when staff POST 500 cents with receipt_no "R-1" to /members/99/payments, then the response is 404.

### R15. The amount is a whole number of cents
The amount is sent in a field named amount_cents, as an integer number of cents. A missing amount, or one that is not a whole number, is refused with 400 and nothing is taken.
Source: api.md rules 2 and 3; ticket, Interface.
Example: given member 7 owes 500 cents, when staff POST {"amount_cents": "500", "receipt_no": "R-1"}, then the response is 400 and member 7 still owes 500 cents.

## Design notes

- **Route and handler.** One new route, `POST /members/{id}/payments`, in `app.py`. The handler checks the caller is staff, makes one call into a business module and returns its result. It does no money arithmetic (architecture: handlers stay thin).
- **Business module.** The payment rules (R1 to R9) live in a new module for payments, because a receipt is a new table family, and the architecture gives each table family its own module. The module must not import `app` or `web`.
- **Balance and allocation.** The current balance comes from the existing balance function in `fines.py`. Allocation walks the member's unpaid fines oldest first and raises `paid_cents` on each one it touches. Fine creation and fine amounts are not changed. Ordering uses the fine's creation time, with the id as a tie-break (see open question 14). `fines.for_member` orders by id only, so it is not reused for allocation.
- **Receipts need storage.** Nothing stores a receipt today, and R9 needs one, so a replay can return the stored answer. Add a numbered migration after `001_init.sql` with a table of taken payments: receipt_no, member, the amount taken, the balance after it, and the time. A unique constraint on receipt_no supports R9. Its scope depends on open question 9. Replay returns the stored values rather than recalculating them.
- **One transaction.** `App.handle` already wraps each request in one transaction and rolls back on any error. So the balance check, the fine updates, the payment row, the audit entry and the outbox row are written together, and a refusal raises before any write. The check and the updates happen in the same transaction, so two payments cannot both spend the same balance.
- **Time.** Any timestamp comes from the clock module, never from the system time directly.
- **Audit.** One `audit.record` call with the staff id from the caller. The action name, entity and entity id are open question 11.
- **Member message.** Built in the payments module and queued with the outbox module's send function. The mail service sends it; nothing is sent from this code. Amounts are shown as dollars with two decimal places. The outbox row is written in the same transaction, so a rolled-back payment sends nothing.
- **Errors.** Raised through the `errors` helpers (`bad_request`, `forbidden`, `not_found`, `refused`), so the response has the standard shape from api.md rule 1. Error codes are open question 12. The existing per-fine payment uses the code `too_much` for overpayment and is a precedent to check against.
- **Money.** Stored and returned as integer cents only (api.md rule 3).
- **Logging.** Do not log a member's name, email or card number (privacy.md rule 2). Do not log a title, author or work id next to a member id (privacy.md rule 3). A payment reaches work ids through fine, loan and copy, so none of those may be written to logs or the audit log.
- **Catalogue.** Not called. The payment needs no title data.
- **Config.** No new loan rule is added to `config.py`. The limits and closed-day rules in the open questions are not decided, so they are not built.
- **Existing per-fine payment.** `POST /fines/{id}/pay` and its module function are left as they are until open question 1 is answered.

## Out of scope

- Building the change: code, migration and tests. This spec only describes it.
- Changing how fines are created or how much they are (intent, Out of scope).
- Sending mail. The outbox only queues the message; the mail service sends it.
- Removing or changing `POST /fines/{id}/pay`. Whether it stays is open question 1.
- Member self-service payment, closed-day checks, payment limits and any member-specific rules. None is decided (open questions 1, 3, 5 and 6), so none is built.
- Catalogue lookups.

## Open questions

1. (Intent question 1) Can members pay what they owe themselves? Does paying one fine at a time at the desk stay available?
2. (Intent question 2) If a payment fails halfway, is all of it undone? `docs/architecture.md` says an error rolls back the whole request, which points to yes. The intent still lists this as open, so it needs confirming before build.
3. (Intent question 3) Can payments be taken on closed days, such as Sundays or the extra closed dates?
4. (Intent question 4) What does the desk see on screen when a payment is refused? The refusal itself is settled (R5, R7, R13).
5. (Intent question 5) Is there a largest amount for one payment, or a limit on how often a member can pay?
6. (Intent question 6) Do any members have different payment rules?
7. (Intent question 7) Is anyone other than the member told when a payment is taken?
8. (Intent question 8) Why is this wanted now, and is there a deadline? This does not change the build.
9. Is a receipt_no unique across all members, or only within one member? If a different member sends a number that is already used, is that a replay (R9) or a new payment?
10. Does a replayed receipt (R9) write an audit entry or send a message? R9 and R13 imply it does neither, but no source says so directly.
11. For the audit entry (R12): which record kind and id does it name? A payment can cover several fines, so the choices are the member, the payment, or each fine. Which action name should it use?
12. Which error codes do the refusals use: a missing receipt_no, an amount below the minimum, an amount above the balance, and an unknown member? Should a successful payment return 200 or 201? The ticket does not say.
13. Is an amount of zero or less refused with 400, as the per-fine payment does, or handled another way? R15 covers only amounts that are not whole numbers.
14. "Oldest" (R8): is it the date the fine was created? How are fines created at the same moment ordered?
15. What exact wording does the member message have, and what kind name does its outbox row use? R10 and R11 fix only the amounts and the no-title rule.

## Answers from the requester

1. Question: (Intent question 1) Can members pay what they owe themselves? Does paying one fine at a time at the desk stay available?
   Answer: I don't know whether members can pay everything they owe themselves, or whether paying one fine at a time at the desk stays available.
2. Question: (Intent question 2) If a payment fails halfway, is all of it undone? `docs/architecture.md` says an error rolls back the whole request, which points to yes. The intent still lists this as open, so it needs confirming before build.
   Answer: I don't know whether a payment that fails halfway is undone.
3. Question: (Intent question 3) Can payments be taken on closed days, such as Sundays or the extra closed dates?
   Answer: I don't know whether payments can be taken on closed days.
4. Question: (Intent question 4) What does the desk see on screen when a payment is refused? The refusal itself is settled (R5, R7, R13).
   Answer: I don't know what the desk sees on screen when a payment is refused.
5. Question: (Intent question 5) Is there a largest amount for one payment, or a limit on how often a member can pay?
   Answer: I don't know of any largest amount for one payment or any limit on how often a member can pay.
6. Question: (Intent question 6) Do any members have different payment rules?
   Answer: I don't know whether any members have different payment rules.
7. Question: (Intent question 7) Is anyone other than the member told when a payment is taken?
   Answer: I don't know whether anyone other than the member is told when a payment is taken.
8. Question: (Intent question 8) Why is this wanted now, and is there a deadline? This does not change the build.
   Answer: I don't know why this is wanted now or whether there is a deadline.
9. Question: Is a receipt_no unique across all members, or only within one member? If a different member sends a number that is already used, is that a replay (R9) or a new payment?
   Answer: I don't know whether a receipt number is unique across all members, or whether a number used by another member counts as a replay.
10. Question: Does a replayed receipt (R9) write an audit entry or send a message? R9 and R13 imply it does neither, but no source says so directly.
   Answer: I don't know whether a replayed receipt writes an audit entry or sends a message.
11. Question: For the audit entry (R12): which record kind and id does it name? A payment can cover several fines, so the choices are the member, the payment, or each fine. Which action name should it use?
   Answer: I don't know which record kind, id or action name the audit entry uses.
12. Question: Which error codes do the refusals use: a missing receipt_no, an amount below the minimum, an amount above the balance, and an unknown member? Should a successful payment return 200 or 201? The ticket does not say.
   Answer: A missing or blank receipt_no gives 400, and an amount below 100 cents or above the balance gives 409. I don't know the unknown-member code or whether success returns 200 or 201.
13. Question: Is an amount of zero or less refused with 400, as the per-fine payment does, or handled another way? R15 covers only amounts that are not whole numbers.
   Answer: I don't know whether an amount of zero or less is refused with 400.
14. Question: "Oldest" (R8): is it the date the fine was created? How are fines created at the same moment ordered?
   Answer: I don't know whether "oldest" means the date the fine was created, or how fines created at the same moment are ordered.
15. Question: What exact wording does the member message have, and what kind name does its outbox row use? R10 and R11 fix only the amounts and the no-title rule.
   Answer: I don't know the exact wording of the member message or the outbox kind name.
