# Intent: Renew a loan online

Status: draft

## Problem

A member who has borrowed a copy cannot extend the loan online. The ticket says renewing currently means coming to
the library desk. The lending system has no renewal today: a loan has a due date set when it is borrowed, and a
member can borrow and look at their loans, but cannot change a loan.

## Who it affects

- Members who have a loan and want more time with it.
- Library staff at the desk, who handle renewals in person today.

## What they want

- A member can renew one of their own loans online, without going to the desk.
- After renewing, the member gets the loan back, so they can see the result.

## Rules and limits

- A loan can be renewed at most two times.
- Each renewal adds 21 days, counted from the old due date, not from the day of the renewal.
- If the new due date falls on a closed day, it moves to the next open day.
- No renewal is allowed while another member is waiting for the same title.
- A loan can be renewed when it is up to 3 days overdue, but not from 4 days overdue.
- Renewing a loan that is already overdue charges the late fee for the days it was late, as a return would.
- The member who has the loan can renew it. Staff at the desk can renew it too.
- The two-renewal limit applies to members. Staff can go past it when no one is waiting for the title.
- The requester knows of no different renewal rules for any other kind of member.

## Out of scope

The ticket does not ask for changes to returning loans, placing or cancelling holds, or paying fines.

## Open questions

- Can a member who owes fines renew a loan? (Requester doesn't know.)
- When a late loan is renewed and later returned, is the fee for the days already charged at renewal charged again
  on return? (Requester doesn't know.)
- Do closed days count toward the 3 days a loan can be overdue and still be renewed? (Requester doesn't know.)
- When staff renew past the two-renewal limit, must they give a reason, and is that reason kept? (Requester doesn't
  know.)
- If the same renewal is sent twice, or the system fails partway through, what should happen? (Requester doesn't
  know.)
- Does the member get a message after a renewal, and what does it say? (Requester doesn't know.)
- If a renewal is refused, what does the member see? (Requester doesn't know.)
