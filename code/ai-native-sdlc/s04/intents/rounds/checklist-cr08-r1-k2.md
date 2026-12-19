# Intent: No late fees for closed days

Status: draft

## Problem

When a book is returned late, the late fee counts every calendar day between the due date and the day it comes
back. Days when the library is closed are counted too. A member is charged for days when the library was shut and
the book could not have been returned.

Today the library's settings already hold a list of closed days (Sundays, plus any extra dates), but the fee on
return does not look at that list.

## Who it affects

- Members who return a loan late, where the overdue period includes days the library was closed.
- Library staff, who process returns and see the fee charged.

## What they want

- Stop charging members for days the library is closed.
- Days the library is open still count toward the late fee.
- The change is to the fee charged when a loan is returned (`POST /loans/{id}/return`). No new endpoints.

## Rules and limits

- Days the library is closed are not charged. These are the closed weekdays and the extra closed dates in the
  library's settings.
- Open days after the due date count toward the fee. The first open day after the due date is free.
  (How this free day works when the book comes back later is an open question.)
- The return day counts when it is an open day.
- The new rule applies to loans due on or after 2026-11-01.
- Loans due before 2026-11-01 keep the old fee: 25 cents for each calendar day late, with no cap.
- New late fees are capped at 800 cents per loan.

## Out of scope

- New endpoints.
- The ticket does not ask for changes to the loan period, to how due dates are set, or to the rule that stops
  borrowing while fines are owed.

## Open questions

- The first open day after the due date is free, but the requester also said that if the book comes back later
  than that day, every open day after the due date is charged, including the return day. Is the first open day
  charged when the book comes back later, or is it free only when the book is returned on that day?
- Which days count as closed: are public holidays and short closures included, beyond the closed weekdays and
  extra dates in the settings? Who enters the extra dates, and how far ahead are they known?
- What happens when the due date is a closed day?
- Do fines already charged before the change stay as they are, or is the closed-day part refunded?
- When a member is charged a fee on return, do they get a message or receipt showing the days counted and the
  closed days left out, or does nothing change for them?
- If the closed-day list can't be read when a loan is returned, should the return be refused, or should the fee be
  charged in full?
- Do any members or loan types have different late-fee rules, and can staff change a late fee by hand?
