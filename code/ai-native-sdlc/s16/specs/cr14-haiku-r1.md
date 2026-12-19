# Spec: One payment for everything owed

Status: draft

Sources read: `changes/cr14/intent.md` (the accepted intent), the ticket "One payment for everything owed", `docs/architecture.md`, and every file in `docs/policies/` (api, audit, catalogue, privacy). Related code read: `lendline/fines.py`, `app.py`, `audit.py`, `outbox.py`, `errors.py`, `members.py`, `loans.py`, `config.py`, `db.py`, `migrations/001_init.sql`, and the tests for fines and the test helpers.

Ticket interface: `POST /members/{id}/payments` with `{"amount_cents": 500, "receipt_no": "R-1"}` returns `{"paid_cents": 500, "balance_cents": 0}`.

## Requirements

### R1. One amount for the member
The desk takes one amount for the member named in the path. The amount is applied across all of the member's fines, not given per fine, and the caller does not choose which fine it pays.
Source: intent, Rules and limits (bullet 2: "one amount for the member, not one amount per fine"); ticket interface.
Example: given member 7 owes 500 cents on fine A and 300 cents on fine B, when the desk posts `amount_cents` 800 with `receipt_no` "R-1", then the response is `paid_cents` 800 and `balance_cents` 0.

### R2. Amount is a positive whole number of cents
The amount must be an integer number of cents greater than zero. Any other value is refused with 400 and nothing is taken.
Source: intent, Rules and limits (bullet 1: "The amount is given in cents"); API policy 2 (400 for a malformed request) and API policy 3 (money is an integer number of cents in a field ending `_cents`). The zero and negative cases are read as malformed; see Open questions.
Example: given member 7 owes 500 cents on one fine, when the desk posts `amount_cents` "500" as a string, then the response is 400 and member 7 still owes 500 cents.

### R3. Every payment has a receipt number
A payment request must include a `receipt_no`. A request without one is refused with 400 and nothing is taken. The receipt number is stored with the payment.
Source: intent, Rules and limits (bullet 6: "Every payment has a receipt number") and "What they want" (bullet 2); intent, Problem (nothing records a receipt number today); ticket interface (`receipt_no`); API policy 2.
Example: given member 7 owes 500 cents on one fine, when the desk posts `amount_cents` 500 with no `receipt_no`, then the response is 400 and member 7 still owes 500 cents.

### R4. Only staff take a payment
Only a caller who is staff may take a payment. Any other caller is refused with 403 and nothing is taken.
Source: ticket title and interface ("Let the desk take one payment"); intent, Who it affects (desk staff take the payment at the counter); API policy 2 (403 for the wrong caller). Whether members may pay for themselves is not decided; see Open questions. The 403 also keeps the balance in the response from a caller who may not see it (privacy policy 1).
Example: given member 7 owes 500 cents on one fine, when member 7 posts `amount_cents` 500 with `receipt_no` "R-1" as themselves, then the response is 403 and member 7 still owes 500 cents.

### R5. Unknown member is not found
A payment for a member id that does not exist is refused with 404 and nothing is taken.
Source: API policy 2 (404 for something that doesn't exist).
Example: given no member with id 99, when the desk posts `amount_cents` 500 with `receipt_no` "R-1" to `/members/99/payments`, then the response is 404 and no payment, receipt, fine change, audit entry or message is recorded.

### R6. Oldest fine is paid first
The amount is applied to the member's fines in order, oldest first. Each fine is paid in full before the next one is paid. The amount stops being applied when it is used up or when nothing more is owed.
Source: intent, Rules and limits (bullet 3: "paying off the oldest fine first and then the next"). "Oldest" is read as the earlier fine creation time; see Open questions for ties.
Example: given member 7 has fine A created 2026-10-05 with 300 cents owed and fine B created 2026-10-12 with 400 cents owed, when the desk posts `amount_cents` 500 with `receipt_no` "R-2", then fine A is fully paid, fine B has 200 cents owed, and the response is `paid_cents` 500 and `balance_cents` 200.

### R7. Partial payment is at least 100 cents
A payment that does not clear the whole balance must be at least 100 cents. A smaller partial payment is refused with 409 and nothing is taken. The exception is in R8.
Source: intent, Rules and limits (bullet 4: "A partial payment must be at least 100 cents, unless it clears the whole balance"). The 409 status is read from API policy 2 (409 when a library rule refuses a valid request); the intent does not state the status. See Open questions.
Example: given member 7 owes 1000 cents on one fine, when the desk posts `amount_cents` 99 with `receipt_no` "R-3", then the response is 409 and member 7 still owes 1000 cents.

### R8. A payment that clears the balance may be any amount
A payment equal to everything the member owes is accepted even when it is under 100 cents. The payment then clears the whole balance.
Source: intent, Rules and limits (bullet 4, the exception "unless it clears the whole balance").
Example: given member 7 owes 60 cents on one fine, when the desk posts `amount_cents` 60 with `receipt_no` "R-4", then the response is `paid_cents` 60 and `balance_cents` 0.

### R9. Payment above the balance is refused
A payment larger than what the member owes is refused with 409, and nothing is taken.
Source: intent, Rules and limits (bullet 5: "A payment larger than what the member owes is refused with a 409 response, and nothing is taken").
Example: given member 7 owes 500 cents on one fine, when the desk posts `amount_cents` 600 with `receipt_no` "R-5", then the response is 409 and member 7 still owes 500 cents.

### R10. A repeated receipt number returns the first answer
If a payment arrives with a receipt number that has already been used, it takes nothing and returns the same answer as the first request. The fines, the receipt record, the audit log and the messages do not change.
Source: intent, Rules and limits (bullet 7: "the second request takes nothing and gets the same answer as the first").
Example: given member 7 owes 1000 cents on one fine and a payment of 500 with `receipt_no` "R-1" has already been taken (answer: `paid_cents` 500, `balance_cents` 500), when the desk posts `amount_cents` 500 with `receipt_no` "R-1" again, then the response is `paid_cents` 500 and `balance_cents` 500, and the fine still shows 500 cents paid.

### R11. The result shows the amount paid and the balance
A successful payment returns `paid_cents`, the amount the payment took, and `balance_cents`, what the member still owes after the payment. Both amounts are whole cents, and the field names end in `_cents`.
Source: intent, Rules and limits (bullet 8: "The result shows the amount paid and the balance still owed") and What they want (bullet 3); ticket interface; API policy 3. The meaning of `paid_cents` is not decided; see Open questions.
Example: given member 7 owes 500 cents on one fine, when the desk posts `amount_cents` 500 with `receipt_no` "R-1", then the response is `paid_cents` 500 and `balance_cents` 0.

### R12. The member is sent a message after a payment
After a successful payment, one message for the member is queued. It states the amount paid and the amount still owed, in dollars and cents with two decimal places (for example "$5.00"). It names no title, author or work id.
Source: intent, Rules and limits (bullet 9: the member is sent a message with amounts in dollars and cents); privacy policy 4 (messages go out by post, text and email and never contain a title or an author); architecture (`outbox.py` queues the message and does not send it).
Example: given member 7 owes 1000 cents on one fine, when the desk posts `amount_cents` 500 with `receipt_no` "R-1", then one outbox message for member 7 is queued whose text includes "$5.00" as paid and "$5.00" as still owed, and includes no title or author.

### R13. Each successful payment writes one audit entry
Each successful payment by staff writes exactly one audit entry, in the same transaction as the payment. The entry names the staff id, the action, the kind and id of the record, and the reason if one was given.
Source: audit policy 1 (every staff change to a member's fines writes one audit entry in the same transaction) and audit policy 2 (what the entry names). The action name and the record kind and id are not decided; see Open questions.
Example: given member 7 owes 500 cents on one fine, when staff member "s1" posts `amount_cents` 500 with `receipt_no` "R-1", then the audit log gains exactly one entry with staff id "s1" and the payment was recorded in the same request.

### R14. Refused payments write nothing
A refused payment writes no audit entry and queues no message. This covers the refusals in R2, R3, R4, R5, R7 and R9. A repeated receipt (R10) also writes no audit entry and queues no message.
Source: audit policy 4 (a refused action writes nothing); intent, Rules and limits (bullet 5, "nothing is taken"); intent, Rules and limits (bullet 9, a message is sent after a payment). The repeated-receipt case is read from audit policy 1, since a repeat changes nothing; see Open questions.
Example: given member 7 owes 500 cents on one fine, when the desk posts `amount_cents` 600 with `receipt_no` "R-6", then the response is 409, and the audit log and the outbox gain no rows.

### R15. A payment is recorded all or nothing
The payment, its receipt number, the fine changes, the audit entry and the message are recorded in one transaction. If any part fails, the whole request is rolled back and none of them is kept.
Source: architecture ("Each request runs in one transaction. An error rolls the whole request back."). Whether a later failure of the member's message affects the payment is not decided; see Open questions.
Example: given member 7 owes 500 cents on one fine and recording the message fails, when the desk posts `amount_cents` 500 with `receipt_no` "R-1", then the response is an error and member 7 still owes 500 cents, with no payment, no audit entry and no message recorded.

### R16. Errors use the standard body
Every refusal and error from this endpoint returns the standard error body, with a code and a message, and the status set by the requirement that refuses it (R2, R3, R4, R5, R7 or R9).
Source: API policy 1 (errors use `{"error": {"code": ..., "message": ...}}` and are raised through the shared error type, not built by hand).
Example: given member 7 owes 500 cents on one fine, when the desk posts `amount_cents` 600 with `receipt_no` "R-5", then the response status is 409 and the body has an `error` object with a `code` and a `message`.

### R17. Logs carry the member id, not personal details
Anything this change writes to the application log about a payment carries the member id only. It never carries the member's name, email or card number.
Source: privacy policy 2 (never write a member's name, email or card number to the application log; member ids are fine).
Example: given a payment for member 7 by staff "s1" that hits an unexpected error, when the error is logged, then the log line names the request path "/members/7/payments" and contains no name, email or card number of member 7.

## Design notes

Changes (what changes and why). No code is specified here.

- **Route and handler.** One new route, `POST /members/{id}/payments`, added in `app.py` next to the existing routes. The handler stays thin, as `docs/architecture.md` asks: it checks the caller, passes the request to one business function and returns that result.
- **Business module.** Add a module for the payments table family, for example `payments.py`, following "one module per table family" in `docs/architecture.md`. It owns the rules in R1 to R12 and R14, and it calls `fines.py` for the fine list and the balance, and `audit.py` and `outbox.py` for the entry and the message. It must not import `app` or `web`. The existing `fines.pay` stays as it is for now (see Open questions).
- **Data.** A new numbered migration after `001_init.sql` adds a payments table. It holds the member, the receipt number, the amount, the `paid_cents` and `balance_cents` returned, and the time. The receipt number needs a uniqueness rule, and its scope depends on the open question on uniqueness. The table is needed because nothing records a receipt number today (intent, Problem).
- **Applying the money.** The fine changes use the existing `fines.paid_cents` column, updated oldest first. Order fines by creation time, then by id, so that the order is stable. The id tie-break is a design choice, flagged in Open questions. An optional record of which fine got how much per payment would help an audit or a replay; it is not required by the intent.
- **Balance.** Use the existing `fines.balance_cents` for the member's total, so `balance_cents` and the borrowing block in `loans.py` read the same figure. Paying the total down also lifts the borrowing block on the next loan, with no change in `loans.py`.
- **Replay before the balance check.** A repeated receipt must return the first answer even when the balance has since changed, for example after a full payment. So the receipt lookup has to run before the over-payment check (R9). Otherwise a repeat after the balance reached zero would be refused with 409, which is the wrong answer. Storing the answer on the payment row lets the replay return exactly what the first request returned.
- **Checks in order.** The caller is checked first (R4), then the member exists (R5), then the body (R2, R3), then the receipt lookup (R10), then the money rules (R7 to R9). Precedence between these is not in the intent; see Open questions.
- **Message text.** Build the dollars-and-cents text in the payments module, not in `outbox.py`, which only queues. The text uses amounts only, which satisfies privacy policy 4 without looking up any title.
- **Clock.** Times come from `clock.py` only, as `docs/architecture.md` requires.
- **Transactions and errors.** No extra transaction handling: `app.py` already wraps each request in one transaction and rolls back on error (R15). Use the shared error helpers so the body matches API policy 1.
- **Audit.** The payment calls `audit.record` in the same request, so it shares the transaction. The existing `fine.pay` route records its own audit entry in the handler; the new route should record its entry inside the business function, so the audit is part of the same unit as the payment.
- **Tests.** The examples above can become tests in a new payments test file, using the existing `Library` helper in `tests/conftest.py` to set up members and fines and to advance the clock.

Policies checked, and how they apply:

- API policy 1 (errors): applies, R16.
- API policy 2 (400, 403, 404, 409): applies, R2, R3, R4, R5, R7, R9.
- API policy 3 (cents, `_cents` names): applies, R2, R11.
- API policy 4 (dates and times): does not apply; the request and response carry no dates.
- API policy 5 (lists): does not apply; no list is returned.
- Audit policy 1 and 2 (one entry, same transaction, what it names): applies, R13.
- Audit policy 3 (scheduled jobs write no entries): does not apply; a payment is taken by staff, not by a scheduled job.
- Audit policy 4 (refused writes nothing): applies, R14.
- Catalogue policy: does not apply; no title or work id is read.
- Privacy policy 1 (only member and staff read a member's fines): applies to the balance in the response, R4.
- Privacy policy 2 (no name, email or card number in the app log): applies, R17.
- Privacy policy 3 (no title or author next to a member id in logs or audit): does not apply; a payment touches no title or work id.
- Privacy policy 4 (outbox messages carry no title or author): applies, R12.
- Architecture (thin handlers, one module per table family, one transaction, clock, outbox queues only): applies, R15 and the design notes.

## Out of scope

- Building the change. This spec only says what is wanted, and the code and tests are for a later step.
- Anything the requester has not raised. Points that are not decided are listed under Open questions, not treated as out of scope.

## Open questions

Carried from the intent (not decided there):

1. What is a receipt number, and who issues it? (Affects R3 and the uniqueness rule in the design notes.)
2. Is a receipt number unique across all members, or only within one member? (Affects R10 and the uniqueness constraint.)
3. Who may take a payment: desk staff only, as the fine-by-fine payment is today, or members too? (Affects R4.)
4. In the result, do `paid_cents` and `balance_cents` mean this payment only, or the member's total? R11 and the example in R11 hold either way only when no earlier payment exists; this must be decided. (Affects R11.)
5. Should the existing fine-by-fine payment (`/fines/{id}/pay`) stay, or be replaced? (Affects the design notes; this spec leaves it unchanged.)
6. What exact words does the desk see when a payment is refused, and what error codes are used? (Affects R16.)
7. Can a payment be taken on a day the library is closed? The config already holds closed days; no rule for payments is stated. (Not in R1 to R17.)
8. When a receipt number is sent again, does the member get a second message, or none? (Affects R10 and R14.)
9. If a payment cannot be fully recorded, for example because the member's message fails, does the payment still count? R15 covers failures inside the request only. (Affects R15.)
10. Is there a limit on how many payments a member can make, or on how much can be paid in a day or a week? (Not in R1 to R17.)
11. Does anyone else need to know about a payment, such as an accounts or finance team, and if so, what do they need? (Not in R1 to R17.)

Raised by this spec (the intent does not settle them):

12. The status for a partial payment under 100 cents (R7) is read as 409 from API policy 2. The intent names only the 409 for an overpayment. Confirm that 409 is right, or say 400.
13. Zero and negative amounts (R2) are read as malformed and refused with 400. Confirm.
14. Format of `receipt_no`: is it required text, what characters are allowed, and what is the maximum length? R3 only says it must be present.
15. "Oldest" (R6): fines have a creation time but no other order. If two fines have the same creation time, which is paid first? The design notes use the id as the tie-break; confirm.
16. What is the audit action name, and what kind and id does the audit entry name, given that one payment touches several fines and there is no payment record yet? (R13.)
17. A repeated receipt (R10) with a different amount, or for a different member, under the same receipt number: is it refused, or does it return the first answer? The intent covers only the same request sent again.
18. Does a repeated receipt write an audit entry? R14 reads audit policy 1 as "no change, no entry". Confirm.
19. The kind of the outbox message (R12) and its wording beyond the two amounts.
20. If the member's message fails after the payment is recorded (intent open question 9), should the payment be rolled back? R15 rolls back only for failures inside the request.
21. Precedence when more than one check fails at once (for example an unknown member and a missing receipt number): which status is returned first? The design notes suggest an order; confirm.
22. Two payments for the same member arriving at the same time: is there a rule for which one wins, or is it left to the database? The intent does not say.

## Answers from the requester

1. Question: What is a receipt number, and who issues it? (Affects R3 and the uniqueness rule in the design notes.)
   Answer: It's the number the till sends with each payment, and it's required. I don't know who issues it.
2. Question: Is a receipt number unique across all members, or only within one member? (Affects R10 and the uniqueness constraint.)
   Answer: I don't know whether receipt numbers are unique across all members.
3. Question: Who may take a payment: desk staff only, as the fine-by-fine payment is today, or members too? (Affects R4.)
   Answer: The desk takes the payment. I don't know whether members can pay themselves.
4. Question: In the result, do `paid_cents` and `balance_cents` mean this payment only, or the member's total? R11 and the example in R11 hold either way only when no earlier payment exists; this must be decided. (Affects R11.)
   Answer: I don't know whether paid_cents and balance_cents mean this payment or the member's total.
5. Question: Should the existing fine-by-fine payment (`/fines/{id}/pay`) stay, or be replaced? (Affects the design notes; this spec leaves it unchanged.)
   Answer: I don't know whether the fine-by-fine payment stays.
6. Question: What exact words does the desk see when a payment is refused, and what error codes are used? (Affects R16.)
   Answer: Overpaying and paying under the minimum are refused with 409, and a missing or blank receipt number gets 400. I don't know the exact words.
7. Question: Can a payment be taken on a day the library is closed? The config already holds closed days; no rule for payments is stated. (Not in R1 to R17.)
   Answer: I don't know whether payments can be taken on a closed day.
8. Question: When a receipt number is sent again, does the member get a second message, or none? (Affects R10 and R14.)
   Answer: I don't know whether a repeated receipt sends a second message.
9. Question: If a payment cannot be fully recorded, for example because the member's message fails, does the payment still count? R15 covers failures inside the request only. (Affects R15.)
   Answer: I don't know whether the payment still counts if the member's message fails.
10. Question: Is there a limit on how many payments a member can make, or on how much can be paid in a day or a week? (Not in R1 to R17.)
   Answer: I don't know whether there are limits on payments.
11. Question: Does anyone else need to know about a payment, such as an accounts or finance team, and if so, what do they need? (Not in R1 to R17.)
   Answer: I don't know whether anyone else needs to know about a payment.
12. Question: The status for a partial payment under 100 cents (R7) is read as 409 from API policy 2. The intent names only the 409 for an overpayment. Confirm that 409 is right, or say 400.
   Answer: Yes, a payment under 100 cents is refused with 409, unless it clears the whole balance.
13. Question: Zero and negative amounts (R2) are read as malformed and refused with 400. Confirm.
   Answer: I don't know whether zero or negative amounts are refused with 400.
14. Question: Format of `receipt_no`: is it required text, what characters are allowed, and what is the maximum length? R3 only says it must be present.
   Answer: It's required, and a blank one is refused with 400. I don't know which characters are allowed or the maximum length.
15. Question: "Oldest" (R6): fines have a creation time but no other order. If two fines have the same creation time, which is paid first? The design notes use the id as the tie-break; confirm.
   Answer: I don't know which fine is paid first when two have the same creation time.
16. Question: What is the audit action name, and what kind and id does the audit entry name, given that one payment touches several fines and there is no payment record yet? (R13.)
   Answer: I don't know the audit action name or what the audit entry names.
17. Question: A repeated receipt (R10) with a different amount, or for a different member, under the same receipt number: is it refused, or does it return the first answer? The intent covers only the same request sent again.
   Answer: I don't know whether a repeated receipt with a different amount or member is refused.
18. Question: Does a repeated receipt write an audit entry? R14 reads audit policy 1 as "no change, no entry". Confirm.
   Answer: I don't know whether a repeated receipt writes an audit entry.
19. Question: The kind of the outbox message (R12) and its wording beyond the two amounts.
   Answer: It's a message with the amount paid and what is still owed, written like $5.00. I don't know its kind or any other wording.
20. Question: If the member's message fails after the payment is recorded (intent open question 9), should the payment be rolled back? R15 rolls back only for failures inside the request.
   Answer: I don't know whether the payment is rolled back if the member's message fails.
21. Question: Precedence when more than one check fails at once (for example an unknown member and a missing receipt number): which status is returned first? The design notes suggest an order; confirm.
   Answer: I don't know which check is applied first when several fail.
22. Question: Two payments for the same member arriving at the same time: is there a rule for which one wins, or is it left to the database? The intent does not say.
   Answer: I don't know whether there is a rule for two payments arriving at the same time.
