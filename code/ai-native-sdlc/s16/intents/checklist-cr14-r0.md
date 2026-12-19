# Intent: One payment for everything a member owes

Status: draft

## Problem

Today a member's fines are paid one fine at a time. Staff pick a single fine and take a payment against it, and
the member's total owed is only shown as a balance. When a member owes several fines, the desk has to take a
separate payment for each one.

The ticket asks for the desk to take one payment that covers everything the member owes.

## Who it affects

- Desk staff, who take the payment at the counter.
- Members who owe fines and come to the desk to pay them. They are told what they paid and what they still owe.
- The people who look after the audit log, since every staff payment is recorded there today.

## What they want

The desk takes one payment that covers everything a member owes, instead of one payment per fine.

Each payment comes with a receipt number. After the payment, the desk is told how much was paid and how much the
member still owes. The member is also sent a message with the same two amounts, written like $5.00.

The ticket's example: a payment of 500 cents from a member who owes 500 cents is paid in full, and nothing is
left owing.

## Rules and limits

- One payment covers the member's whole balance across all their fines, not a single fine.
- Each payment carries a receipt number.
- The result tells the desk how much was paid and what is still owed.
- The desk takes the payment. Only desk staff take it.
- A payment can be less than the total owed, but only if it is at least 100 cents. The exception is a payment
  that clears the whole balance, which may be smaller than 100 cents.
- A payment that is more than the member owes is refused, and nothing is taken. This includes a member who owes
  nothing.
- The money goes to the oldest fine first, then to the next.
- If the same receipt number is sent again, nothing is taken. The desk gets the same answer as for the first
  payment.
- After a payment is taken, the member gets a message stating the amount paid and what is still owed, written like
  $5.00.

## Out of scope

- Building the change. A product owner accepts this intent first, and someone else writes the spec from it.
- Changing how fines are created or how much they are. The ticket does not ask for this.

## Open questions

Still to be decided. The requester did not know the answers to these, so they are open rather than filled in.

1. Can members pay everything they owe themselves? Does paying one fine at a time at the desk stay available?
2. If a payment fails halfway through, is the whole payment undone?
3. Can payments be taken on closed days, such as Sundays or any extra closed dates?
4. What does the desk see on screen when a payment is refused? (The refusal itself is settled: it is refused and
   nothing is taken.)
5. Is there a largest amount that one payment can be, or a limit on how often a member can pay?
6. Do any members have different payment rules?
7. Is anyone other than the member told after a payment is taken?
8. Why is this wanted now, and is there a deadline?
