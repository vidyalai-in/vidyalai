# Intent: One payment for everything owed

Status: draft

## Problem

A member can owe several fines at once. Today the desk takes money against one fine at a time: a member who owes
three fines needs three separate payments, each one aimed at a fine the desk has to pick out first. The ticket asks
for a single payment that settles what the member owes as a whole.

The ticket does not say what goes wrong today or why this matters to the desk. That is an open question below.

## Who it affects

- Desk staff, who take the money at the library.
- Members who owe fines, who receive a message when a payment is taken.

## What they want

- The desk can take one payment from a member and apply it to what that member owes, across all their fines.
- Each payment carries a receipt number, so it can be matched to a receipt.
- The desk gets back the amount taken from this payment and what the member still owes afterwards.
- The member is told about each payment: the amount paid and what is still owed.

## Rules and limits

- The payment is for everything the member owes, not for one fine.
- The amount is given in cents.
- Each payment is identified by a receipt number.
- The reply shows the amount taken and the balance still owed.
- If the payment is more than the member owes, it is refused and nothing is taken.
- When one payment covers more than one fine, the oldest fine is paid off first, then the next.
- If a payment arrives again with a receipt number that was already used, it takes nothing and gets the same answer
  as the first time.
- The member's message gives the amount paid and what is still owed, written like $5.00.
- The smallest payment is 100 cents, unless it clears the whole balance.

The ticket gives one example: a payment of 500 cents with receipt number R-1, for a member who then owes nothing.
No other limits have been given.

## Out of scope

Nothing has been said yet about what is left out.

## Open questions

- Receipt numbers: who issues them (the desk, or a till), and must a receipt number be unique across the whole
  library?
- Reply: does the amount in the reply mean the amount taken by this payment, or the total the member has paid so far?
- Existing per-fine payments: should the desk still be able to pay one fine at a time after this is built?
- Who may take a payment: the desk takes the payment. Not known yet whether a member can pay their own balance.
- Reason: why is this wanted now, and what happens today that it should fix?
- Failure: if something goes wrong part way through a payment, what should the desk see?
- Timing: can a payment be taken on a day the library is closed?
