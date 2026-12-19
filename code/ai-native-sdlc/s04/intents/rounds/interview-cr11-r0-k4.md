# Intent: Check in the night book drop in one go

Status: draft

## Problem

Items that members leave in the library's night book drop have to be checked in by staff. Today the system
checks in one returned loan per request, so staff would have to handle each item separately. The ticket asks for
all of a night's drop items to be checked in together. The ticket does not say how long this takes today or what
goes wrong, so that is not yet described here.

## Who it affects

- Library staff, who check in the night drop each day.
- Members who left items in the drop. Their loans close when the items are checked in, and a late fee may apply.
- Members waiting for a hold on a copy that comes back through the drop.

## What they want

- Staff can give the system the copies they scanned from the night book drop, all in one go.
- The system checks each copy in and reports the outcome for each one.
- Each outcome is either "returned" or a short code saying what went wrong.
- The outcomes come back in the order the copies were scanned.
- A returned copy that has a hold waiting goes on the hold shelf, and its result is marked `for_hold: true`.

## Rules and limits

- Staff check the items in. (From the ticket: "Let staff check in everything from the night book drop".)
- Each copy gets its own outcome: "returned", or a short code for what went wrong.
- A copy that can't be checked in does not stop the others in the batch. Only the other copies are still checked in.
- A batch with more than 100 scans is refused as a whole. Every scan counts toward the 100, so a copy scanned
  twice counts twice.
- A copy the system doesn't know gets the code `unknown_copy`.
- A copy that isn't out on loan gets the code `not_on_loan`. This includes a copy that has already been checked in.
- A late return from the drop is charged the late fee, as a return at the desk is.
- The return day is the last open day before the day staff check the batch in.

## Out of scope

- Building the feature. This ticket asks for an intent only; a spec comes later.
- Changing how a single loan is returned at the desk.

## Open questions

1. When a returned copy has a hold waiting for it, is the member told? The requester does not know. Going on the
   hold shelf and being marked `for_hold: true` is settled; the member notice is not.
2. Are there other reasons a copy can't be checked in, besides `unknown_copy` and `not_on_loan`, that staff need
   to see? The requester knows of none so far.
3. If the same copy is scanned twice in one batch, which result shows in the answer: the first scan's or the
   second's? The requester does not know. The copy appears only once in the answer, as they said, but the result
   that shows is not decided.
