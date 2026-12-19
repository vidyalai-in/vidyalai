# Intent: Waive a fine

Status: draft

## Problem

Today a fine can only go down by the member paying it. Staff have no way to cancel a fine that should not stand,
for example when there is a good reason the member should not owe it. Until the member pays, the fine stays on
their balance, so they owe money the library has decided not to collect.

## Who it affects

- Library staff, who would be the ones cancelling fines.
- Members who have a fine on their record, since their balance changes when a fine is waived.

## What they want

- Staff can cancel ("waive") a fine when there is a good reason.
- The waiver is recorded with the reason given.
- The request gives an amount in cents, so the caller says how much is being waived.
- After the waiver, the caller gets back the fine.

The ticket proposes a concrete request shape for this. The spec writer should take it from the ticket.

## Rules and limits

- Only staff can waive a fine. Members cannot.
- A waiver needs a good reason.

## Out of scope

- Paying a fine. That already exists.
- How fines are charged in the first place.

## Open questions

- What counts as a good reason? Is there a fixed list of reasons, or free text?
- Does the amount mean the amount to waive, or the whole fine? Can a waiver cover only part of what is owed?
- Can a waiver be larger than what is still owed on the fine? If so, what happens to the difference?
- Can a fine that is partly paid be waived? Can a fine that is fully paid be waived?
- Does a waiver reduce the member's balance straight away, and how does it show in the member's fine history?
- Can a waiver be reversed or corrected once made?
- Is there a maximum amount, or a limit per staff member, or does a second person need to approve?
- Should the member be told when a fine is waived? If so, how?
- What should happen if the fine does not exist, or if the amount is zero, negative, or not a whole number of cents?
