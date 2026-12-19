# Intent: Record a lost item

Status: draft

## Problem

A borrowed copy can be lost, and the app has no way to record it. Today a loan closes only when the copy is returned,
so a lost copy's loan stays open, and the copy stays marked as on loan. When a lost copy turns up later, there is no
way to put it back into use either.

## Who it affects

- Library staff, who would record the loss and the finding.
- Members who lose a borrowed item. Their loan would close, and they would be charged a replacement fee (see Rules and limits).
- Anyone waiting for a copy of the same title, because a lost copy is out of use and a found copy goes to the next person waiting.

## What they want

- Staff can record that a member has lost a borrowed item. This closes that loan, takes the copy out of use, and charges the member a replacement fee.
- Staff can record that a lost item has been found. The copy goes back into use.
- Both actions return the loan.

## Rules and limits

- Only staff can record a loss or a finding.
- Recording a loss closes the loan and takes the copy out of use.
- A loss is charged a flat $15.00 (1500 cents) replacement fee. No late fee is added, even if the loan was already overdue.
- When a loss is recorded, the member gets a message saying so, with the charge written as $15.00.
- Recording a finding puts the copy back into use. If someone is already waiting for that title, the copy goes to the
  next person waiting. If no one is waiting, it goes back on the shelf.

## Out of scope

- Building the feature and writing the spec. The product owner accepts this intent first.

## Open questions

1. When a lost item is found, should its loan open again, or stay closed with only the copy going back into use? The requester doesn't know yet.
2. Should the member get a message when a lost item is found? The requester doesn't know yet.
