# Intent: Waive a fine

Status: draft

## Problem

Today a fine stays on a member's account until the member pays it. Staff have no way to cancel a fine when the
library decides it should not be charged, for example when the late return had a good reason. The only action
staff can take on a fine is to record a payment against it, which is not the same thing as cancelling it.

Fines count against the member. The library's loan settings say that once a member owes enough, they can't
borrow any more, so a fine that should never have been charged still holds the member back until they pay it.

## Who it affects

- Members who have a fine on their account and have a good reason the library would accept for waiving it.
- Staff who look after member accounts and fines.

## What they want

- Staff can cancel a fine when there's a good reason. The ticket asks for the request to say why.
- The request is made against a particular fine and carries a reason and an amount in cents.
- The response is the fine itself, so the person who made the change can see its state afterwards.
- Members cannot waive their own fines. The ticket says only staff can do this.

## Rules and limits

- Only staff can waive a fine. Members get no say in it.
- A waiver is made when there's a good reason. The ticket gives a reason field in the request.
- The request carries an amount in cents.

## Out of scope

- Members asking for a fine to be waived, or any request-and-approve flow for members. The ticket is about staff.
- Changing how late fees are worked out, or how much they are per day.
- Paying a fine, or undoing a payment. Payments already have their own route.
- Telling the member about the waiver. The ticket does not mention a message.

## Open questions

1. What does the amount mean? Is it the whole fine being cancelled, or the part of it being waived? The title
   says "cancel a fine", but the request carries an amount.
2. If the amount is a part, can it be more than what is still owed on the fine after payments already made? What
   happens when it equals exactly what is still owed?
3. What counts as a good reason? Is a reason always required, and is there a minimum or maximum length?
4. Can a fine that is already fully paid be waived? Can a fine that has already been waived be waived again?
5. Once waived, does that amount stop counting as owed, so the member's borrowing limit is affected? The ticket
   does not say.
6. What should happen when the request is wrong: a missing reason, an amount that is not a positive whole number
   of cents, or an amount that is too large? Which error codes and status codes?
7. Is there a limit on how much one staff member can waive, or should a second person have to approve large
   waivers? The ticket says nothing about this.
8. Can a waiver be reversed? If so, who can do it, and what does the fine show afterwards?
9. Should the member be told the fine was waived? If yes, how, and what should the message say?
10. Which fields does the returned fine show after a waiver? The ticket says "returns the fine" without listing
    them.
