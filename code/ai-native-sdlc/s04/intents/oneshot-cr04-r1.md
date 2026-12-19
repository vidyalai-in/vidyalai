# Intent: Remind members before loans are due

Status: draft

## Problem

Members who have books on loan get no reminder before those books are due. The ticket asks for one. It does not say
why, so the reason is still to be confirmed with the requester.

What exists today: a loan records a due date (`due_on`, set when the book is borrowed), and the system charges a
late fee when a book comes back after that date. The only message the system queues to members is the "your held
item is ready" message. The README says members "get reminders", but no code sends a reminder about a due date.

## Who it affects

- Members with books on loan, who would receive the reminder.
- Library staff, who would run or check the job that sends the reminders.

## What they want

- A reminder to members with books on loan, sent before those books are due.
- A job that sends these reminders and reports how many messages it queued.
- The messages go into the outbox, which the mail service collects. The system does not send them itself.

## Rules and limits

- The reminder goes out before the books are due. (The ticket does not say how long before; see Open questions.)
- The job reports the number of messages it queued.
- Messages go to the outbox.

## Out of scope

- Sending email, post or text messages directly. The outbox is the hand-off point.
- Changing how loan periods, fines or the due date work.

## Open questions

- Why is this wanted, and what problem should it solve? The ticket does not say.
- How long before the due date should a reminder go out? One day, a few days, or a set number of days chosen by the
  library?
- Are reminders for overdue books wanted? The ticket asks only for reminders before the due date.
- Do reminders for holds (for example, a reminder to collect a ready item) belong in this ticket? The ticket does not
  mention them.
- Should the reminder be one message for each member who has loans due soon, or one message for each loan?
- Which loans count as "due soon"? Only loans whose due date falls within the reminder window, or all open loans?
- How often should the job run, and who runs it? The architecture notes describe a daily scheduled run with a staff
  identity. Does this job follow that, or is it run by hand as well?
- If the job runs twice on the same day or on consecutive days, should a member get the same reminder again for a
  loan they have already been reminded about?
- What should happen to a member who has no contact details on file, or whose details are incomplete?
- Should a member be able to turn reminders off?
- Should a staff member be able to see which reminders were sent, and when?
