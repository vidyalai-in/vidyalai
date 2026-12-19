# Intent: Renew a loan online

Status: draft

## Problem

A member who has borrowed a copy and wants to keep it longer has to come to the library desk to renew it. The
ticket asks for members to be able to renew online instead.

The service has no renewal today. The code and docs cover borrowing a copy, which sets a due date (loans run for a
set number of days from the day they start), and returning a copy, which only staff can do. Nothing in the code or
docs mentions renewing a loan, so the service does not yet say whether or how a renewal would change a due date.

## Who it affects

- Members who have borrowed copies and want more time with them.
- Library staff at the desk, who today handle these renewals in person, as the ticket describes it.
- The product owner, who accepts this intent, and whoever writes the spec from it.

## What they want

- A member can renew one of their loans online, without going to the desk.
- The ticket names the request as `POST /loans/{id}/renew`, and says it returns the loan.

## Rules and limits

The requester has given only these:

- Renewal is done online.
- Members are the ones who renew a loan.
- The request returns the loan.

The ticket sets no other rules or limits.

## Out of scope

- Writing the spec or the solution. This document says what is wanted and why; it does not design how.
- Returns, holds and fines. The ticket does not ask for any change to them.

## Open questions

1. How many times may one loan be renewed, and for how long each time? Today the desk's rules are not written down
   anywhere in the repo.
2. May a member renew a loan that is already overdue?
3. May a member renew a loan that has a fine on it, or while the member owes money? Today the service stops new
   loans once a member owes a set amount.
4. May a member renew a copy that another member is waiting for (a hold on the same title)?
5. May a member renew only their own loans? The ticket says "a loan" and does not say whose.
6. Do staff still renew at the desk, and do they use the same online request or a different route?
7. Which loans can be renewed at all: only open loans, or also loans already returned?
8. What should a member see when a renewal is refused, and what reason should they be given?
9. What due date does a renewed loan get, and should the member be told the new date?
10. Does "online" mean the request alone, or a screen that members use? The repo has no member-facing screen.
