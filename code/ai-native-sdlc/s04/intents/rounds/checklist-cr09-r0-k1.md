# Intent: Record a lost item

Status: draft

## Problem

When a member doesn't bring a borrowed item back, staff have no way to record that. The only way to close a loan
today is to record a return, which puts the copy back on the shelf as if it were in the building. The copy record
allows a status for a missing copy, but nothing in the system sets it.

## Who it affects

- Library staff, who would record that an item is lost and, later, that it has been found.
- The member who has the loan when the item is recorded as lost.
- The member who is next waiting for a title, if a found copy goes to a hold.

## What they want

Staff can record that a borrowed item is lost. Then the loan is closed and the copy is taken out of use. The member
is charged for the item.

If the item turns up later, staff can record that it has been found. Then the copy goes back into use: to the next
person waiting for that title if there is one, otherwise back on the shelf.

Both actions return the loan.

The ticket gives no reason beyond the problem above.

## Rules and limits

- Staff record that an item is lost, and later that it has been found. The ticket says "let staff record".
- Recording a loss closes the loan.
- Recording a loss takes the copy out of use.
- Recording a loss charges the member a fixed 1500 cents ($15.00) for the replacement.
- The member is told when a loss is recorded, and the message shows the charge as $15.00.
- Recording that an item has been found puts the copy back into use.
- A found copy goes to the next person waiting for that title, if there is one. Otherwise it goes back on the shelf.
- Both actions return the loan.

## Out of scope

- Building the feature or writing its spec. This file only records what is wanted.
- Anything the ticket does not name. Things that may belong here are listed under Open questions.

## Open questions

Still to be decided. Items 1, 2, 3 and 6 came up in round 2. Items 4, 5, 7, 8 and 9 are "don't know" answers from
round 1, so they are not asked again.

1. Is the $15.00 given back if the item is found later?
2. If the loan was overdue when the loss is recorded, is a late fine charged too, as on a return?
3. The $15.00 is more than the $10.00 at which the system already stops a member borrowing. Should the member be
   blocked from borrowing until they pay it, as with other fines?
4. When a lost item is found, is the member's loan reopened, or only the copy returned to use?
5. Can members report a loss themselves, or only staff?
6. What exactly does the member's message about the loss say?
7. Is the member told when a find is recorded, and if so, what does it say?
8. What happens when a loss is recorded on a loan that was already returned, when it is recorded twice, or when a
   find is recorded for a copy that is not recorded as lost?
9. Does staff have to give a reason for a loss or a find?
