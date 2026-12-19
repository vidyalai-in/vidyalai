# Intent: Remind members before loans are due

Status: draft

## Problem

Members borrow books for a fixed loan period, and a late return costs money. Today the library has no way to tell a member that a loan is coming due. The system only charges a late fee after a copy comes back late. The ticket does not say why reminders are wanted, and the requester does not know the reason either. A likely reason, not confirmed: to stop members going overdue and paying late fees.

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
- Nothing is sent for a loan that has been returned.

## Out of scope

- Sending the messages by post, text or email. The outbox is handed to the mail service, as it is today.

## Open questions

- If the day 2 days before the due date is itself a closed day, should the reminder go out on the open day before it, or be skipped? (Requester does not know.)
- Should loans that are already overdue get a reminder, or only loans that are not yet due? (Requester does not know.)
- If the job runs again for a loan that was already reminded (after a failure, or run by hand), should the member get a second reminder? (Requester does not know.)
- Can a member turn reminders off? (Requester does not know.)
- Why are reminders wanted? Is the aim to stop late fees? (Requester does not know.)
