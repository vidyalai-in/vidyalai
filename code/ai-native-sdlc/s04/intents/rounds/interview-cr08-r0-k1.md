# Intent: No late fees for closed days

Status: draft

## Problem

When a loan comes back after its due date, the library charges a late fee for every day that has passed, including
days the library was closed. The ticket asks that members stop paying for those days. The ticket is short and does
not give a reason; the reason implied is that a member cannot return an item on a day the library is shut.

Today the system already knows which days the library is closed: Sundays are closed by default, and there is also a
list of extra closed dates, which is empty. That list is not used when the fine is worked out.

## Who it affects

- Members who return a loan after its due date and whose overdue period includes closed days.

## What they want

- Members are not charged a late fee for days the library is closed.
- Days that are open still count toward the late fee as they do now.
- A loan due on a closed day can be returned on the first open day after the due date with no fee.
- Closed weekdays and the extra closed dates kept in the configuration are both not charged.
- The new rule applies to loans due on or after 2026-11-01. Earlier loans keep the old fee.

## Rules and limits

- No new endpoints.
- The change is to the fine charged when a loan is returned (`POST /loans/{id}/return`).

## Out of scope

- Anything not named in the ticket. The ticket does not ask for changes to loan periods, due dates, the loan limit,
  the fine rate, or how fines are shown or paid.

## Open questions

- Should fines already charged for closed days be corrected, or does the change apply only to returns from now on?
- Who decides the extra closed dates? The requester does not know.
- Example: a loan is due on a Saturday, the library is closed on Sunday, and the member returns it on Monday. Should
  the member be charged for 1 late day (Monday only), or for 2 days as the calendar count gives today?
- If a loan is returned on a closed day, should there be no late fee for that return?
