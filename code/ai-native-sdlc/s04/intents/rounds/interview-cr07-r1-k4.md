# Intent: Pause a hold

Status: draft

## Problem

A member who will be away for a while has no way to pause a hold. The only thing they can do with a hold today is
cancel it. A cancelled waiting hold is gone: to get the title back, the member has to place a new hold, which
puts them at the back of the line.

## Who it affects

- Members who are away and have a hold they want to keep.
- Library staff who handle members' holds and questions about them.
- Other members waiting for the same title, because how a paused hold is treated decides who gets the next copy.

## What they want

Members can pause a hold while they are away, so that the hold waits until they are back. A paused hold keeps its
place in line. While it is paused, a returned copy skips it and goes to the next person waiting.

## Rules and limits

- A member can pause a hold while they are away.
- Only a hold that is still waiting in line can be paused. A hold whose copy is already ready to collect cannot be
  paused.
- The member gives the date the pause ends, as a calendar date in the form YYYY-MM-DD. That date can be at most
  90 days from the day the pause is set.
- Setting the end date to null ends the pause at once.
- A paused hold keeps its place in line when the pause ends.
- While a hold is paused, a returned copy skips it and goes to the next person waiting.

Nothing else has been agreed yet. See Open questions.

## Out of scope

Nothing has been ruled out yet. Anything not described in this note is out of scope until the product owner says otherwise.

## Open questions

The requester does not know the answers to these. Each needs a decision from the product owner.

- Who can pause a hold and end a pause: the member, staff, or both? Can staff pause a hold for a member who asks by phone?
- Can the same hold be paused again after a pause ends, or only once?
- What goes wrong for members today that this should fix?
- The message to members says a ready copy is kept for 7 days, but no code ends a hold after 7 days, although the schema has an `expired` status. Should the 7 days be enforced? Is that part of this change or a separate one?
