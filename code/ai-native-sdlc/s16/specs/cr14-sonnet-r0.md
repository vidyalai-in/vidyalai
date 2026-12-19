# Spec: One payment for everything a member owes

Status: draft

## Requirements

Interface (from the ticket): `POST /members/{id}/payments` with `{"amount_cents": 500, "receipt_no": "R-1"}` returns
`{"paid_cents": 500, "balance_cents": 0}`.

In the examples, "staff s1" is a signed-in member of staff, M is a member, and "owes 500" means that M's unpaid fines
add up to 500 cents.

### R1. One payment against the whole balance
`POST /members/{id}/payments` takes one payment against everything the member owes across all their fines, not against
a single fine.
Source: ticket; intent, rules
Example: given M owes 500 on two fines (300 and 200), when staff s1 posts `{"amount_cents": 500, "receipt_no": "R-1"}`,
then both fines are fully paid and M's `balance_cents` is 0.

### R2. The answer to the desk
A payment that is taken returns `paid_cents`, the amount taken by this payment, and `balance_cents`, what the member
still owes on all fines afterwards.
Source: ticket; intent, rules
Example: given M owes 500, when staff s1 posts `{"amount_cents": 200, "receipt_no": "R-1"}`, then the body is
`{"paid_cents": 200, "balance_cents": 300}`.

### R3. Only desk staff take it
Only staff can make this request. Any other caller gets 403, including the member who owes the money, and nothing is
taken.
Source: intent, rules; docs/policies/api.md rule 2; docs/policies/privacy.md rule 1
Example: given M owes 500, when M posts `{"amount_cents": 500, "receipt_no": "R-1"}` for themself, then the status is
403 and M still owes 500.

### R4. Unknown member
A payment for a member who doesn't exist gets 404.
Source: docs/policies/api.md rule 2
Example: given there is no member 999, when staff s1 posts `{"amount_cents": 500, "receipt_no": "R-1"}` to
`/members/999/payments`, then the status is 404.

### R5. A receipt number is required
Each payment carries a receipt number in `receipt_no`. A request without one is malformed: it gets 400 and nothing is
taken.
Source: intent, rules; docs/policies/api.md rule 2
Example: given M owes 500, when staff s1 posts `{"amount_cents": 500}`, then the status is 400 and M still owes 500.

### R6. The amount is whole cents
`amount_cents` is an integer number of cents. A request where it is missing or isn't an integer gets 400 and nothing is
taken.
Source: docs/policies/api.md rules 2 and 3
Example: given M owes 500, when staff s1 posts `{"amount_cents": "500", "receipt_no": "R-1"}`, then the status is 400
and M still owes 500.

### R7. Smallest part payment
A payment of less than the total owed is accepted only if it is at least 100 cents. Below that it is refused with 409
and nothing is taken (R8 is the exception).
Source: intent, rules; docs/policies/api.md rule 2
Example: given M owes 500, when staff s1 posts `{"amount_cents": 99, "receipt_no": "R-1"}`, then the status is 409 and
M still owes 500. With `amount_cents` 100 instead, it is taken and `balance_cents` is 400.

### R8. A small payment that clears the balance
A payment smaller than 100 cents is accepted when it clears the member's whole balance.
Source: intent, rules
Example: given M owes 60, when staff s1 posts `{"amount_cents": 60, "receipt_no": "R-1"}`, then the body is
`{"paid_cents": 60, "balance_cents": 0}`.

### R9. No overpayment
A payment of more than the member owes is refused with 409 and nothing is taken. This includes a member who owes
nothing.
Source: intent, rules; docs/policies/api.md rule 2
Example: given M owes 500, when staff s1 posts `{"amount_cents": 501, "receipt_no": "R-1"}`, then the status is 409 and
M still owes 500. Given M owes 0, a payment of 100 also gets 409.

### R10. Oldest fine first
The money goes to the oldest fine first, then to the next.
Source: intent, rules
Example: given M has a fine of 300 created on 2026-10-01 and a fine of 200 created on 2026-11-01, both unpaid, when
staff s1 pays 400 with receipt R-1, then the first fine has `paid_cents` 300 and the second has `paid_cents` 100.

### R11. A repeated receipt number
If a receipt number that has already paid is sent again, nothing is taken and the desk gets the same answer as for the
first payment. This holds even if the balance has changed since.
Source: intent, rules
Example: given M owed 500 and staff s1 paid 500 with receipt R-1, when the same request is sent again, then the body is
again `{"paid_cents": 500, "balance_cents": 0}` with the same status (not a 409 for overpaying), and no fine changes.
A repeat also adds no message and no audit entry, since nothing was taken or changed.

### R12. Message to the member
After a payment is taken, the member gets one message stating the amount paid and what is still owed, both written
like $5.00. A refused or repeated request sends none.
Source: intent, what they want and rules
Example: given M owes 750, when staff s1 pays 500, then one outbox message for M is added, containing `$5.00` as the
amount paid and `$2.50` as still owed. When nothing is left, the amount still owed reads `$0.00`.

### R13. No titles or authors in the message
The message never contains a title or an author; if it mentions items at all, it gives a count such as "1 item".
Source: docs/policies/privacy.md rule 4
Example: given M's fine is for a late copy of a work titled "Title of w1" by "Author of w1", when staff s1 takes a
payment, then the outbox body contains neither string.

### R14. The payment is audited
A payment that is taken is recorded in the audit log with `audit.record`, in the same transaction as the change. The
entry names the staff id, the action, the kind and id of the record, and the reason if one was given (this request has
no reason field). For how many entries a payment over several fines writes, see open question 1.
Source: docs/policies/audit.md rules 1 and 2
Example: given M has one fine of 500, when staff s1 pays 500, then an audit entry exists with staff id `s1`, a payment
action and the kind and id of the record paid.

### R15. A refused payment is not audited
A refused request writes no audit entry.
Source: docs/policies/audit.md rule 4
Example: given M owes 500, when staff s1 tries to pay 501 and gets 409, then the audit log has no new entry.

### R16. All or nothing
If a payment fails partway, the whole of it is undone: fines, receipt number, message and audit entry.
Source: docs/architecture.md (one transaction per request); docs/policies/audit.md rule 1
Example: given M owes 500 on two fines and writing the message is made to fail, when staff s1 pays 500, then the status
is 500, both fines are unpaid, there is no audit entry, and sending R-1 again later takes the payment.

### R17. Standard error body
Every refusal and error uses `{"error": {"code": "...", "message": "..."}}`, raised as `errors.Problem`.
Source: docs/policies/api.md rule 1
Example: given M owes 0, when staff s1 pays 100, then the body has `error.code` and `error.message` and no
`paid_cents`.

### R18. No personal details in the application log
The application log never gets a member's name, email or card number. Member ids are allowed.
Source: docs/policies/privacy.md rule 2
Example: given M is "Asha Rao" with email m1@example.org and card C00001, when a payment for M fails unexpectedly, then
the captured log contains none of those three values.

### R19. No borrowing details beside a member id in logs
Neither the application log nor the audit log puts a title, author or work id next to a member id.
Source: docs/policies/privacy.md rule 3
Example: given M's fine is for a late copy of work `w1`, when staff s1 takes a payment, then no log line or audit entry
for it contains `w1`, its title or its author.

## Design notes

- `app.py`: a new route. The handler stays thin: require staff, read the body, call one business function, write the
  audit entry, return the result. It must write no audit entry for a repeated receipt (R11), so the business function
  has to tell it whether anything was taken.
- `fines.py`: the business rules belong here, as fines are its table: check the member exists, check the receipt,
  apply the limits, spread the money over unpaid fines oldest first, and queue the message. The repeat check has to come
  before the balance checks, or a resend after full payment would be refused.
- `migrations/`: a new numbered migration. Nothing stores receipt numbers today. It needs a record of each payment
  taken, with the receipt number (unique), the member, the amount, the balance left and the time, so that a repeat can
  return the first answer even after the balance has changed.
- `outbox.py`: used as it is, with a new message kind. Amounts are stored in cents and need formatting as dollars.
- `audit.py`: used as it is. `entity_id` is an integer, so the receipt number can't serve as the record id.
- `fines.balance_cents` already gives the total owed. A payment lowers it, which also affects the existing borrowing
  block at 1000 cents.
- The existing `POST /fines/{id}/pay` is left as it is unless open question 2 decides otherwise.
- The legacy catalogue isn't needed, so docs/policies/catalogue.md doesn't apply. The response has no dates or lists,
  so API rules 4 and 5 don't apply. There is no scheduled job, so audit rule 3 doesn't apply.

## Out of scope

- Changing how fines are created or how much they are.

## Open questions

Questions 1 to 6 affect what gets built or tested and should be answered first.

1. Does a payment spread over several fines write one audit entry for the payment, or one per fine changed? Audit rule
   1 says "every change" writes one entry and can be read either way. This also decides the action name and record kind.
2. Does paying one fine at a time (`POST /fines/{id}/pay`) stay available? If so, do the 100-cent minimum, receipt
   number and message apply to it? Today it has none of them.
3. R11 read literally also covers a receipt number sent again with a different amount or for a different member: the
   desk would get the first payment's answer and nothing would be taken. Is that intended, or should it be refused?
4. Does a refused request use up its receipt number, or can the same number be sent again with a corrected amount?
5. What is returned for an `amount_cents` of 0 or less, including 0 from a member who owes nothing? The single-fine
   payment answers 400 today.
6. What success status does the endpoint return, 200 or 201?
7. What makes a `receipt_no` valid? Is an empty string or a number accepted, and is there a length limit or format? Are
   numbers unique for all time, or can the desk's numbering start again?
8. Which of two fines created at the same moment counts as older?
9. What are the exact wording of the member's message and the error codes for the two 409 refusals?
10. Can payments be taken on closed days, such as Sundays or extra closed dates?
11. What does the desk see on screen when a payment is refused? The API answer is set by R7, R9 and R17; the screen
    is not described anywhere.
12. Is there a largest amount for one payment, or a limit on how often a member can pay?
13. Do any members have different payment rules?
14. Is anyone other than the member told after a payment is taken?
15. Why is this wanted now, and is there a deadline?

## Answers from the requester

1. Question: Does a payment spread over several fines write one audit entry for the payment, or one per fine changed? Audit rule 1 says "every change" writes one entry and can be read either way. This also decides the action name and record kind.
   Answer: I don't know whether a payment spread over several fines writes one audit entry or one per fine changed.
2. Question: Does paying one fine at a time (`POST /fines/{id}/pay`) stay available? If so, do the 100-cent minimum, receipt number and message apply to it? Today it has none of them.
   Answer: I don't know whether paying one fine at a time stays available, or whether the minimum, receipt number and message would apply to it.
3. Question: R11 read literally also covers a receipt number sent again with a different amount or for a different member: the desk would get the first payment's answer and nothing would be taken. Is that intended, or should it be refused?
   Answer: I don't know whether a receipt number sent again with a different amount or for a different member should be refused.
4. Question: Does a refused request use up its receipt number, or can the same number be sent again with a corrected amount?
   Answer: I don't know whether a refused request uses up its receipt number.
5. Question: What is returned for an `amount_cents` of 0 or less, including 0 from a member who owes nothing? The single-fine payment answers 400 today.
   Answer: I don't know what a payment of 0 or less returns.
6. Question: What success status does the endpoint return, 200 or 201?
   Answer: I don't know whether the endpoint returns 200 or 201.
7. Question: What makes a `receipt_no` valid? Is an empty string or a number accepted, and is there a length limit or format? Are numbers unique for all time, or can the desk's numbering start again?
   Answer: A missing or blank receipt_no gets a 400. I don't know whether numbers are accepted, whether there is a length or format limit, or whether numbers are unique for all time.
8. Question: Which of two fines created at the same moment counts as older?
   Answer: I don't know which of two fines created at the same moment counts as older.
9. Question: What are the exact wording of the member's message and the error codes for the two 409 refusals?
   Answer: The member gets the amount paid and what is still owed, written like $5.00, but I don't know the exact wording. Both refusals are 409, but I don't know their exact messages.
10. Question: Can payments be taken on closed days, such as Sundays or extra closed dates?
   Answer: I don't know whether payments can be taken on closed days.
11. Question: What does the desk see on screen when a payment is refused? The API answer is set by R7, R9 and R17; the screen is not described anywhere.
   Answer: I don't know what the desk sees on screen when a payment is refused.
12. Question: Is there a largest amount for one payment, or a limit on how often a member can pay?
   Answer: I don't know of any largest amount for one payment or any limit on how often a member can pay.
13. Question: Do any members have different payment rules?
   Answer: I don't know whether any members have different payment rules.
14. Question: Is anyone other than the member told after a payment is taken?
   Answer: I don't know whether anyone other than the member is told after a payment is taken.
15. Question: Why is this wanted now, and is there a deadline?
   Answer: I don't know why this is wanted now or whether there is a deadline.
