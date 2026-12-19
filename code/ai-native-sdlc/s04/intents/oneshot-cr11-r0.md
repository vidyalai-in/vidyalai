# Intent: Check in the night book drop in one go

Status: draft

## Problem

Items that members return through the night book drop have to be checked in by staff. The ticket asks for all of
them to be checked in together, in one action, instead of one at a time.

Today the app has a single check-in: staff send one request per loan, identified by the loan's id. Nothing checks in
several items at once, and nothing takes the copy ids that come off the drop. (See `lendline/app.py`, the
`return_loan` route.)

## Who it affects

- Library staff, who would check in the drop with one action.
- Members whose items are in the drop, since their loans close when it is checked in.
- Members waiting for those copies, if a copy is wanted by a hold.

## What they want

- Staff can check in every item from the night book drop in a single request.
- Each item is identified by its copy id.
- The reply gives one result per item, in the order the items were scanned.
- Each result is either `returned`, or a short code saying what went wrong with that item.

## Rules and limits

- Only staff check in the drop.
- The items are checked in in the order they were scanned.

## Out of scope

Nothing in the ticket is excluded explicitly. Building the solution is out of scope for this document: it is for the
spec writer.

## Open questions

- What are the short codes, and what does each one mean? The ticket asks for a code for what went wrong but does not
  name any.
- If one item fails, do the other items still get checked in, or does the whole batch fail?
- How many copy ids can one request carry? The ticket sets no limit.
- What happens if the same copy id appears twice in one batch?
- What happens to a copy that has no open loan, such as one that is already back, is on the hold shelf, is marked
  missing, or is not known to the system? Which code does each get?
- Should a batch check-in do everything a single check-in does today, such as charging a late fee, moving the copy to
  the hold shelf for a waiting member, and messaging that member? The ticket does not say.
- Does the drop scanner give copy ids, or does staff look up loan ids? The ticket assumes copy ids.
