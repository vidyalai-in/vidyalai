# Intent: Waive a fine

Status: draft

## Problem

A fine can only go down by being paid. Nothing lets a member of staff cancel a fine when there is a good reason to.
Today fines come from late returns: when a loan comes back after its due date, a fine is charged automatically at
25 cents for each day late. Staff can record a payment on a fine (`POST /fines/{id}/pay`), but they cannot forgive
one.

## Who it affects

- Staff, who would be the ones to cancel a fine.
- Members who owe a fine. Their balance goes down when a fine is cancelled. Today a member who owes 1000 cents or
  more cannot borrow, so a cancelled fine can change whether they can borrow.

## What they want

Staff can cancel a fine, or part of it, when there is a good reason. The ticket gives the shape of the request:

- `POST /fines/{id}/waive`
- a body with `reason` (text) and `amount_cents` (a whole number of cents)
- the answer is the fine

The member is told about every cancellation. The message says how much was waived, written like `$2.50`. This
includes a cancellation that clears the whole fine.

## Rules and limits

- Only staff can do this. The ticket says "let staff cancel a fine".
- A good reason is required. A request with no reason, or a blank one, is refused as a bad request.
- If `amount_cents` is given, that amount is cancelled. If it is left out, the whole amount still unpaid is cancelled.
- A partly paid fine can be cancelled. The cancellation does not change how much has been paid.
- Ordinary staff can cancel at most 2000 cents in each request. More than that needs a manager, whose staff id starts
  with `mgr-`. Without a manager, the request is refused as forbidden.

## Out of scope

Not in the ticket, so not part of this request unless the requester says otherwise:

- Changes to how late fees are charged or how much they are.
- Changes to the rule that stops a member with 1000 cents or more owed from borrowing.
- Building the feature. This document only says what is wanted.

## Open questions

Still to be decided. The requester was asked all of these and does not know the answers, so they are open, not
guesses. Each one needs a product decision before a spec can be written.

1. When a cancellation can't be done, what should happen? The cases are: the amount is more than is still owed, the
   fine is already cancelled, and the same request is sent twice.
2. Are there limits per fine, or per member over a period, on how much can be cancelled?
3. Must the reason come from a fixed list, or is it free text that staff write?
4. Does the member's message say anything besides the amount, such as the reason or what is still owed?
5. What does the answer show staff: the fine with how much was cancelled and what is still owed? Can staff later see
   past cancellations, including who made them and why?
6. Can a fine be cancelled at any time after it was charged? Is there a point after which it can no longer be
   cancelled?
7. Is there a daily total for one member of staff, on top of the 2000-cent limit for each request?
8. Is there a maximum for one request by a manager, or can a manager cancel any amount?
9. Does the feature apply to fines that already exist when it is built, or only to fines charged after it goes live?
10. Is anyone other than the member told about a cancellation, such as the staff member who made it?
