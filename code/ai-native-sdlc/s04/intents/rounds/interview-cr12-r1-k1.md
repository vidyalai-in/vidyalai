# Intent: Memberships that run out

Status: draft

## Problem

Membership has no end today. A member is recorded with the day they joined, and that record stays valid
forever. The library wants membership to run for a set period, so that people who have stopped using the
library no longer hold an open membership, and so that the library can renew people on purpose.

Staff have no way to see when a membership ends or to extend one, because neither exists yet.

## Who it affects

- Members, whose membership will end and who need to renew it.
- Library staff, who look up members and extend memberships.
- The library, which wants memberships to end on a schedule.

## What they want

- A membership runs out after a year.
- Staff can extend a membership.
- A member's record shows when the membership ends, so staff and the member can see it.

## Rules and limits

- Memberships run out after a year.
- Staff can extend memberships.
- When a membership has run out, the member can still see their loans and return them. They can't borrow or
  place holds: borrowing is refused with a 409.
- Every existing member gets 2027-06-30 as their expiry date.
- An extension adds a year to the expiry date. If the membership has already expired, the extension adds a year
  to today instead.
- A membership that has already expired can be extended.

## Out of scope

Not decided yet. See open questions.

## Open questions

- Should members be reminded before their membership runs out? The requester doesn't know. Decide later, or
  whether it is in scope at all.
