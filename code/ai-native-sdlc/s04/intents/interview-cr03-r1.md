# Intent: Waive a fine

Status: draft

## Problem

Library staff can record a payment against a fine, but they cannot cancel a fine, or part of one, when there is a good
reason not to collect it. Today the only thing that reduces a fine is a member paying it, and a waiver would have to be
recorded without pretending the member paid.

## Who it affects

- Library staff, who would make the decision and record it.
- Managers, who are needed for waivers above a set amount.
- Members who have a fine on their account and would have it waived. They are told when it happens.

## What they want

Staff can cancel a fine when there is a good reason. The request carries a reason and an amount in cents. Partial
waivers are allowed. The waiver is recorded as a waiver, not as a payment, and the member no longer owes the amount
waived.

## Rules and limits

- Only staff can waive a fine.
- A waiver needs a reason. A reason that is blank or missing is rejected. The reason is sent with the request.
- The amount is in cents and is the part being waived.
- If no amount is given, the whole unpaid rest of the fine is waived.
- A waiver does not change the amount paid on the fine. A waiver is not a payment.
- After a waiver, the member's balance (what they owe) goes down by the amount waived.
- Ordinary staff can waive up to 2000 cents at a time. Anything larger needs a manager, whose staff id starts with
  `mgr-`.
- When a fine is waived, the member gets a message saying how much was waived, for example "$2.50".

## Out of scope

Nothing has been said yet.

## Open questions

- Is there a fixed list of reasons the library accepts, or is any non-blank text enough?
- Does the waiver show on the member's list of fines?
- Is the 2000-cent limit only per waiver, or is there also a total per period or per fine?
- For a larger waiver, does the manager make the request themselves, or does a member of staff request it and a
  manager approve it?
- If the amount given is more than what is still unpaid on the fine, is the request refused, or is the waiver cut down
  to what is still owed?
- Can a waiver be undone if it was made by mistake? If so, who can undo it? (The requester does not know.)
