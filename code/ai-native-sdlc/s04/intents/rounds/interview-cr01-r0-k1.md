# Intent: Renew a loan online

Status: draft

## Problem

A member who has borrowed an item and wants to keep it longer has to come to the library desk to renew it.
The ticket asks for members to be able to do this online instead.

## Who it affects

- Members who have borrowed items and want more time with them.
- Library staff at the desk, who handle renewals in person today.

## What they want

- Members can renew their own loans online, without coming to the desk.
- Staff can also renew a loan.
- The renewal is a single call: `POST /loans/{id}/renew`, which returns the loan.

## Rules and limits

- A loan can be renewed twice. A third renewal attempt by a member is refused.
- Renewal is refused when someone is waiting for the same title.
- Renewal is refused when the loan is 4 or more days past its due date. A loan up to 3 days past its due date can
  still be renewed.
- A renewal sets the new due date to 21 days after the old due date, not 21 days after the day of renewal.

## Out of scope

Nothing has been said yet. See Open questions.

## Open questions

- Does owing fines block a renewal? The requester doesn't know.
- Does the limit of two renewals also apply to renewals that staff make for a member?
- When a renewal is refused, what should the member be told?
- Should a member get a message when a renewal goes through?
- Is there anything this change must not include?
