# Intent: Memberships that run out

Status: draft

## Problem

A membership has no end date. A member record only shows when the person joined, so a membership never runs out, and
staff have no way to set an end date or to change one. The library wants memberships to run out after a year, and to
be renewed by staff. The ticket does not say why this is wanted now.

## Who it affects

- Members: their membership runs out, and they need it extended to carry on. A member whose membership has run out
  cannot borrow or place holds.
- Library staff: they extend memberships and look up when each one runs out.
- Members who already have a record when this goes live: they get an end date too.

## What they want

- Memberships run out after a year.
- Staff can extend a membership.
- When a member is added, and when a member is looked up, the record shows the date the membership runs out.
- After an extension, staff get back the member record with the new date.
- When a membership runs out, the member can still see their loans and return them.
- When a membership runs out, the due dates of the member's loans move up to the expiry date, but only where the due
  date would otherwise fall after the membership ends.

## Rules and limits

- A membership expires one year after the member joined. The expiry date is still a valid day. From the day after, the
  membership has run out.
- An extension adds a year to the expiry date. It is counted from the old end date, or from the day of the extension
  if the membership has already run out.
- An extension is refused when the member owes money. What counts as owing money is an open question.
- A member whose membership has run out cannot borrow or place holds.
- Members who already exist when this goes live get the end date 2027-06-30.

## Out of scope

- Members extending or renewing their own membership. The ticket gives this job to staff.
- Anything the ticket does not ask for. Whether messages are sent about a membership is an open question, not part of
  this intent.

## Open questions

- An extension is refused when the member owes money. Does any amount owed count, or only an amount over a set limit?
  The library already stops new loans once a member owes a set amount.
- Can a member whose membership has run out still pay fines?
- Who may extend a membership: any member of staff, or only some?
- Should staff give a reason each time they extend a membership?
- Should members be told before their membership runs out, or after it has run out? If so, what should the message say?
- Is there a limit on how many times, or how far, a membership can be extended?
- When a membership is extended, do loans whose due dates were moved to the expiry date move back?
- If a membership's expiry date falls on a day the library is closed, does it still run out that day, or on the next
  day the library is open?
- Do any other systems check whether a membership is valid, such as the self-service desk or a card reader?
- What should staff see when an extension is refused, can't be done, is sent twice, or goes wrong halfway?
