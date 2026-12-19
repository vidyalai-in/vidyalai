# Intent: Record a lost item

Status: draft

## Problem

When a member loses a borrowed item, staff have no way to say so. The only action that closes a loan is returning
it. A return means the copy is back on the shelf, so it can be lent out again or held for the next member waiting
for that title, and a late fee can be charged if the loan is overdue. None of that is true of a copy that is lost.
Staff need a separate way to record the loss, so the loan is closed and the copy is taken out of use.

The schema already has a "missing" status for copies, but nothing in the application sets it today.

## Who it affects

- Library staff, who would record the loss and, if the item turns up, record that it was found.
- The member who lost the item, whose loan would be closed.
- The copy itself, which would stop being lent or held until it is found again.

## What they want

- Staff can record that a member has lost an item. This closes the loan and takes the copy out of use.
- If the item turns up later, staff can record that it was found. The copy goes back into use.
- Each of the two actions returns the loan record, as the other loan actions do.

## Rules and limits

- Only staff record a lost item or a found item.
- Recording a loss closes the loan.
- Recording a loss takes the copy out of use.
- Recording that an item was found puts the copy back into use.

## Out of scope

- Members reporting a loss themselves. The ticket says staff record it.
- Anything about how a member pays for a lost item, beyond the open questions below.
- Changes to the legacy catalogue, which owns titles and authors.

## Open questions

- Does a loss charge the member anything? If so, how much, and is it a fine, a replacement cost, or both? The
  ticket says nothing about money.
- If a loss is later reversed because the item is found, does the loan come back open, or does it stay closed?
- Where does the copy go when it is found: available for anyone to borrow, or kept for a waiting hold on the same
  title, as a returned copy is today?
- What status does a lost copy show while it is out of use? Should it use the existing "missing" status?
- What if the copy is found after it has been lent to someone else, or after a hold has been placed on it? Is
  "found" refused in that case?
- Can a loss be recorded for a loan that is already closed, for example one that was returned by mistake? Can
  "found" be recorded for a copy that was never recorded as lost?
- Should a loss be recorded with a reason, as other staff actions can be? Is a reason required?
- Should the member be told when a loss is recorded? The ticket does not say.
- Does a loss affect members who are waiting for a hold on the same title?
