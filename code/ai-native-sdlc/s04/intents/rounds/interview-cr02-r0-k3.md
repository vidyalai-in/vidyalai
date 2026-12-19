# Intent: Expire holds nobody collects

Status: draft

## Problem

When a copy comes back and a member has a hold on that title, the copy is set aside for that member and their
hold becomes "ready". If the member never comes to collect it, the copy stays on the hold shelf indefinitely.
Nothing ends the hold. The copy can't be lent to anyone else, and the other people waiting for that title
stay waiting behind a copy that is not going anywhere.

The library already tells members that it keeps a ready copy for a set number of days (7 days today). Nothing in
the system acts on that number, so the promise is not kept by the software.

The application's design notes describe scheduled jobs, run once a day by cron, but the application has none yet.

## Who it affects

- Members who placed a hold and didn't collect the copy.
- Other members waiting for the same title, whose copies are blocked by a set-aside copy nobody collects.
- Library staff at the desk, who see copies on the hold shelf that never move.

## What they want

A way to end holds that nobody picked up, so that the copy they were holding is free again.

The ticket asks for this as a job called expire-holds, which, when run, reports how many holds it expired.

## Rules and limits

- A ready hold is collectable for 7 days after the day its copy became ready. Days the library is closed don't
  count. The hold expires the day after that window ends.
- When a hold expires and another member is waiting for the same title, the copy goes to that member. They get
  their own full 7 days.
- When a hold expires and nobody else is waiting for the title, the copy goes back on the shelf as available.
- A member whose hold expired is told that it expired.
- When the job first runs, every ready hold that is already past its 7 days expires, not only those that pass
  their window from then on.
- The job reports how many holds it expired.

## Out of scope

- Anything the ticket does not ask for.
- How holds are placed, cancelled or collected, and loans and fines in general.

## Open questions

1. Should holds that are still waiting for a copy (not yet ready) also expire, or only ready holds nobody collected?
   The requester doesn't know yet.
2. What should the message to a member whose hold expired say? The requester doesn't know the wording yet. The
   message can't name the title.
3. Who may run the job: only the scheduled daily run, or staff by hand as well? The requester doesn't know yet.
