# Intent: Check in the night book drop in one go

Status: draft

## Problem

Members return books through the night book drop when the library is closed. Staff then have to check those
copies in. Today the system only takes one return at a time: the desk checks in one loan per request, so a full
drop means many separate steps. Staff want to check in everything from the drop in one go, and see what happened
to each copy.

## Who it affects

- Library staff who open the night book drop and check items in.
- Members who return items through the drop.
- Members waiting for a copy that comes back in the drop.

## What they want

- One action that checks in every copy scanned from the night book drop.
- The copies are identified by their copy ids, as scanned.
- The answer lists one result per copy, in the same order the copies were scanned.
- Each result says either that the copy was returned, or a short code for what went wrong with that copy.
- One bad scan does not stop the other copies in the batch from being checked in.

## Rules and limits

- Each copy gets either "returned" or a short code for what went wrong.
- The codes known so far: `unknown_copy` when the copy does not exist, and `not_on_loan` when the copy is not on
  loan.
- Results come back in the order the copies were scanned.
- A copy taken from the drop counts as returned on the last open day before the day it is checked in. Late fees
  are worked out from that day.
- A batch can hold at most 100 scans. A larger batch is refused with a bad-request answer, and nothing is checked
  in.

## Out of scope

- Building the feature. This document says what is wanted and why; it does not design how.

## Open questions

These still have to be decided before a spec is written:

- Does staff need more than the short code for a copy that could not be checked in?
- Is a late fee charged for a drop return the same way as for a desk return? (Asked; the requester does not know.)
- If the same copy is scanned twice in one batch, what result does the second scan get?
- If the same batch is sent twice, or the request fails halfway, what should happen? (Asked; the requester does
  not know.)
- Who may run the check-in: any member of staff, or only certain staff? (Asked; the requester does not know.)
- Should a copy that has a hold waiting for it be set aside for that member, and should that member be told?
- Does the one-at-a-time return at the desk stay as it is?
