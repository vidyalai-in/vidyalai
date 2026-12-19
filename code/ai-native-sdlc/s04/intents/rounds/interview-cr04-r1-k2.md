# Intent: Remind members before loans are due

Status: draft

## Problem

Members are not told before their books are due. Today the system only queues one kind of message to members:
the notice that a hold is ready to collect (`lendline/holds.py`). Each loan already has a due date, and a book
returned late is charged a fine per day, so a member who doesn't know the date can end up owing money.

The requester does not know yet what the library hopes to gain from reminders; see Open questions.

## Who it affects

- Members who have books on loan. Each loan records which member has it and the date it is due.
- Library staff, who will trigger the reminder job.
- The mail service, which takes messages from the outbox and sends them. This work does not send anything itself.

## What they want

- A job that, when run, works out which members have a book due soon and queues a reminder for each of them in the
  outbox.
- The job reports back how many messages it queued.
- Reminders are about books that are not yet due. The ticket does not ask for anything about books already overdue.

## Rules and limits

- A member gets a reminder 2 days before a book's due date. If the library is closed on the due date, the reminder
  goes out 3 days before instead.
- A member gets one message per run, however many books are due. The message says how many items are due, for
  example "3 items". It does not name the books.
- Messages go to the outbox.
- The job's result is the number of messages it queued.

## Out of scope

- Reminders for overdue books. The ticket asks only for reminders before the due date.
- Sending messages directly. Messages go to the outbox, and the mail service sends them.
- Reminders about holds. The ticket doesn't mention them.

## Open questions

- What is the reason for the reminders: fewer late returns, fewer fines, or something else? The requester doesn't
  know yet.
- Should members be able to turn these reminders off? The requester doesn't know yet.
- What happens if the job runs twice on the same day, or runs again after a failure? Should a member get a second
  reminder for the same loan? The requester doesn't know yet.
- Should the job run every day, including on days the library is closed? The 2-day and 3-day rule depends on this.
  The requester doesn't know yet. The existing schedule calls scheduled jobs at 07:00 UTC, but the ticket doesn't
  say whether this job uses it.
