# Spec: Remind members before loans are due

Status: draft

Source ticket: "Remind members before loans are due". Interface: `POST /jobs/due-reminders` returns
`{"sent": <number of messages>}`. Messages go to the outbox.

Rule sources below: "intent" means `changes/cr04/intent.md`, "Rules and limits", by bullet number (1 to 8, in the order
listed there). "Policy" means a file in `docs/policies/`.

## Requirements

### R1. Endpoint
`POST /jobs/due-reminders` runs the reminder job and answers 200 with the JSON body `{"sent": <number>}`.
Source: ticket, Interface; architecture.md (scheduled work is `POST /jobs/<name>`).
Example: given a staff caller and no loans due in two or three days, when the caller posts to `/jobs/due-reminders`, then the status is 200 and the body is `{"sent": 0}`.

### R2. Two days before an open due date
A loan due on a day the library is open gets its reminder on the day two days before the due date.
Source: intent, Rules and limits, bullet 1.
Example: given a loan due Monday 2026-10-26, when the job runs on 2026-10-24, then one message is queued for the member; when the job runs on 2026-10-25, then no message is queued for that loan.

### R3. Three days before a closed due date
A loan due on a day the library is closed gets its reminder on the day three days before the due date, and not two.
Source: intent, Rules and limits, bullet 2.
Example: given a loan due Sunday 2026-10-25 (closed under the default config), when the job runs on 2026-10-22, then one message is queued for the member; when the job runs on 2026-10-23, then no message is queued for that loan.

### R4. A loan due on a closed day is not skipped
A loan due on a closed day still gets its reminder, three days before the due date, like any other loan.
Source: intent, Rules and limits, bullet 3.
Example: given a loan due Tuesday 2026-10-27, and 2026-10-27 added to the library's closed dates, when the job runs on 2026-10-24, then one message is queued for the member.

### R5. One message per member per due day
For each member and each due date, the job queues one message that covers all of that member's open loans due on that date.
Source: intent, Rules and limits, bullet 4.
Example: given a member with two open loans due 2026-10-26 and one open loan due 2026-10-27, when the job runs on 2026-10-24, then one message is queued for the member about the two loans due 2026-10-26; when the job runs on 2026-10-25, then one message is queued for the member about the one loan due 2026-10-27.

### R6. Item count
The message says how many items are due, as "N items", and as "1 item" when there is one.
Source: intent, Rules and limits, bullet 5; messages.md rule 2; privacy.md rule 4.
Example: given a member with three open loans due 2026-10-26, when the job runs on 2026-10-24, then the message body contains "3 items"; given a member with one open loan due 2026-10-26, the body contains "1 item".

### R7. Due date format
The message gives the due date in the form `YYYY-MM-DD`.
Source: intent, Rules and limits, bullet 5; api.md rule 4.
Example: given a loan due 2026-10-26, when the job runs on 2026-10-24, then the message body contains "2026-10-26".

### R8. "Someone is waiting"
When another member is waiting for any item due that day, the message also says "someone is waiting"; when no one is, it does not. What counts as "waiting" is an open question.
Source: intent, Rules and limits, bullet 6; see Open questions 1.
Example: given a member's open loan due 2026-10-26 of a title that no other member has a hold on, when the job runs on 2026-10-24, then the message body does not contain "someone is waiting". (The positive case is written once Open question 1 is answered.)

### R9. Only loans that are still out
Only loans that have not been returned get a reminder.
Source: intent, Who it affects, first bullet ("Members who have books on loan").
Example: given a member's loan due 2026-10-26 that was returned on 2026-10-23, when the job runs on 2026-10-24, then no message is queued for that loan.

### R10. Message length
Each message is at most 300 characters long.
Source: messages.md rule 1.
Example: given a member with 120 open loans due 2026-10-26, when the job runs on 2026-10-24, then the message body is at most 300 characters long.

### R11. Member addressed as "you"
The message speaks to the member as "you".
Source: messages.md rule 3.
Example: given a member with three open loans due 2026-10-26, when the job runs on 2026-10-24, then the message body addresses the member as "you" (the exact sentence is an open question, see Open questions 13).

### R12. No titles, authors or work ids
A message never contains a title, an author or a work id.
Source: privacy.md rule 4.
Example: given a member's open loan of work "W-1001", titled "Dune" by "Frank Herbert", due 2026-10-26, when the job runs on 2026-10-24, then the message body contains none of "Dune", "Frank Herbert" and "W-1001".

### R13. Messages go to the outbox, nothing else changes
The job queues each message in the outbox for the member, sends nothing itself, and changes no loan, hold, fine or copy.
Source: intent, Rules and limits, bullet 8; intent, Out of scope; architecture.md (outbox).
Example: given one member with one loan due 2026-10-26, when the job runs on 2026-10-24, then the outbox gains one row for that member, and the loans, holds, fines and copies tables are unchanged.

### R14. Count reported
The `sent` value in the response is the number of messages the run queued.
Source: intent, Rules and limits, bullet 7; ticket, Interface.
Example: given two members who each have a loan due 2026-10-26, when a staff caller posts to `/jobs/due-reminders` on 2026-10-24, then the response is 200 with the body `{"sent": 2}`.

### R15. Staff only
A caller without a staff identity cannot run the job, gets 403, and nothing is queued.
Source: architecture.md (the job is called with a staff identity); api.md rule 2.
Example: given a member with a loan due 2026-10-26, when that member posts to `/jobs/due-reminders` on 2026-10-24, then the response is 403 and the outbox gains no row.

### R16. No audit entries
The job writes no entries to the audit log.
Source: audit.md rule 3.
Example: given a run that queues two messages, when the run finishes, then the audit log has no new rows.

### R17. No personal data in logs
The job never logs a member's name, email or card number, and never logs a title, author or work id on the same line as a member id.
Source: privacy.md rules 2 and 3.
Example: given a run that queues a message for member 7 about work "W-1001", when the run finishes, then the application log has no member name, email or card number, and no line has member 7 together with "W-1001" or a title.

### R18. A failed run keeps nothing
If the run fails part-way, none of the messages it queued are kept.
Source: architecture.md ("Each request runs in one transaction. An error rolls the whole request back."); see Open questions 8.
Example: given three members with loans due 2026-10-26 and an outbox write that fails on the second message, when the job runs on 2026-10-24, then the response is 500 and the outbox has no row from that run.

## Design notes

Modules and data that change, and why. No code.

- **New business module** (for example `lendline/reminders.py`). It holds the rules in R2 to R14: picks the loans, groups them, builds the text and queues the messages. Business modules do not import `app` or `web`, per architecture.md.
- **Date** comes from `ctx.clock.today()`. `clock.py` is the only place that reads the time, so tests can set the date. The run date is UTC, as the cron call is at 07:00 UTC.
- **Which loans on a run.** For a loan due on day D, the reminder day is D minus 2 if D is open, or D minus 3 if D is closed. A run on day T therefore picks loans due on T plus 2 that are open on that day, and loans due on T plus 3 that are closed on that day. Openness comes from `Config.is_open`, which already covers closed weekdays (Sunday by default) and `closed_dates`. Since cron runs once a day, each loan is picked by one run only, unless the job is called again (Open questions 4).
- **`lendline/loans.py`** needs a read-only query for open loans by due date. It sits beside `open_for_member`. A new index on `due_on` is not needed for correctness.
- **`lendline/holds.py`** needs a read-only check that tells whether another member is waiting for a title. Holds in status `waiting` or `ready` are open holds (see `OPEN` in that module). Which of these counts is Open question 1.
- **`lendline/outbox.py`** is used as it is, through `send`. The message `kind` value is not set by the ticket (Open question 12).
- **`lendline/app.py`** gets one new route, registered in `routes()`. The handler stays thin: it checks the caller with `require_staff`, calls the business function and returns `{"sent": n}`. It does not call `audit.record`, which covers R16.
- **Transactions.** `App.handle` wraps each request in BEGIN and COMMIT, and rolls back on error. R18 follows from this, so the job must not commit or roll back on its own.
- **`lendline/config.py`** is read only (`is_open`, `closed_dates`). No change.
- **Catalogue.** The job does not call the catalogue, because messages never carry titles (R12). `catalogue.md` applies only if a later change needs titles. Then it must use `lookup_many`, once per work id.
- **Migrations.** None needed for this change.
- **Policies checked.** Applies: api.md rules 2 and 4 (R7, R15); audit.md rule 3 (R16); messages.md rules 1, 2, 3 (R6, R10, R11); privacy.md rules 2, 3, 4 (R6, R12, R17). Privacy rule 1 is met because the job is staff-only (R15) and reads loans as staff. Catalogue policy does not apply, as stated above. Architecture.md applies throughout.

## Out of scope

- Sending the messages. The mail service picks them up from the outbox.
- Setting up the daily cron entry that calls the job.
- Changing the loan period, the closed days, or the hold rules.
- A second reminder, unless Open question 3 asks for one.
- Member opt-outs and any other way to leave members out, unless Open question 5 asks for one.
- Other channels for reminders (post, text or email) beyond the outbox.
- Changes to the catalogue client.

## Open questions

Each question below is undecided in the ticket, the intent or the policies. Nothing here is assumed in a requirement above, except where the requirement cites the open question.

1. What is "waiting"? Does another member's hold on the title alone count, or only a copy already set aside for that member (intent, Rules and limits, bullet 6)? Note: the loan on the day is with this member, so a copy set aside for another member can only be a different copy of the same title. The intent does not say whether that counts. Also: are holds in status `ready` included, as well as `waiting`? (Requester does not know.)
2. Must the team write the exact wording, and what is it? Privacy.md rule 4 fixes the count form as "1 item" and "3 items" (see R6), but the rest of the sentence is not given. (Requester does not know whether the team may write it.)
3. Does a loan get a second reminder, for example on the day before it is due? (Requester does not know.)
4. If the job runs again for a loan already reminded, for example after a failure or a second run on the same day, does the member get another message? The architecture says a job "can be called again after a failure", so this is not a remote case. (Requester does not know.)
5. Are any members left out, for example members who have asked not to get reminders? (Requester does not know.)
6. Do loans borrowed too late to get their reminder in time get one, and do loans already open on the day this goes live get one? (Requester does not know.)
7. If the day a reminder should go out is a closed day, does it go out that day or the day before? The job runs every day, including closed days, per architecture.md, so this matters. (Requester does not know.)
8. If the job fails part-way, should nothing be queued, or should the messages already queued stay queued? R18 follows the platform default, which keeps nothing. The requester has not confirmed this. (Requester does not know.)
9. Why is this wanted, and what happens today without it? (Requester does not know.)
10. Who may start the job: only the daily scheduled run, or may a member of staff also start it by hand? R15 covers members only. (Requester does not know.)
11. Is there a cap on how many members or messages one run may queue, or is every due loan covered in one run? (Requester does not know.)
12. What `kind` value do these outbox rows get? The ticket does not say. Existing kinds include `hold_ready`. The mail service may need this value to choose a template.
13. Beyond the count (R6) and the date (R7), what must the message say, and may the team choose the words? Requirement R11 depends on this. (Requester does not know.)
14. Is "sent" in the ticket meant as "queued in the outbox"? This spec assumes so (R14), because the mail service sends later. Confirm.
