# Intent: Renew a loan online

Status: draft

## Problem

A library member who wants to keep a borrowed copy for longer has to come to the desk to do it. The ticket asks
for members to be able to renew a loan online instead.

Today the code has no renewal at all. Members can borrow copies for themselves and can read their own loans, but
nothing a member can call changes an existing loan. Returning a loan is a staff action.

## Who it affects

- Members who have borrowed a copy and want more time with it.
- Library staff at the desk, who today handle these renewals in person and would no longer need to for these cases.

## What they want

- A member can renew one of their own loans online, without visiting the desk.
- The ticket names the route for this: `POST /loans/{id}/renew`. It returns the loan.

The ticket gives no other reason than the desk visit it wants to remove.

## Rules and limits

The ticket states no rules or limits for renewal.

## Out of scope

- Anything beyond renewing an existing loan online. The ticket does not ask for changes to borrowing, returning,
  holds or fines.

## Open questions

- Who may renew a loan? Only the member who holds it, or staff as well?
- How long does a renewal extend the loan, and may a loan be renewed more than once?
- Can a loan be renewed when it is already overdue?
- Can a loan be renewed when the member owes fines? Today the library blocks new loans above a set amount owed.
- Can a loan be renewed when another member is waiting for that copy through a hold?
- Can a loan be renewed when the member already has the maximum number of open loans? (Renewal does not add a loan,
  but the question is whether it is allowed at all.)
- What happens when a renewal is refused? Which reasons should the member see?
- Does the response need to show the new due date, or is the loan as it is returned today enough?
- Should staff see renewals in the audit log? (The audit policy applies to staff changes; a member's own renewal is
  not a staff change.)
