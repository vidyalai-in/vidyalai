# Intent: No late fees for closed days

Status: draft

## Problem

When a loan comes back after its due date, the library charges a fine for each late day. Days when the library is
closed count as late days too, so members pay for time when the library was shut and they could not bring the item
back.

## Who it affects

- Members who return a loan late, where the late days include days the library was closed.
- Members whose fine balance goes up because of those days. The loans service stops new loans once a member's
  unpaid fines reach a set amount, so these fines can also stop a member from borrowing.
- Library staff, who take returns and see the fine that results.
- Whoever keeps the library's list of closed days. Who that is, is not yet known (see Open questions).

## What they want

Stop charging members for days the library is closed. The change is to the fine charged when a loan is returned.

## Rules and limits

- Members are not charged for days the library is closed.
- Only open days after the due date count as late days.
- Days that the library's own closed-day settings mark as closed (the closed weekdays and the extra closed dates) are
  not charged.
- The rule applies by the loan's due date. Loans due before 2026-11-01 keep the old fee: 25 cents for every calendar
  day late, with no cap.
- Loans due on or after 2026-11-01: a late fee for one loan is never more than 800 cents.
- The change is to the fine charged when a loan is returned.
- The ticket asks for no new endpoints.

## Out of scope

- New endpoints. The ticket asks for none.
- Anything the ticket does not name. The ticket names only the fine charged on return.

## Open questions

1. Which days count as closed? The requester does not know which weekdays are closed, or where holidays and
   one-off closures come from. (Not known.)
2. What happens when the due date or the return date falls on a closed day? (Not known.)
3. Fines already charged for days the library was closed: should they be corrected, or left as they are? (Not known.)
4. Are there unplanned closures, such as weather or a power cut, announced at short notice? If so, who decides a day
   was closed, and when do they decide it? (Not known.)
5. If the library cannot tell whether a day was closed, should the member be charged for that day or not? (Not known.)
6. When a loan is returned, what should the staff member see about the fine? Should the member be told when the fine
   is lower or removed, and if so, what should the message say? (Not known.)
7. For loans due on or after 2026-11-01, does the fee stay at 25 cents for each open day late? (Not known.)
8. Are there any exceptions to the new rule besides the 2026-11-01 date? (Not known.)
