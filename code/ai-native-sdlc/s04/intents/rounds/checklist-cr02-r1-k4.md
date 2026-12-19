# Intent: Expire holds nobody collects

Status: draft

## Problem

When a returned copy has a member waiting for it, the copy is set aside on the hold shelf for that member and the
member is told it is ready. If the member never comes to collect it, nothing ends that hold. The copy stays on the
shelf, reserved for someone who has not come, so no one else can borrow it and the next member in line is never
told that it is free.

The repository already has a status for a hold that has run out (expired), but nothing ever sets it. The message
sent to members says the library will keep a ready item for 7 days, but no code enforces that time limit.

## Who it affects

- Members who have a hold on a title and do not collect it.
- Members waiting behind them for the same title, who cannot get the copy while it is kept for someone who has
  not come.
- Library staff, who see copies stuck on the hold shelf.

## What they want

- Holds that nobody picks up stop blocking the copy.
- A job, run as `POST /jobs/expire-holds`, that does this and replies with the number of holds it expired.

## Rules and limits

- Holds that nobody picks up stop blocking the copy.
- The job replies with the number of holds it expired.
- Only ready holds expire. A hold that is still waiting, with no copy yet, does not expire.
- A ready hold is kept for 7 days, counted from the day it became ready.
- Days the library is closed do not count. Sundays are skipped.
- A hold expires the day after the seventh counted day.
- If another member is waiting for that title, the copy goes to them, and they get their own full 7 days.
- If nobody is waiting, the copy is available again for anyone to borrow.
- The member whose hold expired is told.
- After one of a member's holds expires, that member cannot place a new hold on the same title for 14 days.

## Out of scope

- Nothing has been ruled out yet by the requester.

## Open questions

- What is the member whose hold expired told, and what should the message say? The requester does not know yet.
- In what order do the messages go out when a hold expires and the copy goes to the next member, and do they go out
  on the same day? The requester does not know yet.
- Are the 14 days counted from the day the hold expired, and are closed days skipped as they are for the 7 days?
  The requester does not know yet.
- Who may run the job: only the daily scheduled run, or staff by hand too? The requester does not know yet.
- What happens when the job runs twice in one day, or stops halfway? The requester does not know yet.
- Does anything stop a ready hold from expiring, such as the member owing fines, or the copy being marked missing?
  The requester does not know yet.
- Do holds that are already on the shelf when this goes live get the same treatment? The requester does not know
  yet.
