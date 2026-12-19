# Intent: Expire holds nobody collects

Status: draft

## Problem

When a copy comes back and a member has a hold on that title, the copy is set aside for that member and they are told
it is ready. Nothing ends that wait. If the member never comes to collect it, the copy stays set aside: other members
cannot borrow it, and the next member waiting for that title does not get it either. The copy stays blocked for as
long as the hold is left alone.

Members are told the item is kept for a number of days, but nothing acts on that number today.

## Who it affects

- Members who have a ready hold and do not collect it.
- Members waiting for the same title, who cannot get the copy while it is set aside.
- Other members who want to borrow that title and are refused.
- Library staff, who see how many holds the job expired. Who may call the job is an open question.

## What they want

- A job that finds holds nobody has picked up and expires them, so that they stop blocking the copy.
- The ticket names the entry point `POST /jobs/expire-holds`, and asks that it returns the number expired as
  `{"expired": <number>}`.

## Rules and limits

- Holds that nobody picks up should stop blocking the copy.
- A ready hold expires seven days after the day it became ready. Closed days do not count toward the seven. It expires
  on the day after the seventh open day.
- If someone else is waiting for that title, the copy goes to the next waiting person, who gets their own full seven
  days. If nobody is waiting, the copy is available again for anyone to borrow.
- The member whose hold expired is told that it has expired.
- The job returns the number of holds it expired.

Nothing else has been stated yet. Anything beyond this is in Open questions.

## Out of scope

- Not in the ticket: changing how holds are placed, cancelled or collected, apart from the expiry itself. To confirm.

## Open questions

1. What should the message to the member whose hold expired say, and when should it go out? The requester does not
   know.
2. If the job fails part way, or is run twice on the same day, what should happen? The requester does not know.
3. When the copy goes to the next waiting person, should they be told it is ready? If so, should that message go
   before or after the message to the member whose hold expired? The requester does not know.
4. Are there holds the job must leave alone, or cases where the seven days do not apply (for example a copy marked as
   missing)? The requester does not know.
5. Who may call the job: only the daily schedule, or staff by hand too? The requester does not know. For context, the
   architecture notes say scheduled jobs are called once a day by cron with a staff identity, and no jobs route exists
   in the code yet.
6. Is there a limit on how many holds one run may expire? The requester does not know.
