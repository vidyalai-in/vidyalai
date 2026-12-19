# Intent: Record a lost item

Status: draft

## Problem

When a member loses a borrowed item, the library has no way to record it. The only action that closes a loan is
returning it, and returning a copy puts it back on the shelf as available to borrow. So a copy that is lost, and
will not come back, can be lent out again as if it were on the shelf. The ticket gives no other reason for the
change.

If the item turns up later, staff need a way to put it back into use. Today there is nothing to do that either.

## Who it affects

- Staff at the library desk, who would record the loss and, later, the find.
- The member who had the loan, whose loan would be closed.
- Other members, who could be asked to wait for or borrow a copy whose state is now in question. The ticket does
  not say how.
- The product owner and whoever writes the spec from this intent.

## What they want

- Staff can record that a member has lost an item. This closes the loan and takes the copy out of use.
- Staff can record that a lost item has been found. The copy goes back into use.
- Both actions are available as calls that return the loan:
  - `POST /loans/{id}/lost`
  - `POST /loans/{id}/found`

## Rules and limits

- Only staff record a loss or a find. (The ticket says "Let staff record".)
- Recording a loss closes the loan.
- Recording a loss takes the copy out of use.
- Recording a find puts the copy back into use.
- Both calls return the loan.

## Out of scope

- Writing the spec, and building the feature. This document only states the intent.
- Any change to the existing return action. The ticket does not mention it.

## Open questions

1. What happens to the copy when it is lost? The ticket says "out of use" but does not say which state it takes.
   The database already allows a copy to be marked `missing`, though no code sets it today. Is that the meaning
   intended?
2. What happens when a loss is recorded on a loan that is already closed (returned, or already recorded as lost)?
3. Does a lost item carry a charge to the member, such as a replacement cost or a fine? The ticket is silent.
4. Does the member's loan count or borrowing rights change while a loss is open? The ticket is silent.
5. When a found item goes back into use, where does it go: back to the shelf as available, or back to the member
   if they still have it? The ticket says only "back into use".
6. Does a find reopen the loan that was closed by the loss, or does the loan stay closed? The ticket says only
   that the copy goes back into use.
7. Can a find be recorded for a copy that was never recorded as lost? What should happen if it is?
8. If a hold is waiting for the title of a lost copy, does anything change for that hold? The ticket is silent.
9. Is the member told when a loss is recorded, or when a find is recorded? The ticket is silent.
10. Should staff give a reason, a date, or both when recording a loss or a find? The ticket is silent.
11. Who may record a find: any staff member, or only the staff member who recorded the loss? The ticket says only
    "staff".
