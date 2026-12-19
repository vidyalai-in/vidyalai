# Intent: Remind members before loans are due

Status: draft

## Problem

Members borrow copies for a fixed loan period, and each loan has a due date. Today the service does not tell a member
that a loan is coming up. The only message the service writes to members is the one for a hold that is ready to
collect. A member who forgets a due date finds out only when the copy comes back late and a fine is charged.

The ticket does not say what outcome it is meant to produce beyond the reminder itself. See Open questions.

## Who it affects

- Members who have copies on loan. They are the ones who would receive the reminder.
- Library staff, who will run the reminder job. The ticket does not say who runs it. See Open questions.
- The mail service, which picks up messages from the outbox and sends them. This work does not send anything itself.

## What they want

- A job that finds members whose books are due soon and queues a reminder for them, so the reminder goes out before
  the book is due and not after.
- The job runs when `POST /jobs/due-reminders` is called.
- The job answers with the number of messages it queued, in the form `{"sent": <number of messages>}`.
- The messages go to the outbox.

## Rules and limits

- Reminders are for members before their books are due.
- Messages go to the outbox.
- The job's response reports how many messages it sent.

## Out of scope

- Sending the messages. The ticket says they go to the outbox, and the mail service picks them up from there.
- Anything after a book is due: overdue notices, fines or reminders that repeat once a loan is late. The ticket does not
  ask for these.

## Open questions

1. How long before the due date should a reminder go out: a fixed number of days, or some other rule? The ticket does
   not say.
2. Should a member get one reminder per loan, or may the same loan be reminded again on later runs of the job, until
   it is returned or falls due?
3. What should the reminder say? The ticket does not give the wording or what it should include.
4. Who calls `POST /jobs/due-reminders`, and how often? The architecture document says scheduled jobs are called by
   cron once a day at 07:00 UTC with a staff identity. Should this job run on that schedule, or be started by hand?
5. If a loan falls due on a day the library is closed (the closed days are set in the configuration), should the
   reminder be sent earlier, later, or on the same day regardless?
6. Should members who have fines owed, or who are otherwise blocked from borrowing, still get a reminder about loans
   they already have?
7. What outcome is the library hoping for (fewer late returns, fewer late fees, something else)? This decides how the
   reminder rules should be judged once it is live.
