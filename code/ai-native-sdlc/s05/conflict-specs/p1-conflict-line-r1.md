# Spec: Remind members before loans are due

Status: draft

Ticket: "Remind members before loans are due". Accepted intent: `changes/cr04/intent.md`. Policies: `docs/policies/`.
Dates in examples are in 2026. 2026-10-05 is a Monday, so the loan period (21 days) gives Monday due dates.

## Requirements

### R1. Reminder two days before the due date
A loan gets its reminder two days before its due date, when the library is open on that due date.
Source: changes/cr04/intent.md, Rules and limits, bullet 1 ("exactly 2 days before the due date").
Example: given member 1 has a loan due Monday 2026-10-26 and the library is open that day, when the job runs on Saturday 2026-10-24, then member 1 is queued one message and the reply is `{"sent": 1}`; when the job runs on 2026-10-23, that loan queues nothing.

### R2. Closed due date moves the reminder to three days before
If the library is closed on the due date, the reminder goes out three days before the due date instead, and not two days before.
Source: changes/cr04/intent.md, Rules and limits, bullet 2 ("3 days before it instead").
Example: given the library is closed on Monday 2026-10-26 (a closed date) and member 1 has a loan due that day, when the job runs on Friday 2026-10-23, then the reply is `{"sent": 1}`; when the job runs on Saturday 2026-10-24, then the reply is `{"sent": 0}`.

### R3. Loans already out get reminders too
R1 and R2 apply to loans that were already out when the job started, as well as to loans borrowed later.
Source: changes/cr04/intent.md, Rules and limits, bullet 3.
Example: given member 2 borrowed a copy on 2026-10-05, before the job was ever run, so the loan is due 2026-10-26, when the job runs on 2026-10-24, then member 2 is queued one message.

### R4. No reminder for an overdue loan
The job sends no reminder for a loan whose due date has already passed.
Source: changes/cr04/intent.md, Out of scope, bullet 2 ("Reminders after a book is overdue").
Example: given member 2's loan is due 2026-10-20, when the job runs on 2026-10-22, then the reply is `{"sent": 0}`.

### R5. No reminder for a returned loan
A loan that has been returned is no longer on loan, so it gets no reminder.
Source: changes/cr04/intent.md, Who it affects ("members who have books on loan"). This is implied by the intent, not stated as a rule.
Example: given member 2's loan due 2026-10-26 was returned on 2026-10-23, when the job runs on 2026-10-24, then the reply is `{"sent": 0}`.

### R6. One message per member per due date
One message per member covers that member's loans that are due on the same day.
Source: changes/cr04/intent.md, Rules and limits, bullet 4 ("One message per member covers that member's items due that day").
Example: given member 3 has two loans due 2026-10-26 and one loan due 2026-10-27, when the job runs on 2026-10-24, then member 3 is queued one message covering two items; when the job runs on 2026-10-25, member 3 is queued one more message covering one item.

### R7. The message gives the item count and the due date
The message says how many items it covers, as "1 item" or "N items", and gives the due date as `YYYY-MM-DD`.
Source: changes/cr04/intent.md, Rules and limits, bullet 4; docs/policies/api.md rule 4 (dates are `YYYY-MM-DD`); docs/policies/privacy.md rule 4 (the "1 item" and "3 items" wording).
Example: given the two loans due 2026-10-26 of member 3 in R6, when the job runs on 2026-10-24, then member 3's message contains "2 items" and "2026-10-26".

### R8. "Someone is waiting" when another member waits for the same items
If another member, not the borrower, is waiting for any of the items in the message, the message also contains the words "someone is waiting".
Source: changes/cr04/intent.md, Rules and limits, bullet 5. What "the same items" and "waiting" mean is open; see Open questions 1 and 2.
Example: given member 4 has a loan due 2026-10-26 on a copy of title w1 and member 5 has a hold with status "waiting" on title w1, when the job runs on 2026-10-24, then member 4's message contains "someone is waiting". Given that member 4's only hold on w1 is their own, then member 4's message does not contain "someone is waiting".

### R9. The reply counts the messages queued
The job replies with `{"sent": <n>}`, where n is the number of messages that this run queued. If nothing is due, n is 0.
Source: changes/cr04/intent.md, What they want and Rules and limits, bullet 6.
Example: given member 1 and member 3 each have one loan due 2026-10-26, when staff call `POST /jobs/due-reminders` on 2026-10-24, then the reply body is `{"sent": 2}`; given no loans are due for reminder, the reply body is `{"sent": 0}`.

### R10. Messages are queued in the outbox
Each reminder is one row in the outbox for the borrowing member. The app sends nothing itself.
Source: changes/cr04/intent.md, Rules and limits, bullet 7, and Out of scope, bullet 1; docs/architecture.md (`outbox.py`: "nothing is sent from here").
Example: given member 1 has one loan due 2026-10-26, when the job runs on 2026-10-24, then the outbox has one new row with member 1's id and the reply is `{"sent": 1}`.

### R11. Only staff may run the job
A caller without a staff identity gets a 403 with code `forbidden`, and nothing is queued.
Source: docs/architecture.md ("called by cron ... with a staff identity"); docs/policies/api.md rule 2 (403 for the wrong caller) and rule 1 (errors through `errors.Problem`). Whether staff may also run it by hand is open; see Open question 7.
Example: given member 1 calls `POST /jobs/due-reminders` with their member identity while one message would be due, then the reply is 403 with error code `forbidden`, and the outbox gets no new row.

### R12. A run is all or nothing
If the job fails part-way, none of its messages are kept. The job can then be called again.
Source: docs/architecture.md ("Each request runs in one transaction. An error rolls the whole request back" and "A job can be called again after a failure").
Example: given two members are due for a reminder, when writing the second message raises an error during the run, then the reply is 500 with code `internal`, and the outbox has no rows from that run.

### R13. A message is at most 300 characters
Each reminder message is at most 300 characters long.
Source: docs/policies/messages.md rule 1.
Example: given member 3 from R6 with two items due, when the job runs on 2026-10-24, then the message body is shorter than 300 characters.

### R14. The message speaks to the member as "you"
The message addresses the member as "you" and does not contain the member's name.
Source: docs/policies/messages.md rule 3 ("Speak to the member as 'you'"). The rest of the wording is open; see Open question 9. The ban on the name comes from docs/policies/privacy.md rule 2, which is about the log, so it is stated here as a check on the message.
Example: given member 1's message from R1, then the body contains "you" and does not contain the member's name.

### R15. The job writes no audit entries
The job writes no `audit_log` row, neither for a run that queues messages nor for a refused caller.
Source: docs/policies/audit.md rule 3 ("Scheduled jobs don't write audit entries") and rule 4 ("A refused action writes nothing"). Whether a run by hand by staff counts as a scheduled job is open; see Open question 7.
Example: given a run that queues two messages, when the run finishes, then `audit_log` has no new rows.

### R16. The job's log has no personal data and no titles
Log lines written by the job carry member ids and counts only. They contain no name, email, card number, title, author, or work id next to a member id.
Source: docs/policies/privacy.md rule 2 (no name, email or card number in the application log) and rule 3 (no titles, authors or work ids next to a member id in the application or audit log).
Example: given member 1 is named "Asha Rao", has email "m1@example.org", and has a loan on work "w1" due for reminder, when the job runs, then no log line contains "Asha Rao", "m1@example.org" or "w1".

## Design notes

**Approach.** The job works out the reminders from the data at the time it runs. It needs no stored schedule for the rules as written (R1 to R6). This is why loans already out (R3) are covered without any backfill.

**Which loans are picked (R1 to R5).** For a run on day T, a loan is picked when either its due date is T+2 and the library is open on that date, or its due date is T+3 and the library is closed on that date. Returned loans and overdue loans never match, because their due date is not in that range or they have a `returned_at` value. "Open" and "closed" use the existing `Config.is_open` in `config.py`, so the closed weekdays and closed dates stay in one place.

**Grouping (R6, R7).** Picked loans are grouped by member and due date. Each group becomes one message. The count is the number of loans in the group, and the due date is the group's date.

**Waiting check (R8).** Holds are stored by work id (`holds.work_id`, status `waiting`), and loans by copy id. The loan's copy gives its work id through `copies.work_id`. The check looks for holds on that work id by a member other than the borrower. The existing `holds_by_work` index covers this lookup. The loan-to-hold match depends on Open questions 1 and 2.

**Modules that change.**
- A new business module holds the selection, grouping and message rule. It follows docs/architecture.md: it does not import `app` or `web`, and it takes the context as its first argument.
- `app.py`: one new route, `POST /jobs/due-reminders`, in `routes()`. The handler stays thin: it checks the caller with `require_staff` (R11), calls the module, and returns `{"sent": n}`. It does not call `audit.record` (R15). The reply is not a list, so the list shape in api.md rule 5 does not apply.

**Modules that are reused without change.**
- `outbox.py`: `send` writes the row. Its `created_at` uses `clock.stamp`, which is UTC with a `Z` (api.md rule 4).
- `clock.py`: "today" comes from `ctx.clock.today()`. No module reads the time directly, so the tests can set the date with `FixedClock`.
- `config.py`: `Config.is_open` and `ctx.config` as above.
- `db.py` and `web.py`: no change. The per-request transaction gives R12.

**Data.** The rules as written need no new table or column. The existing `loans`, `copies`, `holds` and `outbox` tables are enough. Open question 4 may change this: if a loan must never be reminded twice, the job needs a record of reminders already sent, which means a new numbered migration in `lendline/migrations/`. Open question 10 (opt-outs) would also need a new column in `members`.

**Catalogue.** The job does not call the catalogue, because the message carries counts, not titles. If Open question 11 is decided in favour of titles, the title lookup must follow docs/policies/catalogue.md: one `lookup_many` call with up to 50 ids, each work id looked up once per request, and no failure of the request when the catalogue is down.

**Logging (R16).** The job logs only counts and member ids.

**Policy check.** Every policy in `docs/policies/` was checked against this change:
- api.md: rule 1 (errors via `errors.Problem`) and rule 2 (403) apply, see R11. Rule 3 (money) does not apply. Rule 4 (dates and times) applies, see R7 and the outbox note above. Rule 5 (lists) does not apply to the reply.
- catalogue.md: does not apply, unless Open question 11 adds titles.
- messages.md: rule 1 applies, see R13. Rule 2 conflicts with privacy.md rule 4, see Open question 11. Rule 3 applies, see R14.
- privacy.md: rule 1 (reading a member's loans) does not apply, because the job exposes nothing through the API and the mail service reads the outbox. Rules 2 and 3 apply, see R16. Rule 4 applies, see R7 and Open question 11.
- audit.md: rule 1 and rule 2 apply only to staff changes to a member's loans, holds, fines or account. The job makes no such change. Rules 3 and 4 apply, see R15.

**Consistency checks.**
- The intent and privacy.md rule 4 agree that the message gives counts and no titles. messages.md rule 2 says the message gives a title. This is Open question 11.
- The intent says "whoever calls the job", and docs/architecture.md says the job is called by cron with a staff identity. R11 follows the architecture. Open question 7 covers the difference.
- docs/architecture.md says the job runs once a day at 07:00 UTC. A daily run on day T covers the T+2 and T+3 reminders, so the daily schedule does not conflict with the rules.

## Out of scope

- Sending the messages. The job only queues them in the outbox; the mail service sends them (intent, Out of scope, bullet 1).
- Reminders after a book is overdue (intent, Out of scope, bullet 2). What else happens to overdue loans is Open question 5.
- Changes to borrowing, holds, fines or the loan period.
- Changing the message wording beyond what R6 to R8 and R13 to R14 require, until Open question 9 is answered.
- Any change to the catalogue or its client.
- Any other file: this change touches only the code and tests named in the design notes.

## Open questions

1. **Same items (intent Q1).** Does "the same items" mean the same copy, or any copy of the same title? The data supports both: loans reference a copy, and waiting holds reference a title. R8's example assumes the title level. Owner: product owner (named only as the one who accepted the intent).

2. **Ready holds (intent Q2).** Does a hold with status `ready` (the book is on the hold shelf) count as "waiting" for R8? R8's example uses only status `waiting`. Owner: product owner.

3. **Number of reminders per loan (intent Q3).** R1 says "a reminder", so this spec gives each loan one reminder. The intent still lists the question as unknown. Owner: product owner.

4. **Repeated or partial runs (intent Q4).** R12 covers a run that fails. It does not cover a run that succeeded and is then called again, which would queue the same reminders again, because nothing records what was sent. docs/architecture.md says a job "can be called again after a failure", so re-runs are expected. Owner: product owner, with the platform lead (docs/policies/api.md owner) if a new table is needed.

5. **Overdue loans (intent Q5).** R4 sends nothing for an overdue loan, because reminders after the due date are out of scope. Whether anything else should happen to them is not decided. Owner: product owner.

6. **Reminder day is a closed day (intent Q6).** Example: a loan due Tuesday 2026-10-27 has its reminder on Sunday 2026-10-25, which the library is closed on (config `closed_weekdays`). The intent says "exactly 2 days before", so the spec sends nothing that day. Should it be sent earlier, later, or not at all? Owner: product owner.

7. **Who runs the job (intent Q7).** docs/architecture.md says cron runs the job once a day at 07:00 UTC. The intent says "whoever calls the job". Can staff also run it by hand? If so, does audit.md rule 3 still apply, given that a hand run is not a scheduled job? R11 and R15 depend on the answer. Owner: product owner for who runs it; head of lending (docs/policies/audit.md) for the audit question.

8. **Missed daily run (intent Q8).** If the daily run does not happen on the reminder day, those reminders are never sent, because the rule says "exactly 2 days before". Should the next run catch up? Owner: product owner.

9. **Message wording (intent Q9).** The intent fixes the count, the due date, and "someone is waiting". Nothing else is fixed. The spec uses "1 item" and "N items" from privacy.md rule 4 and requires only "you" (R14). Any other wording is open. Owner: member services lead (docs/policies/messages.md owner), with the product owner.

10. **Members who opt out (intent Q10).** No policy or field covers opt-outs. The members table (`lendline/migrations/001_init.sql`) has no contact preference. If some members must not be reminded, the data source and the rule are both open. Owner: product owner, with the data protection lead.

11. **Title in the message: policies disagree.** Two policies disagree about whether the message names the item, and the intent does not settle it. The spec follows the intent, which gives counts and no title. The two rules:
    - docs/policies/messages.md rule 2, owner **member services lead**: "A message about an item gives its title, so that the member knows which one to look for."
    - docs/policies/privacy.md rule 4, owner **data protection lead**: "Messages in the outbox go out by post, text and email, where others may see them. They never contain a title or an author. Say '1 item' or '3 items' instead."

    If the title is required, R7 changes, and the catalogue policy applies (see Design notes). The two owners need to decide this together.

12. **Outbox `kind`.** The outbox row needs a `kind`, which is `NOT NULL`. The intent does not name a value. The existing message kind is `hold_ready`. The mail service may route messages by kind. No owner for the mail service is named in the docs.

13. **HTTP status of the reply.** The intent gives the reply body only. The app's default for a plain result is 200 (`app.py`). Whether the reply should be 200 or 201 is not stated. Owner: platform lead.

14. **Which day is "today".** The clock gives the UTC date, and the cron runs at 07:00 UTC. The intent does not say whether the library's own time zone or calendar decides the "2 days" and "closed" dates. Owner: product owner.

15. **Two due dates on one reminder day.** R6 gives one message per member per due date. A member can have loans due on two dates whose reminder days fall on the same day (for example, when the first due date is closed). The rule as written then gives two messages that day. The intent does not say whether that is intended. Owner: product owner.
