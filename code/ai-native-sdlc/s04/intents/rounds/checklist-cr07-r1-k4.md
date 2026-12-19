# Intent: Pause a hold

Status: draft

## Problem

The ticket asks that members can pause a hold while they are away. It gives no other reason.

Today a member can place a hold and cancel it, and nothing else. A member who is away and wants to keep their place
in the queue has no option: cancelling the hold closes it and gives up the place. The repo has no way to pause a hold.

## Who it affects

- Members who have a hold and will be away when it would otherwise be used.
- Library staff who deal with holds and the copies kept for members.
- Members waiting behind the paused hold for the same title. When a copy comes back during a pause, it goes to them.

## What they want

- A member can pause one of their own holds while they are away.
- The member gives a date, in the form YYYY-MM-DD, until which the hold is paused.
- The request gives back the hold.

## Rules and limits

- Only a hold that is still waiting in the queue can be paused. A hold that is already ready to collect (its book is
  on the shelf for the member) can't be paused, and the request is refused.
- A paused hold that resumes keeps its place in the queue, ahead of holds placed after it.
- A pause can last at most 90 days from today. A longer pause is refused.
- The hold stays paused through the "until" date and counts again the day after.
- If a member asks to pause a hold that is already paused, the new date replaces the old one.
- If a copy comes back to the library while a hold is paused, it goes to the next member waiting in line. The paused
  hold is skipped for that copy and keeps its place in the queue.
- No exceptions to these rules are known.

## Out of scope

- Anything the ticket does not describe. The ticket covers only pausing a hold. Resuming early, changing other hold
  rules, and changing how holds are placed or cancelled are not covered unless the open questions bring them in.

## Open questions

Still open. The requester does not know these yet, so they are recorded as open, not decided:

- Does a ready copy's seven-day keeping period stop while the hold is paused? (The repo has a seven-day setting and an
  "expired" status, but no code expires holds.)
- May the same hold be paused again after a pause ends?
- Is there a cap on how many pauses a member may make, or on the total days paused in a year? The requester does not
  know yet.
- Who may pause a hold: the member only, or staff too, for a member who asks by phone?
- Should the member be told when a pause starts or ends? If so, what should the message say?
- If the day the hold comes back is a closed day (the library is shut on Sundays), when does the hold come back?
- Does a paused hold count toward the limit on open holds, and does it still stop the member placing a second hold on
  the same book?
- What should happen if the "until" date is today, in the past, or not a real date: should the request be refused,
  and with what message?
