# Spec: One payment for everything owed

Status: draft

Sources: the ticket (`POST /members/{id}/payments`, with `{"amount_cents": 500, "receipt_no": "R-1"}` returning
`{"paid_cents": 500, "balance_cents": 0}`), `changes/cr14/intent.md`, and the policies in `docs/policies/`.
The intent's "Rules and limits" bullets have no numbers. They are cited here as bullet 1 to bullet 9, in the order
they are written in the intent.

## Requirements
### R1. Pay the whole balance, not one fine
A payment is taken against everything the member owes, which is the sum of the unpaid amount of all their fines, and
not against one fine chosen by the desk.
Source: intent, Rules and limits, bullet 1; intent, What they want, bullet 1; ticket
Example: given fine A owes 300 and fine B owes 200, when staff post amount_cents 500 with receipt_no "R-1" to the member's payments, then the reply is `paid_cents` 500 and `balance_cents` 0, and both fines are fully paid.

### R2. The amount is a positive whole number of cents
`amount_cents` must be an integer greater than zero. Any other value is refused with 400, and nothing is taken.
Source: intent, Rules and limits, bullet 2; `docs/policies/api.md` rules 2 and 3
Example: given the member owes 500, when staff post `amount_cents` "500" (a string) with receipt_no "R-1", then the reply is 400 and the balance is still 500.

### R3. Every payment carries a receipt number
`receipt_no` is required. A missing or empty one is refused with 400, and nothing is taken. Its exact format and
scope are open (Open question 1).
Source: intent, Rules and limits, bullet 3; intent, What they want, bullet 2; `docs/policies/api.md` rule 2
Example: given the member owes 500, when staff post `amount_cents` 500 with no receipt_no, then the reply is 400 and the balance is still 500.

### R4. The reply gives the amount taken and the balance still owed
A successful payment returns `paid_cents`, the amount taken from this payment, and `balance_cents`, what the member
still owes after it. Both are integers in cents. (Open question 2 asks whether `paid_cents` could mean something
else.)
Source: intent, Rules and limits, bullet 4; intent, What they want, bullet 3; ticket; `docs/policies/api.md` rule 3
Example: given the member owes 500 in one fine, when staff post `amount_cents` 500 with receipt_no "R-1", then the reply body is `{"paid_cents": 500, "balance_cents": 0}`.

### R5. A payment above the balance is refused
If the amount is more than the member owes, the payment is refused with 409 and nothing is taken.
Source: intent, Rules and limits, bullet 5; `docs/policies/api.md` rule 2 (409 for a library rule)
Example: given the member owes 500, when staff post `amount_cents` 600 with receipt_no "R-3", then the reply is 409, the balance is still 500, and no fine changes.

### R6. The oldest fine is paid off first
When a payment covers more than one fine, the oldest fine is paid in full before the next one receives anything, and
the remainder goes to the next fine in age order. (What "oldest" measures is open; Open question 12.)
Source: intent, Rules and limits, bullet 6
Example: given fine A, created 2026-10-01, owes 300, and fine B, created 2026-10-08, owes 200, when staff post `amount_cents` 400 with receipt_no "R-4", then fine A is fully paid, fine B has 100 paid and 100 owed, and the reply is `paid_cents` 400 and `balance_cents` 100.

### R7. The smallest payment is 100 cents
A payment below 100 cents is refused with 409 and nothing is taken, unless it clears the whole balance (see R8).
Source: intent, Rules and limits, bullet 9; `docs/policies/api.md` rule 2
Example: given the member owes 500, when staff post `amount_cents` 50 with receipt_no "R-5", then the reply is 409 and the balance is still 500.

### R8. A payment under 100 cents is allowed when it clears the balance
A payment below 100 cents is accepted when its amount equals the whole balance owed.
Source: intent, Rules and limits, bullet 9
Example: given the member owes 40, when staff post `amount_cents` 40 with receipt_no "R-6", then the reply is `paid_cents` 40 and `balance_cents` 0.

### R9. A receipt that was already used gets the first answer again
If a payment arrives with a receipt number that was already used, nothing is taken and the reply is the same as the
first reply, including its status and body. This check comes before the balance and minimum checks in R5 and R7.
(Whether "already used" is per member or library-wide is Open question 1. What a changed amount or member means is
Open question 8.)
Source: intent, Rules and limits, bullet 7
Example: given receipt "R-1" was used for a 500 payment and the member now owes 0, when the same request arrives again, then the reply is the first one, `paid_cents` 500 and `balance_cents` 0, and no fine or balance changes.

### R10. The member is told about each payment taken
Each payment taken queues one message to the member. The message gives the amount paid and the balance still owed,
each written like "$5.00".
Source: intent, Rules and limits, bullet 8; intent, What they want, bullet 4
Example: given the member owes 500, when staff post `amount_cents` 300 with receipt_no "R-7", then the outbox holds one new message for that member whose text contains "$3.00" and "$2.00".

### R11. The member's message names no title or author
The message contains amounts only. It never includes a title, an author or a work id.
Source: `docs/policies/privacy.md` rule 4
Example: given the member has an open loan of work "w1" (titled "Title of w1"), when a payment is taken, then the new outbox message does not contain "Title of w1" or "Author of w1".

### R12. Only staff take a payment
A member who calls the payments route, including for their own balance, is refused with 403, and nothing is taken.
Source: intent, Who it affects ("Desk staff, who take the money"); intent, Who may take a payment ("the desk takes the
payment"); `docs/policies/api.md` rule 2. Whether a member may pay their own balance is Open question 4.
Example: given the member owes 500, when member 3 posts `amount_cents` 500 with receipt_no "R-8" using their own sign-in, then the reply is 403 and the balance is still 500.

### R13. An unknown member is refused with 404
A payment for a member id that does not exist is refused with 404, and nothing is taken.
Source: `docs/policies/api.md` rule 2
Example: given no member 999 exists, when staff post `amount_cents` 500 with receipt_no "R-9" to `/members/999/payments`, then the reply is 404 and no payment is recorded.

### R14. Errors use the standard body
Every refusal in this change returns `{"error": {"code": ..., "message": ...}}`, built by raising `errors.Problem`
and not written by hand.
Source: `docs/policies/api.md` rule 1
Example: given the member owes 500, when staff post `amount_cents` 600 with receipt_no "R-3", then the body has an `error` object with a `code` and a `message`, and the status is 409.

### R15. A payment that fails part way takes nothing
Each request runs in one transaction, and an error rolls back all of it. A payment that fails part way therefore
leaves no change to any fine, no stored receipt, no audit entry and no message. What the desk sees is Open question 6.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back.")
Example: given the member owes 500 in one fine, when staff post `amount_cents` 500 with receipt_no "R-10" and the outbox write fails, then the fine's `paid_cents` is still 0, no receipt "R-10" is stored, no audit entry is added, and the balance is still 500.

### R16. Each payment taken writes one audit entry
Each payment taken writes one audit entry in the same transaction as the change. The entry names the staff id, the
action, the kind and id of the record, and the reason if one was given. (The action name and the record it names are
Open question 13.)
Source: `docs/policies/audit.md` rules 1 and 2
Example: given staff "s1" post a 500 payment with receipt_no "R-1" for member 3, then exactly one new audit entry names staff "s1" and has no reason, and it is written in the same transaction as the payment.

### R17. A refused payment or a repeated receipt writes no audit entry
A payment refused under R2, R3, R5, R7 or R12 writes nothing to the audit log. A repeated receipt under R9 takes
nothing and so changes nothing, and writes no new entry.
Source: `docs/policies/audit.md` rule 4 (refused actions write nothing); rule 1 (only changes are audited). The reading
for the repeated receipt is derived from rule 1 and is not stated in the intent.
Example: given the member owes 500, when staff post `amount_cents` 600 with receipt_no "R-3", then the reply is 409 and the audit log gains no row.

### R18. The application log never holds a member's name, email or card number
Any log line written for a payment request contains the member id, and never the member's name, email or card number.
Source: `docs/policies/privacy.md` rule 2
Example: given an unexpected error while member 3 (name "Asha Rao") pays, when the error is logged, then the log line contains "3" as the member id and does not contain "Asha Rao", the email address or the card number.

## Design notes
- **Route.** Add `POST /members/{id}/payments` in `routes()` in `lendline/app.py`. The handler follows `pay_fine`:
  it requires staff, reads the JSON body, calls one business function, records the audit entry, and returns the reply.
  It holds no business rules (`docs/architecture.md`).
- **Business module.** Add `lendline/payments.py`. It owns the receipt check, the minimum, the refusal, the oldest-first
  split, the replay, and the message text. The architecture says one module per table family, and this change adds
  one table family. The module must not import `app` or `web`.
- **Storage.** Add a new numbered migration, `lendline/migrations/002_payments.sql`, with a `payments` table that
  stores receipt_no, member_id, amount_cents, paid_cents, balance_cents and created_at. The stored reply is what lets
  a repeated receipt return the first answer (R9). Do not change `001_init.sql`, because the migrator applies each
  file once. The unique key depends on Open question 1.
- **Fines.** Payments update the existing `fines.paid_cents` column, so the `fines` table does not change. The
  oldest-first split needs a query that orders the member's open fines by age. `fines.for_member` orders by id, so
  it should not be reused for this. The total owed comes from the existing `fines.balance_cents`.
- **Money.** Every amount is an integer of cents. The "$X.XX" text is produced by one helper in `payments.py`, and only
  the message uses it.
- **Minimum.** `lendline/config.py` holds "loan rules that the library can change". Putting the 100-cent minimum there
  as a field is one option. A constant in `payments.py` is another. Either is acceptable, and the choice is the builder's.
- **Error codes.** Reuse `bad_request`, `refused`, `forbidden` and `not_found` from `errors.py`. The existing per-fine
  payment already refuses an over-payment with the code `too_much`, which is a precedent for R5. The codes for the
  other refusals are Open question 11.
- **Message and audit.** Queue the message with `outbox.send` and record the audit entry with `audit.record`. Both run
  inside the request's transaction, so R15 holds without extra code.
- **Time.** Use `ctx.clock` and `stamp()` only, as `clock.py` requires.
- **Tests.** Add `tests/test_payments.py` using the `lib` fixture in `tests/conftest.py`. Each requirement's example
  maps to one test. The fixture in `tests/test_fines.py` makes a single fine, so the multi-fine cases (R6) need two
  overdue loans.
- **Policies checked.** Applied: `api.md` rules 1, 2 and 3 (rules 4 and 5 do not apply, because the payment has no
  dates or lists); `audit.md` rules 1, 2 and 4 (rule 3 does not apply, because no scheduled job is involved);
  `privacy.md` rules 2 and 4 (rules 1 and 3 do not apply, because the change adds no read endpoint and logs no titles).
  `catalogue.md` does not apply, because the change never looks up a title.

## Out of scope
The intent says nothing about what is left out. The following is this spec's reading of the ticket and intent, and it
is not a decision of the product owner.
- Creating fines and late fees (`loans.give_back`, `fines.charge`, `fines.late_fee_cents`) are unchanged.
- The borrowing block at `block_at_cents` (`loans.borrow`) is unchanged.
- Holds are unchanged.
- Listing payments or receipts over HTTP is not part of this change.
- `POST /fines/{id}/pay` is left as it is until Open question 3 is answered.
- Reversing or refunding a payment is not mentioned anywhere, so it is not part of this change (Open question 15).
- The catalogue is not touched.

## Open questions
1. **Receipt numbers (intent).** Who issues them, the desk or a till? Must a receipt number be unique across the whole
   library, or only for one member? What format is allowed? This decides the unique key in R3 and R9.
2. **Reply (intent).** Does `paid_cents` mean the amount taken by this payment, as R4 reads the intent, or the total
   the member has paid so far? The ticket's example (500 paid, 500 taken) cannot tell the two apart.
3. **Per-fine payments (intent).** Should the desk still pay one fine at a time through `POST /fines/{id}/pay`? If
   yes, does the R7 minimum apply to it?
4. **Member self-payment (intent).** Can a member pay their own balance? R12 says staff only, and the intent does not
   say otherwise.
5. **Reason (intent).** Why is this wanted now, and what goes wrong today that it should fix? The ticket does not say.
6. **Failure (intent).** If a payment fails part way, what does the desk see? R15 fixes that nothing is taken, but not
   the reply.
7. **Timing (intent).** Can a payment be taken on a day the library is closed? `config.is_open` exists, but no
   requirement is written for it.
8. **Changed repeat (new).** If a receipt number is sent again with a different amount or a different member, is the
   answer the first reply (as R9 says), a refusal, or something else?
9. **Repeat message (new).** Does a repeated receipt send the member another message? R10 covers each payment taken, and
   a repeated receipt takes none, but the intent does not say so.
10. **Success status (new).** Does a successful payment return 200 or 201? The ticket gives only the body. The existing
    `POST /fines/{id}/pay` returns 200.
11. **Refusal codes and order (new).** What error codes do the R5 and R7 refusals use? When a payment is both above
    the balance and below 100 cents, which refusal comes first? Both are 409, so only the code differs.
12. **"Oldest" (new).** Is a fine's age its `created_at` or its `id`? `created_at` has one-second resolution, so two
    fines can share it. What breaks a tie?
13. **Audit entry (new).** What is the action name, and which record does the entry name: the member, the receipt, or
    each fine the payment touched? `docs/policies/audit.md` rule 2 needs a kind and an id.
14. **Message (new).** What is the message kind, and what are its exact words? The intent fixes only the amounts and
    the "$5.00" form.
15. **Reversal (new).** Can a payment be reversed or refunded? Nothing in the ticket or intent says.

## Answers from the requester

1. Question: **Receipt numbers (intent).** Who issues them, the desk or a till? Must a receipt number be unique across the whole library, or only for one member? What format is allowed? This decides the unique key in R3 and R9.
   Answer: I don't know who issues receipt numbers, whether they must be unique across the library, or what format is allowed. A blank receipt_no is refused with 400.
2. Question: **Reply (intent).** Does `paid_cents` mean the amount taken by this payment, as R4 reads the intent, or the total the member has paid so far? The ticket's example (500 paid, 500 taken) cannot tell the two apart.
   Answer: I don't know whether paid_cents is the amount this payment took or the total paid so far.
3. Question: **Per-fine payments (intent).** Should the desk still pay one fine at a time through `POST /fines/{id}/pay`? If yes, does the R7 minimum apply to it?
   Answer: I don't know whether the desk can still pay one fine at a time.
4. Question: **Member self-payment (intent).** Can a member pay their own balance? R12 says staff only, and the intent does not say otherwise.
   Answer: The desk takes the payment. I don't know whether members can pay their own balance.
5. Question: **Reason (intent).** Why is this wanted now, and what goes wrong today that it should fix? The ticket does not say.
   Answer: I don't know why this is wanted now or what goes wrong today.
6. Question: **Failure (intent).** If a payment fails part way, what does the desk see? R15 fixes that nothing is taken, but not the reply.
   Answer: I don't know what the desk sees if a payment fails partway through.
7. Question: **Timing (intent).** Can a payment be taken on a day the library is closed? `config.is_open` exists, but no requirement is written for it.
   Answer: I don't know whether a payment can be taken on a day the library is closed.
8. Question: **Changed repeat (new).** If a receipt number is sent again with a different amount or a different member, is the answer the first reply (as R9 says), a refusal, or something else?
   Answer: A repeated receipt number takes nothing and gets the same answer as the first time.
9. Question: **Repeat message (new).** Does a repeated receipt send the member another message? R10 covers each payment taken, and a repeated receipt takes none, but the intent does not say so.
   Answer: I don't know whether a repeated receipt sends the member another message.
10. Question: **Success status (new).** Does a successful payment return 200 or 201? The ticket gives only the body. The existing `POST /fines/{id}/pay` returns 200.
   Answer: I don't know whether a successful payment returns 200 or 201.
11. Question: **Refusal codes and order (new).** What error codes do the R5 and R7 refusals use? When a payment is both above the balance and below 100 cents, which refusal comes first? Both are 409, so only the code differs.
   Answer: Both refusals return 409. I don't know which code each uses or which refusal comes first.
12. Question: **"Oldest" (new).** Is a fine's age its `created_at` or its `id`? `created_at` has one-second resolution, so two fines can share it. What breaks a tie?
   Answer: I don't know whether a fine's age is its created_at or its id, or what breaks a tie.
13. Question: **Audit entry (new).** What is the action name, and which record does the entry name: the member, the receipt, or each fine the payment touched? `docs/policies/audit.md` rule 2 needs a kind and an id.
   Answer: I don't know what the audit action name is or which record the entry names.
14. Question: **Message (new).** What is the message kind, and what are its exact words? The intent fixes only the amounts and the "$5.00" form.
   Answer: The message shows the amount paid and what is still owed, written like $5.00. I don't know its kind or exact words.
15. Question: **Reversal (new).** Can a payment be reversed or refunded? Nothing in the ticket or intent says.
   Answer: I don't know whether a payment can be reversed or refunded.
