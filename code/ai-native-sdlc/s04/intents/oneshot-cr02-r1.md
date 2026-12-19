# Intent: Expire holds nobody collects

Status: draft

## Problem

When a returned copy is wanted by a member with a hold, the copy is put on the hold shelf for that member and the
hold becomes "ready". The hold stays ready until the member collects it or cancels it. If the member never comes,
nothing ends the hold. The copy stays on the shelf, no other member can borrow it, and the members waiting behind
on the same title never get it.

The message sent to the member says the copy will be kept for a set number of days (7 in the current settings).
Nothing in the system checks that time, so the promise is not enforced.

## Who it affects

- Members who placed a hold and never collect the copy kept for them.
- Other members waiting for the same title, who cannot get a copy while it is held for someone who has not come.
- Library staff at the desk, who have a copy on the shelf that they cannot lend to anyone else.

## What they want

- Holds that nobody picks up stop blocking the copy.
- A way to run this: an endpoint, POST /jobs/expire-holds, that expires those holds and returns the number it
  expired, as {"expired": <number>}.

## Rules and limits

- Holds that nobody picks up should stop blocking the copy.
- The ticket sets no other rules. Anything that still needs a decision is under Open questions.

## Out of scope

- Anything the ticket does not mention. In particular, it does not ask for changes to borrowing, loans, fines,
  placing or cancelling holds, or the legacy catalogue.

## Open questions

1. How long must a hold sit on the shelf before it counts as one nobody picked up? The current setting is 7 days,
   and the member message repeats it. Should expiry use that number, or another one?
2. When a hold expires, what happens to its copy? Is it free for anyone to borrow, or does it go to the next member
   waiting for the same title?
3. Should the member be told that their hold has expired? If so, what should they be told?
4. What status should an expired hold have? The data model already has an "expired" status for holds, but nothing
   sets it today. Should members see that status?
5. Who may call POST /jobs/expire-holds? The architecture notes say scheduled jobs run with a staff identity. Is
   that the only caller?
6. Should this job run on its own, once a day, on the scheduled-job timetable (07:00 UTC), or only when someone calls
   it? The code has no jobs endpoint yet.
7. Should the returned number count only the holds expired by that call? If the endpoint is called again straight
   away, should it report 0?
