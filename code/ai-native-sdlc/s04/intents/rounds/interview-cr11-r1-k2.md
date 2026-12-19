# Intent: Check in the night book drop

Status: draft

## Problem

Members leave items in the night book drop when the library is closed. Staff then have to check those items in,
and today the system takes a return one loan at a time. Checking in a drop full of items means one action per item.

## Who it affects

- Library staff, who check the items in.
- Members whose items are checked in. Their loans close, and any late fee or hold notice follows from the check-in
  the same way it does today.

## What they want

Staff can check in everything from the night book drop in one go, instead of one item at a time.

Each item gets its own result, reported in the order the items were scanned. The result is either "returned" or a
short code saying what went wrong with that item.

## Rules and limits

- Only staff can check items in.
- Everything from the drop is checked in in one go.
- A batch holds at most 100 scans. A bigger batch is refused as a bad request, and nothing is checked in.
- One bad scan doesn't stop the other items in the batch. Each item is checked in on its own, and the others still
  go through.
- The results come back in the order the items were scanned.
- A copy that is scanned twice in one batch appears only once in the results.
- Each item's result is "returned" or a short code for what went wrong. Two codes are named so far:
  - `unknown_copy`: the system doesn't know the copy.
  - `not_on_loan`: the copy isn't on loan.
- The drop is emptied in the morning, and the check-in happens that morning. The return counts as made on the last
  open day before that morning. Late fees use that day, not the day staff check the item in.

## Out of scope

Anything the ticket doesn't mention, such as members checking in their own items or changing how a single return
works today.

## Open questions

1. A copy scanned twice in one batch appears once in the results. Which result should it show, and in which place?
   The requester doesn't know yet.
