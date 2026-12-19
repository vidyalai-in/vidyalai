# Intent: Remind members before loans are due

Status: draft

## Problem

Members borrow books for a fixed loan period, and a late return costs money. Today the library has no way to tell a member that a loan is coming due. The system only charges a late fee after a copy comes back late. The ticket does not say why reminders are wanted. Working assumption (to confirm): the aim is to stop members from going overdue and paying late fees.

## Who it affects

- Members who have books on loan. They get the reminders.
- Library staff, who would run the reminder job and see how many messages it sent.

## What they want

- Members are reminded before their books are due.
- A job the library can run, `POST /jobs/due-reminders`, which replies `{"sent": <number of messages>}`.
- The messages are put in the outbox. Nothing in this change sends them.

## Rules and limits

- A reminder goes out 2 days before the loan's due date.
- If that due date is a day the library is closed, the reminder goes out 3 days before it instead.
- A member gets one message per day, covering all the items due that day, however many there are.

## Out of scope

- Sending the messages by post, text or email. The outbox is handed to the mail service, as it is today.

## Open questions

- If the day 2 days before the due date is itself a closed day, what happens? (Not yet answered.)
- If a member returns the book before the reminder day, is there still a reminder? (Not yet answered.)
- Should loans that are already overdue get a reminder, or only loans that are not yet due? (Requester does not know yet.)
- If the job runs again for a loan that was already reminded (after a failure, or run by hand), should the member get a second reminder? (Requester does not know yet.)
- Can a member turn reminders off? (Requester does not know yet.)
- Why are reminders wanted? (Confirm the working assumption in Problem.)
