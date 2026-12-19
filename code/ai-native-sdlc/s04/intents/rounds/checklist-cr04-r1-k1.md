# Intent: Remind members before loans are due

Status: draft

## Problem

Members can forget when their books are due. Today the app records a due date for every loan, but nothing tells
the member before that date. A book returned late is fined, so a forgotten date costs the member money.

Today there is no reminder job at all. The app already has an outbox for messages to members, but nothing writes a
reminder of a due date into it.

## Who it affects

- Members who have books on loan.
- Whoever calls the job, who gets back how many messages it queued.
- The mail service, which picks messages up from the outbox and sends them. The app itself sends nothing.

## What they want

- A job that reminds each member who has books due soon, before their books are due.
- The job is called as `POST /jobs/due-reminders`.
- The job answers with `{"sent": <number of messages>}`.
- The messages go to the outbox.
- One message per member covers the items that member has due that day. It says how many items there are and gives
  the due date as `YYYY-MM-DD`.

## Rules and limits

- A reminder goes out exactly 2 days before the due date.
- If the library is closed on the due date, the reminder goes out 3 days before it instead.
- One message per member covers that member's items due that day. It says how many items and the due date,
  as `YYYY-MM-DD`.
- The job answers with the number of messages it queued, as `sent`.
- The messages go to the outbox.

## Out of scope

- Sending the messages. The job queues them in the outbox; the mail service sends them.
- Reminders after a book is overdue. The request only asks for reminders before the due date.

## Open questions

1. Does each loan get one reminder, or several? (Not known yet.)
2. If the job runs twice on the same day, or stops halfway, should a member still get only one reminder per loan?
   (Not known yet.)
3. What should happen to loans that are already overdue? (Not known yet.)
4. What should happen when the reminder day itself falls on a closed day? The library is closed on Sundays today.
   (Not known yet.)
5. Who runs the job: the daily cron run described in the docs (07:00 UTC), staff by hand, or both?
6. If a daily run is missed, should the next run send the reminders that were missed?
7. What exact wording should the message have, beyond saying how many items and the due date?
8. Should loans that were already out when the job starts also get a reminder?
9. Are there members who should never get a reminder, for example members who have asked not to be contacted?
