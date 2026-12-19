# Intent: Pause a hold

Status: draft

## Problem

A member who is away cannot ask the library to hold their place. Today a member can place a hold or cancel it, and
nothing else can be done to a hold from the member's side. The ticket asks for a way to pause a hold while the
member is away. The ticket gives no further reason.

## Who it affects

- Members who have a hold and will be away for a while.
- Staff at the desk, who handle copies that come back and the holds waiting for them. Whether staff can pause a hold
  for a member is not known yet (see open questions).

## What they want

- A member can pause one of their own holds while they are away.
- The member gives a date until which the hold stays paused.
- While a hold is paused, a copy that comes back goes to the next member in line who is not paused. The paused hold
  is skipped.
- When the pause ends, the hold keeps its original place in line. It is ahead of later holds again.
- The member can change the pause date by pausing again. The member can end a pause at once by setting the date to
  null.
- The reply is the hold, as it is after the pause is set.

## Rules and limits

- The pause date is a calendar date, written YYYY-MM-DD.
- The hold is paused through that date. It counts again the day after.
- Each pause can run at most 90 days from today. A longer pause is refused with a 409.
- A hold that is already ready to collect cannot be paused. The request is refused with a 409.

## Out of scope

- How the pause is stored and the exact shape of the request and reply. The ticket shows one way to call it. The
  spec writer decides the details.

## Open questions

Not known by the requester. These need a decision before the spec is written. Nobody asked the requester again.

- Should the member get a message when a pause starts and when it ends?
- Should the member see on their list of holds that a hold is paused, and until when?
- Does a paused hold still count toward the member's limit on holds?
- Is there a limit on how many pauses a member can have, or on the total number of days they can pause?
- Is a pause date that is today or earlier refused?
- Can staff pause a hold for a member, or only the member?
- How long is a copy kept on the shelf when its hold is ready? The library's config keeps a ready copy for 7 days, but
  it is not known whether that applies to paused holds.
