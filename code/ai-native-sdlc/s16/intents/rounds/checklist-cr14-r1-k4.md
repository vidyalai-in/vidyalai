# Intent: One payment for everything a member owes

Status: draft

## Problem

A member can owe money on several fines at once. Today the desk takes payments one fine at a time: a payment is
made against a single fine and is refused if it is more than what that fine still has owed. To settle a member who
owes on three fines, the desk has to take three separate payments. Nothing in the system today records a receipt
number with a payment.

The ticket asks for one payment that covers everything the member owes. It does not say why beyond that.

## Who it affects

- Library desk staff, who take the payment at the counter.
- Members who owe money on fines.

Nothing else has been named yet. Whether members can pay for themselves is not known yet. See Open questions.

## What they want

- The desk can take one payment from a member, and the payment counts against what the member owes overall, not
  against one fine.
- Each payment is recorded with a receipt number.
- After the payment, the desk sees how much was paid and how much the member still owes.
- Example from the ticket: a payment of 500 cents with receipt "R-1" leaves the member owing nothing, and the desk
  sees 500 paid and a balance of 0.

## Rules and limits

- The amount is given in cents.
- The payment is one amount for the member, not one amount per fine.
- A payment may be less than the full amount owed. It reduces what the member owes, paying off the oldest fine
  first and then the next.
- A partial payment must be at least 100 cents, unless it clears the whole balance.
- A payment larger than what the member owes is refused with a 409 response, and nothing is taken.
- Every payment has a receipt number.
- If the same receipt number is sent again, the second request takes nothing and gets the same answer as the first.
- The result shows the amount paid and the balance still owed.
- The member is sent a message after a payment. It gives the amount paid and what is still owed, with amounts
  written as dollars and cents, for example $5.00.

## Out of scope

- Building it. This document only says what is wanted.
- Anything the requester has not raised. Points that are not yet decided are listed under Open questions, not
  treated as out of scope.

## Open questions

- What is a receipt number, and who issues it?
- Is a receipt number unique across all members, or only within one member?
- Who may take a payment: desk staff only, as the fine-by-fine payment is today, or members too? (Not known yet.)
- In the result, do "paid" and "balance" mean this payment only, or the member's total? (Not known yet.)
- Should the existing payment that works one fine at a time stay, or be replaced? (Not known yet.)
- What exact words does the desk see when a payment is refused? The refusal is a 409 with nothing taken; the words
  are not known yet.
- Can a payment be taken on a day the library is closed? (Not known yet.)
- If the same receipt number is sent again, does the member get a second message, or none? (Not known yet.)
- If a payment cannot be fully recorded, for example because the member's message fails, does the payment still
  count? (Not known yet.)
- Is there a limit on how many payments a member can make, or on how much can be paid in a day or a week? (Not
  known yet.)
- Does anyone else need to know about a payment, such as an accounts or finance team, and if so, what do they need?
  (Not known yet.)
