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
- The two-renewal limit does not apply to staff renewals.
- Renewal is refused when someone is waiting for the same title. This applies to staff renewals too.
- Renewal is refused when the loan is 4 or more days past its due date. A loan up to 3 days past its due date can
  still be renewed.
- A renewal sets the new due date to 21 days after the old due date, not 21 days after the day of renewal.
- If the new due date falls on a day the library is closed, the due date moves to the next open day.

## Out of scope

Nothing has been said yet. See Open questions.

## Open questions

- Are some items excluded from renewal, such as reference copies or new releases? If so, which? The requester
  doesn't know.
- Does owing fines block a renewal? The requester doesn't know.
- Does a staff renewal count toward a loan's renewals? The requester doesn't know.
- When a renewal is refused, what should the member be told, and should the message give the reason? The requester
  doesn't know.
- Should a member get a message when a renewal goes through, and how should they receive it? The requester doesn't
  know.
- Is there anything this change must not include? The requester doesn't know.
