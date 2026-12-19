# Intent: One payment for everything a member owes

Status: draft

## Problem

Today a member's fines are paid one fine at a time. Staff pick a single fine and take a payment against it, and
the member's total owed is only shown as a balance. When a member owes several fines, the desk has to take a
separate payment for each one.

The ticket asks for the desk to take one payment that covers everything the member owes.

## Who it affects

- Desk staff, who take the payment at the counter.
- Members who owe fines and come to the desk to pay them.
- The people who look after the audit log, since every staff payment is recorded there today.

## What they want

The desk takes one payment that covers everything a member owes, instead of one payment per fine.

Each payment comes with a receipt number. After the payment, the desk is told how much was paid and how much the
member still owes.

The ticket's example: a payment of 500 cents from a member who owes 500 cents is paid in full, and nothing is
left owing.

## Rules and limits

- One payment covers the member's whole balance across all their fines, not a single fine.
- Each payment carries a receipt number.
- The result tells the desk how much was paid and what is still owed.
- The desk takes the payment. Only desk staff take it.
- A payment can be less than the total owed, but only if it is at least 100 cents. The exception is a payment
  that clears the whole balance, which may be smaller than 100 cents.
- A payment that is more than the member owes is refused, and nothing is taken.
- The money goes to the oldest fine first, then to the next.
- If the same receipt number is sent again, nothing is taken. The desk gets the same answer as for the first
  payment.

## Out of scope

- Building the change. A product owner accepts this intent first, and someone else writes the spec from it.
- Changing how fines are created or how much they are. The ticket does not ask for this.

## Open questions

Still to be decided. Answers will move into the sections above.

1. Can members pay everything they owe themselves? Does paying one fine at a time stay available?
2. When a payment cannot be taken, for example because the member owes nothing, what should the desk be told? What happens if something fails partway through?
3. Can payments be taken on closed days (Sundays and any extra closed dates)?
4. Is anyone told after a payment, and what should the message say?
5. Why is this wanted now? The ticket does not say.
