# Intent: Remind members before loans are due

Status: draft

## Problem

Members who have borrowed books are not reminded before the books are due. The ticket asks for a reminder to go out
before each loan's due date. The requester does not yet know why this is wanted, or what happens today without it.

## Who it affects

- Members who have books on loan. They are the ones who get the reminder.
- Library staff, who run the job each day. Scheduled work in Lendline is called once a day by cron, with a staff
  identity.
- The mail service, which picks up messages from the outbox and sends them. This feature only puts messages in the
  outbox.

## What they want

- Members are reminded before their books are due.
- The job is reachable at `/jobs/due-reminders`, the address named in the ticket.
- The job replies with the number of messages it queued, as `sent`.
- The messages go to the outbox.

## Rules and limits

Stated by the requester:

- The first reminder goes out 2 days before the due date.
- If the library is closed on the due date, the first reminder goes out 3 days before it instead.
- A loan due on a closed day still gets its reminder, 3 days before.
- A member gets one message per due day, covering all the items of theirs due that day.
- The message says how many items are due, for example "3 items", and gives the due date as `YYYY-MM-DD`.
- If another member is waiting for any of the items due that day, the message also says "someone is waiting". Whether
  a hold on the title alone counts, or only a copy set aside for that member, is not yet known. See Open questions.
- The job reports how many messages it sent.
- Messages go to the outbox.

## Out of scope

- Sending the messages. The ticket ends at the outbox; the mail service sends from there.

## Open questions

- Does "someone is waiting" count a hold on the title alone, or only a copy already set aside for another member?
  (Requester does not know.)
- What is the wording for a single item, for example "1 item"? May the team write the wording? (Requester does not know.)
- Does a loan get a second reminder, for example one more on the day before it is due? (Requester does not know.)
- If the job runs again for a loan that was already reminded, for example after a failure or a second run on the same
  day, should the member get another message? (Requester does not know.)
- Should any members be left out, for example members who have asked not to get reminders? (Requester does not know.)
- A loan borrowed too late to get its reminder in time, and loans already open on the day this goes live: do they get
  a reminder? (Requester does not know.)
- If the day a reminder should go out is a closed day, should it go out that day or the day before? (Requester does
  not know.)
- If the job fails partway through, should nothing be queued, or should the messages already queued stay queued?
  (Requester does not know.)
- Why is this wanted, and what happens today without it? (Requester does not know.)
- Who may start the job: only the daily scheduled run, or may a member of staff also start it by hand? (Requester does
  not know.)
- Is there a cap on how many members or messages one run may queue, or is every due loan covered in one run?
  (Requester does not know.)
