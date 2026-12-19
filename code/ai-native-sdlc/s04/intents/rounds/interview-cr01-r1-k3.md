# Intent: Renew a loan online

Status: draft

## Problem

A member who wants more time with a borrowed copy has to come to the library desk to renew it. The service has no
way to renew a loan today: a loan is created with a due date and is closed only when staff return it.

## Who it affects

- Members who have borrowed a copy and want more time with it. They would otherwise come to the desk.
- Library desk staff, who handle these renewals in person today.

## What they want

Members can renew a loan online, without coming to the desk. Staff can renew loans too.

The requester's interface is `POST /loans/{id}/renew`, which returns the loan.

## Rules and limits

- A member can renew their own loan. Staff can renew any loan.
- A renewal is refused while another member is waiting for the same title. This applies to staff renewals too.
- A loan can be renewed twice. Staff can renew a loan past that limit, but not while another member is waiting.
- Each renewal moves the due date 21 days past the old due date, not from the day of renewal.
- A loan up to 3 days late can still be renewed. From 4 days late, the renewal is refused.

## Out of scope

Not named by the requester so far.

## Open questions

1. Are the 3 days of grace for a late loan counted in calendar days, or only in days the library is open? The library is closed on Sundays today. The requester doesn't know.
2. Do renewals that staff make count toward a member's two renewals? The requester doesn't know.
3. Should a member who owes unpaid fines be unable to renew? The requester doesn't know.
