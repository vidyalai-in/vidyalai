# Intent: Record a lost item

Status: draft

## Problem

When a member loses a borrowed item, staff have no way to record it. The loan can only be closed by a return, so a
lost item keeps showing as on loan. When the item later turns up, there is no way to put it back into use either.

## Who it affects

- Library staff, who record the loss at the desk.
- Members who have borrowed the item.

## What they want

- Staff can record that a member has lost an item. This closes the loan and takes the copy out of use.
- The member is charged a replacement charge for the lost item.
- The member gets a message when an item is recorded as lost. The message shows the charge as `$15.00`.
- If the item turns up later, staff record that it was found. The copy goes back into use.
- Both actions are available through the API: `POST /loans/{id}/lost` and `POST /loans/{id}/found`. Each returns the loan.

## Rules and limits

- Staff record the loss.
- Recording a loss closes the loan.
- Recording a loss takes the copy out of use.
- The replacement charge is 1500 cents ($15.00).
- When a lost item is found, the copy goes to the next member waiting for that title. If nobody is waiting, it goes
  back on the shelf for anyone.

## Out of scope

- Building the feature. This document is the input for a product owner to accept and for someone to write the spec from.

## Open questions

- Should an unpaid replacement charge block new loans, the way other fines do? The requester doesn't know.
- Should the member get a message when an item is recorded as found? The requester doesn't know.
- Who may record that an item was found: staff only, or the member too? The requester doesn't know.
- Can a loss be recorded on a loan that has already been returned? The requester doesn't know.
- Should staff give a reason when they record a loss? The audit log has a field for it. The requester doesn't know.
