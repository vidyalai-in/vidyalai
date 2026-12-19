# Intent: Remind members before loans are due

Status: draft

## Problem

Members can forget when their books are due. Today the app records a due date for every loan, but nothing tells
the member before that date. A book returned late is fined, so a forgotten date costs the member money.

Today there is no reminder job at all. The app already has an outbox for messages to members, but nothing writes a
reminder of a due date into it.

## Who it affects

- Members who have books on loan, including loans that are already out when the job starts.
- Members who are waiting for one of those same items. They are not named in the message; it only says "someone is
  waiting".
- Whoever calls the job, who gets back how many messages it queued.
- The mail service, which picks messages up from the outbox and sends them. The app itself sends nothing.

## What they want

- A job that reminds each member who has books due soon, before their books are due.
- The job is called as `POST /jobs/due-reminders`.
- The job answers with `{"sent": <number of messages>}`.
- The messages go to the outbox.
- One message per member covers the items that member has due that day. It says how many items there are and gives
  the due date as `YYYY-MM-DD`.
- When another member is waiting for any of those same items, the message also includes the words "someone is
  waiting".

## Rules and limits

- A reminder goes out exactly 2 days before the due date.
- If the library is closed on the due date, the reminder goes out 3 days before it instead.
- This applies to loans that are already out when the job starts, as well as to new loans.
- One message per member covers that member's items due that day. It says how many items and the due date,
  as `YYYY-MM-DD`.
- If another member is waiting for any of those same items, the message includes the words "someone is waiting".
- The job answers with the number of messages it queued, as `sent`.
- The messages go to the outbox.

## Out of scope

- Sending the messages. The job queues them in the outbox; the mail service sends them.
- Reminders after a book is overdue. The request only asks for reminders before the due date.

## Open questions

1. Does "the same items" mean the same copy of a book, or any copy of the same title? (Not known yet.)
2. Does a hold that is already ready on the shelf count as "waiting"? (Not known yet.)
3. Does each loan get one reminder, or several? (Not known yet.)
4. If the job runs twice on the same day, or stops halfway, should a member still get only one reminder per loan?
   (Not known yet.)
5. What should happen to loans that are already overdue? (Not known yet.)
6. What should happen when the reminder day itself falls on a closed day? The library is closed on Sundays today.
   (Not known yet.)
7. Who runs the job: the daily cron run described in the docs (07:00 UTC), staff by hand, or both? (Not known yet.)
8. If a daily run is missed, should the next run send the reminders that were missed? (Not known yet.)
9. What exact wording should the message have, beyond the item count, the due date and "someone is waiting"?
   (Not known yet.)
10. Are there members who should never get a reminder, for example members who have asked not to be contacted?
    (Not known yet.)
