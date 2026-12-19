# Intent: Pause a hold

Status: draft

## Problem

Members go away, and while they are away they want to keep a hold on a title without losing their place. Today
there is no way to pause a hold. The only action a member can take on a hold is to cancel it, and a cancelled hold
ends.

## Who it affects

- Members who place holds and go away.
- Library staff who handle holds and the queue.
- Other members waiting for the same title, because a paused hold changes who gets a copy that comes back.

## What they want

- Let members pause a hold while they are away.
- The member gives the date the pause ends, as `YYYY-MM-DD`.
- A pause keeps the hold's place in the queue. It does not give the member's place to someone else while it lasts.
- The result of the request is the hold.
- A member can end a pause early by setting the end date to null, and the pause ends at once.

## Rules and limits

- A pause can last at most 90 days from today. An end date later than that is refused with a 409; it is not cut back
  to 90 days.
- Pausing a hold again replaces the end date. It does not add a second pause.
- A hold is paused through the end date, and it counts again the day after.
- A hold that is already ready (a copy is kept on the shelf for the member) can't be paused. The request is refused
  with a 409.
- When the pause ends, the hold keeps its place in the queue and is ahead of later holds again.
- If a copy comes back to the library while a hold is paused, the copy skips the paused hold and goes to the next
  member waiting for that title.

## Out of scope

- Nothing else has been asked for yet. Anything not listed under "What they want" is out of scope until the requester
  says otherwise.

## Open questions

- Is the day the pause is set counted as the first paused day? Is an end date that is today or in the past refused?
  (Requester does not know.)
- Closed days: if the end date falls on a day the library is closed, is the hold back in the queue on that day or on
  the next day the library is open? (Requester does not know.)
- What happens when a pause is asked for a hold that is already cancelled or collected? (Requester does not know.)
- Who may pause a hold: only the member who placed it, or also staff on the member's behalf? (Requester does not know.)
- Should the member be told when a pause starts and when it ends? (Requester does not know.)
- Is there a limit on how many pauses a member or a hold can have? (Requester does not know.)
- Do paused holds count toward a member's limit of 8 open holds? (Requester does not know.)
- While a hold is paused, does the hold itself show that it is paused, and what end date does it show? (Requester does
  not know.)
