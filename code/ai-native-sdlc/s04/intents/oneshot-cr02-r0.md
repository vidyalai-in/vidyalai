# Intent: Expire holds nobody collects

Status: draft

## Problem

When a copy comes back and a member has a hold on it, the copy is set aside for that member and the member is told
it is ready. If the member never comes to collect it, the copy stays set aside. Nothing in the library's system ends
that hold on its own today. Only two things free the copy: the member collects it, or the hold is cancelled. So a
copy can sit on the shelf for one person who never returns for it, and other members who want the same work cannot
borrow it.

The message the member receives says the library will keep the item for seven days. Nothing enforces that today.

There is also no job endpoint in the code yet. The architecture notes describe scheduled work as a job endpoint called
once a day by cron, but none exists.

## Who it affects

- Members who have a hold on a title, both those who collect and those who don't.
- Other members waiting for the same title, who can't borrow a copy that is set aside for someone else.
- Library staff, who look after the copies and the desk.
- Whoever runs the daily scheduled work that calls the job.

## What they want

- A job that expires the holds nobody picks up, so that those holds stop blocking the copy.
- Calling `POST /jobs/expire-holds` runs the job and returns the number of holds it expired, as `{"expired": <number>}`.

## Rules and limits

- The job is `POST /jobs/expire-holds`, and its response has the form `{"expired": <number>}`.
- Holds that nobody picks up stop blocking the copy.

## Out of scope

The ticket does not ask for any of the following:

- Changing how a member collects a hold, or how a hold is placed or cancelled.
- Changing the loan rules or the length of the loan period.
- Changing the message members receive, or sending any new message.
- Changing the daily schedule or any other scheduled job.

## Open questions

- Which holds count as "nobody picks up"? In particular, is it only a hold whose copy is set aside for a member, or
  also a hold still waiting for a copy?
- After how long does an unclaimed hold expire? The member message says seven days. Should the job use that same
  period, or a different one?
- When a set-aside copy is released, where does it go? Straight to the next member waiting for that title, or back
  to the shelf as available?
- Should the member be told that their hold has expired? If so, what should the message say?
- Who may call the job? Staff only, or the scheduled run as well?
- Should the job be run once a day by the scheduler, like the other scheduled work, or on demand?
- If the job fails part way through, should a second run be safe, and should it pick up where the first stopped?
