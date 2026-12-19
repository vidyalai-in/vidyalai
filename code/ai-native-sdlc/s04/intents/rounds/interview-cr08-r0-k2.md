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
- Days that are open still count toward the late fee as they do now, once the one-day grace below has passed.
- The first open day after the due date is free: a return on that day has no fee.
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
- Does the free first open day after the due date apply to every loan, including one due on an open day (due Friday,
  returned Saturday, no fee), or only when the due date itself is a closed day?
- Is this example right? Due Thursday, library closed Sunday, returned Sunday. Friday (first open day after due) is
  free, Saturday is charged 1 day, and Sunday is not charged. So the fine is 1 day.
