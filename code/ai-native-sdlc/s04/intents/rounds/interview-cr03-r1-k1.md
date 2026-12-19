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
waivers are allowed. The waiver is recorded as a waiver, not as a payment.

## Rules and limits

- Only staff can waive a fine.
- A waiver needs a reason. A reason that is blank or missing is rejected. The reason is sent with the request.
- The amount is in cents and is the part being waived.
- If no amount is given, the whole unpaid rest of the fine is waived.
- A waiver does not change the amount paid on the fine. A waiver is not a payment.
- Ordinary staff can waive up to 2000 cents on their own. A larger waiver needs a manager, whose staff id starts with
  `mgr-`.
- When a fine is waived, the member gets a message saying how much was waived, for example "$2.50".

## Out of scope

Nothing has been said yet.

## Open questions

- Is there a fixed list of reasons the library accepts, or is any non-blank text enough? (The requester does not know.)
- Does the waiver show on the member's list of fines? (The requester does not know.)
