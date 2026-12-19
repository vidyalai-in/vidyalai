# Intent: Memberships that run out

Status: draft

## Problem

Library membership has no end today. The system records the day a member joined, but nothing checks whether the
membership is still current, so a member who joined years ago is treated the same as one who joined last week.

The requester wants memberships to run out, and wants staff to be able to extend them. The ticket doesn't say why
the library wants this. That is an open question.

## Who it affects

- Members, whose membership runs out.
- Staff, who extend memberships.
- Anyone else the requester names. None named yet; see Open questions.

## What they want

- A membership runs out. A new membership runs out one year after the member joins.
- A member's record shows when their membership ends. The ticket names the member record, when it is created and
  when it is read, as the places this shows up.
- Staff can extend a membership. The extend action returns the member's record.
- When a membership has run out, the member can no longer borrow or place holds. They can still see their loans and
  return them.
- A membership isn't extended while the member owes money. Staff are told the extension was refused.

## Rules and limits

- A new membership runs out one year after the member joins.
- Members who joined before this change all get 30 June 2027 as their expiry date.
- The expiry date still counts as a day of membership. The membership has run out from the day after it.
- Extending a membership adds one year to its expiry date. If the membership has already run out, extending it adds
  one year to today instead.
- A membership that has already run out can be extended.
- A member who owes money can't have their membership extended. A refused extension gets a 409 response.
- A member whose membership has run out can't borrow or place holds.
- A member whose membership has run out can still see their loans and return them.
- Staff can extend a membership.

## Out of scope

Nothing has been ruled out yet. Anything not listed under "What they want" is not part of this intent until the
requester confirms it.

## Open questions

- Can a membership be extended before it runs out? Not yet confirmed.
- Is there a limit on how many times a membership can be extended, or on how far ahead of its end date?
- If staff extend the same membership twice by mistake, what should happen?
- Does a small amount owed stop an extension, or only an amount above a limit? The requester only knows that nobody
  who owes money can be extended.
- What should the member of staff see on screen when an extension is refused for money owed? The requester doesn't
  know.
- Should a membership be extended if the member's card has been reported lost? The requester doesn't know.
- Can a member whose membership has run out still pay a fine, and see their own record? The requester doesn't know.
- What happens to holds the member has already placed when their membership runs out, including a copy waiting for
  them on the hold shelf? The requester doesn't know.
- If the day after a membership runs out is a day the library is closed, when does the membership count as run out?
  The requester doesn't know.
- Do other kinds of membership (for example staff, children, free or lifetime memberships, or members of another
  branch) get different rules? The requester doesn't know.
- Can only some members of staff extend a membership? The requester doesn't know.
- Should a member be told when their membership is about to run out or has run out? The requester doesn't know yet.
  If so, by what means and what should it say?
- Why does the library want memberships to run out? The ticket doesn't say.
