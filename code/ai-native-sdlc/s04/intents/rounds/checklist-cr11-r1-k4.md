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
- The codes known so far:
  - `unknown_copy` when the copy does not exist.
  - `not_on_loan` when the copy is not on loan. This covers:
    - a copy on a hold shelf, which is not on loan and is not checked in;
    - a copy whose loan is already closed, for example one returned at the desk that day;
    - a copy marked missing, which is not checked in. When a missing copy is scanned, it goes back into use
      (its status changes from missing to available), but its result is still `not_on_loan`.
- A copy scanned twice in one batch appears only once in the answer, in the position of its first scan.
- Results come back in the order the copies were scanned.
- A copy taken from the drop counts as returned on the last open day before the day it is checked in. Late fees
  are worked out from that day.
- A batch can hold at most 100 scans. A larger batch is refused with a bad-request answer, and nothing is checked
  in.

## Out of scope

- Building the feature. This document says what is wanted and why; it does not design how.
- Anything beyond checking in copies from the night book drop. The requester's ticket covers only that.

## Open questions

These still have to be decided before a spec is written. Where the requester said they don't know, that is
marked "(don't know)", so the product owner needs to decide:

- Does staff need more than the short code for a copy that could not be checked in? (don't know)
- Is a late fee charged for a drop return the same way as for a desk return? (don't know)
- If the same batch is sent twice, or the request fails halfway, what should happen? (don't know)
- Who may run the check-in: any member of staff, or only certain staff? (don't know)
- Should a copy that has a hold waiting for it be set aside for that member, and should that member be told? If
  so, in what words? (don't know whether the member should be told the desk's words)
- Does the one-at-a-time return at the desk change? (don't know; the ticket covers only the drop check-in)
