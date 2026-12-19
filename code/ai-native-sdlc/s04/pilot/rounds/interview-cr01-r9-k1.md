# Intent: Renew a loan online

Status: draft

## Problem

A member who has a copy on loan and wants more time has to come to the library desk to have it renewed. The
ticket asks for members to be able to do this online instead.

Today the service has no renewal at all. A loan gets its due date when it is borrowed (the library's standard loan
period, currently 21 days) and nothing in the service can extend it. Only staff can close a loan, by returning it.

The ticket doesn't say why the desk trip is a problem. The stated aim is only that members don't have to come in.

## Who it affects

- Members who have a copy on loan. They would renew for themselves, online.
- Library staff at the desk, who would otherwise handle these renewals in person.

## What they want

- A member can renew one of their own loans online, without coming to the desk.
- The result of a renewal is the loan itself, as the loan is shown today.
- The ticket gives the interface as: renewing is a request made on a loan, and the reply is the loan.

## Rules and limits

Set by the requester:

- A loan can be renewed up to two times.
- A loan can be renewed while it is up to 3 days late. Once it is 4 or more days late, it can't be renewed.
- A renewal is refused while another member is waiting for the same title.
- The new due date counts from the old due date, not from the day of renewal. Each renewal adds 21 days.

Not yet decided: see Open questions.

## Out of scope

- Anything other than renewing a loan. The ticket does not mention changing the loan period, returns or holds, so
  those are not part of this work.

## Open questions

Asked of the requester, in order of importance. Answers are recorded above as they come in.

1. Can a loan be renewed before it is due, or only once it is due (up to 3 days late)?
2. Should a member who owes fines be refused a renewal, as new loans are refused once the balance reaches the limit?
   The requester does not know. Who at the library can decide this?
3. The rule about waiting holds: if another member's hold is already ready (a copy is set aside for them on the
   shelf), does that still count as "waiting" for this rule?
4. Should staff also be able to renew a loan through this request, or only the member who borrowed it?
5. Should the member get a message when a loan is renewed? (Any message must not name titles or authors.)
