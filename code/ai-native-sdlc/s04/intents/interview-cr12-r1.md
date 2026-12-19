# Intent: Memberships that run out

Status: draft

## Problem

Membership has no end today. A member record holds the day they joined and nothing about when membership
stops. The requester wants memberships to run out after a year, and staff to be able to extend them. The
requester has not given a reason beyond that.

Staff have no way to see when a membership ends or to extend one, because neither exists yet.

## Who it affects

- Members, whose memberships will run out.
- Library staff, who will extend memberships.

## What they want

- A membership runs out after a year.
- Staff can extend a membership.
- A member's record shows when the membership ends.

## Rules and limits

- Memberships run out after a year. A new membership expires one year after the day the member joined.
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

- Can members extend or renew their own membership, or only staff? The requester doesn't know. The ticket only
  says staff can extend.
- When a membership runs out, what happens to holds the member already has, such as a hold that is waiting or
  ready for pickup? The requester doesn't know.
- Should members be reminded before their membership runs out? The requester doesn't know whether this is in
  scope.
