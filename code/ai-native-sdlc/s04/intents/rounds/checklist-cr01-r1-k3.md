# Intent: Renew a loan online

Status: draft

## Problem

Members who want to keep a borrowed copy for longer have to come to the library desk to do it. The ticket asks
for members to be able to renew a loan online instead.

Today the app has no renewal at all. A loan gets a due date when it is borrowed, and staff can close it when the
copy comes back. Nothing in the code or the docs shows how a renewal is done at the desk now.

## Who it affects

- Members who borrow copies. They would renew from their own account instead of at the desk.
- Library staff at the desk, who take renewal requests in person today.
- Members waiting for a copy that is on loan, if a renewal keeps that copy out of their reach. Whether it does is
  an open question.

## What they want

- Members can renew a loan online, without coming to the desk.
- A renewal is answered with the loan, as the ticket describes it.

## Rules and limits

- A loan can be renewed twice.
- Each renewal sets the new due date 21 days after the old due date, not after the day of the renewal.
- A loan can be renewed when it is up to 3 days overdue. From 4 days overdue, a renewal is refused.
- A loan can be renewed on its due date itself.
- If the new due date falls on a closed day, it moves to the next open day.
- A loan can't be renewed while another member is waiting for the same title.
- Members can renew their own loans. Staff can renew too.

## Out of scope

Nothing has been stated yet. The ticket is about renewing a loan. It does not ask for borrowing, holds, returns
or fines to change.

## Open questions

- If a renewal is refused, what does the member see, and do they get a message? The requester doesn't know yet.
- Does the desk keep renewing in person, or does the online renewal replace it? The requester doesn't know yet.
- Should a member who owes fines be stopped from renewing, as they are stopped from borrowing? The requester
  doesn't know yet.
- What happens when the old due date falls on a closed day (the library is closed on Sundays today)? The
  requester doesn't know yet.
- What happens when the same renewal is sent twice? Should the second one be refused, or do nothing? The
  requester doesn't know yet.
- What happens if a renewal goes wrong halfway, for example the due date changes but the reply fails? Should the
  whole renewal be undone, or is a partial result acceptable? The requester doesn't know yet.
