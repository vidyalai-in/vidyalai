# Spec: Remind members before loans are due

Status: draft

Source ticket: "Remind members before loans are due" (`POST /jobs/due-reminders` returns `{"sent": <number of messages>}`; messages go to the outbox).
Source intent: `changes/cr04/intent.md`, accepted by the product owner. Line numbers below refer to that file.

## Requirements

### R1. Job endpoint and response
`POST /jobs/due-reminders` runs the reminder job once and returns `{"sent": n}`, where `n` is the number of messages the run queued in the outbox.
Source: ticket (interface); intent.md "What they want" (lines 24-25) and "Rules and limits" (line 40).
Example: given three members who each have one open loan due 2026-10-26 and no other reminders due, when `POST /jobs/due-reminders` runs on 2026-10-24, then the response is `{"sent": 3}` and the outbox gains exactly three rows.

### R2. Reminder two days before the due date
A loan gets its reminder on the run whose date is exactly 2 days before the loan's due date, unless R3 applies.
Source: intent.md "Rules and limits" line 34.
Example: given an open loan due 2026-10-26 (a Monday) for member 7, when the job runs on 2026-10-24, then one message is queued for member 7; when the job runs on 2026-10-23 or on 2026-10-25, no message is queued for that loan.

### R3. Closed due date moves the reminder to three days before
If the library is closed on a loan's due date, the loan gets its reminder 3 days before the due date instead of 2 days before.
Source: intent.md "Rules and limits" line 35. Closed days: `lendline/config.py` (`closed_weekdays`, `closed_dates`, `is_open`); the library is closed on Sundays today (intent.md line 56).
Example: given an open loan due 2026-10-25 (a Sunday, closed) for member 7, when the job runs on 2026-10-22 (a Thursday), then one message is queued for member 7; when the job runs on 2026-10-23 (two days before), no message is queued for that loan.

### R4. Loans already out, and new loans
R2 and R3 apply to every loan that is out (not yet returned) when the job runs, whether it was borrowed before or after the job was first deployed. A returned loan gets no reminder.
Source: intent.md "Who it affects" line 15 and "Rules and limits" line 36.
Example: given a loan for member 7 borrowed on 2026-10-03 (due 2026-10-24, not returned), when the job runs on 2026-10-22, then one message is queued for member 7. Given a loan due 2026-10-24 that was returned on 2026-10-21, when the job runs on 2026-10-22, then no message is queued for that loan.

### R5. One message per member for the items due that day
One message per member covers that member's open loans due on the same day. A member with two loans due 2026-10-26 gets one message, not two.
Source: intent.md "Rules and limits" lines 37-38 (see also Open question 12 for a member with loans due on two dates in one run).
Example: given member 7 has two open loans due 2026-10-26 and nothing else, when the job runs on 2026-10-24, then exactly one message is queued for member 7.

### R6. The message gives the item count and the due date
The message states how many items the member has due that day, written as "1 item" or "N items", and the due date written as `YYYY-MM-DD`.
Source: intent.md "What they want" line 28 and "Rules and limits" line 38; messages.md rule 2; privacy.md rule 4 ("Say '1 item' or '3 items' instead"); api.md rule 4 (dates are `YYYY-MM-DD`).
Example: given member 7 has two open loans due 2026-10-26, when the job runs on 2026-10-24, then the queued message body contains "2 items" and "2026-10-26". Given member 7 has one open loan due 2026-10-26, the body contains "1 item".

### R7. "Someone is waiting"
When a member other than the borrower has a hold waiting for any of the same items, the message includes the words "someone is waiting". The waiting member is not named.
Source: intent.md "What they want" lines 29-30, "Rules and limits" line 39, "Who it affects" lines 16-17. "Same items" and "waiting" are not yet defined (Open questions 1 and 2).
Example: given member 7 has an open loan due 2026-10-26 on a copy of work `w1`, and member 9 has a hold with status `waiting` on work `w1`, when the job runs on 2026-10-24, then member 7's message contains "someone is waiting" and does not contain the name or id of member 9. Given member 7's only hold on `w1` is their own, then member 7's message does not contain "someone is waiting".

### R8. Only staff may call the job
A caller without a staff identity gets 403 and the job queues nothing. This includes a request with no sign-in.
Source: architecture.md line 19 (the job is called by cron "with a staff identity"); api.md rule 2 (403 for the wrong caller) and rule 1 (error body built with `errors.Problem`); audit.md rule 4 (a refused action writes nothing). Whether staff may also run it by hand is Open question 7.
Example: given member 7 calls `POST /jobs/due-reminders` with a member identity and member 7 has a loan due 2026-10-26, when the job is called on 2026-10-24, then the reply is 403 with the standard error body and the outbox and audit log gain no rows.

### R9. Messages go to the outbox and nothing is sent
The job writes its messages only as rows in the outbox. It writes no other table, and it does not call a mail service.
Source: intent.md "Who it affects" line 19, "Rules and limits" line 41, "Out of scope" line 45; architecture.md line 12.
Example: given one member due a reminder, when the job runs, then the outbox has one new row for that member with a body and `created_at`, and the rows of `loans`, `holds`, `copies`, `fines` and `audit_log` are unchanged.

### R10. Message length and voice
Each reminder message is at most 300 characters and speaks to the member as "you".
Source: messages.md rules 1 and 3.
Example: given member 7 with 3 items due 2026-10-26 and "someone is waiting" applying, when the job runs on 2026-10-24, then the body is at most 300 characters long and addresses the member as "you" (for example, it does not say "the member" or "Dear member").

### R11. No titles, authors or work ids in messages
A reminder message never contains a title, an author or a work id.
Source: privacy.md rule 4 (messages go out by post, text and email, where others may see them).
Example: given member 7 borrowed a copy of work `w1` (title "Dune") that is due 2026-10-26, when the job runs on 2026-10-24, then the body contains neither "Dune" nor "w1".

### R12. No member data or titles in logs
The job never writes a member's name, email or card number to the application log. It never writes a title, author or work id next to a member id in the application log or the audit log. Member ids alone are allowed.
Source: privacy.md rules 2 and 3.
Example: given member 7 (name "Asha Rao", card "C00007") has a loan of work `w1` due 2026-10-26, when the job runs on 2026-10-24, then the application log contains no "Asha Rao", no "C00007", no email address, and no "w1" on the same line as member 7.

### R13. The job writes no audit entries
A run of the job writes no entries to the audit log, whether or not it queues messages.
Source: audit.md rule 3 ("Scheduled jobs don't write audit entries"); rule 4 (a refused call writes nothing, see R8).
Example: given the job queues three messages on 2026-10-24, when the run finishes, then `audit_log` has no new rows.

### R14. A failed run queues nothing
If the job fails part way, none of the messages from that run are kept, and the caller gets the standard 500 error with code `internal`. The job may then be called again.
Source: architecture.md lines 20-22 ("A job can be called again after a failure"; "Each request runs in one transaction. An error rolls the whole request back."); app.py turns unexpected errors into a 500 with code `internal`.
Example: given three members due a reminder on 2026-10-24 and the outbox insert for the second member fails, when the job is called, then the reply is 500 with code `internal`, and the outbox has no rows from that run.

## Design notes

**Where the change goes (architecture.md).**
- A new business module (name to be chosen, for example `reminders.py`) holds the rules in R2-R7, R10 and R11. It reads loans, copies, holds and config, and it queues messages through `outbox.send`. It does not import `app` or `web`.
- `app.py` gets one thin route for `POST /jobs/due-reminders`. It checks the caller (R8), calls the business function, and returns `{"sent": n}` with the default 200 response. No new error codes are needed; the job has no ids, request body or library refusal, so api.md's 400, 404 and 409 do not arise.
- `outbox.py` is reused unchanged. The `kind` for these rows is a new value, not one of the existing ones (`hold_ready` is the only one in use). Its name is not decided.
- The job makes no change to loans, holds, copies, fines or members, so no audit entry is written (R13).

**Data that already exists.**
- `loans`: `member_id`, `copy_id`, `due_on` (text `YYYY-MM-DD`), `returned_at` (NULL while out). Out loans are the ones with `returned_at IS NULL`.
- `copies`: `work_id`. A loan does not store its work id, so matching by title needs a join from `loans.copy_id` to `copies.work_id`.
- `holds`: `member_id`, `work_id`, `status` (`waiting`, `ready`, `collected`, `cancelled`, `expired`) and `copy_id`. A hold gets a `copy_id` only when it becomes `ready` (see `holds.shelve`). So a `waiting` hold can only be matched by title, not by copy. This is why Open questions 1 and 2 are linked.
- `config.py`: `is_open(day)` already applies `closed_weekdays` (Sunday) and `closed_dates`. Use it for R3.
- `clock.py`: the job takes "today" from `ctx.clock` only (architecture.md line 9). Times are UTC, and due dates are plain dates, so there is no time-zone conversion.

**Date rules.** Compare `due_on` with `clock.today()` plus or minus days, using `date` values. The reminder day for a loan is `due - 2` days, or `due - 3` days if `is_open(due)` is false. An overdue loan (due date already past) can never match, because its reminder day is earlier than its due date. So the job does not need a separate overdue rule; Open question 5 only matters if a catch-up is added (Open question 8).

**Transaction.** `App.handle` already runs each request in one transaction and rolls it back on error (app.py lines 40-50). The job must not commit or open its own transaction. That gives R14 for free.

**Duplicates.** Nothing in the schema records that a reminder was sent. `loans` has no reminder column. A "once per loan" rule (Open question 4) would need a new migration in `lendline/migrations/` and a decision on how it interacts with R14. Until that is decided, a second successful run on the same day would queue the messages again.

**Logging.** Log at most the run date and the count of messages. Do not log names, emails, card numbers, work ids or titles (R12).

**Policy coverage.** Every policy in `docs/policies/` was checked:
- `messages.md` rules 1 and 3: R10. Rule 2: R6.
- `api.md` rule 1 (error body via `errors.Problem`): R8. Rule 2 (403): R8. Rule 4 (dates): R6. Rule 3 (money) and rule 5 (lists): not applicable, the job has no money and returns no list.
- `audit.md` rule 3: R13. Rule 4: R8. Rule 1 (staff changes to a member's loans, holds, fines or account): not triggered, because the job changes none of them. Rule 2: not applicable. See Open question 11.
- `catalogue.md`: not triggered. The message needs no title, so the job makes no catalogue call. If anyone adds one, rules 1-3 apply.
- `privacy.md` rule 1: R8 (only staff may use the job; it reads every member's loans). Rule 2 and 3: R12. Rule 4: R6 and R11.
- `architecture.md`: the ones above, plus the clock and transaction rules in this section.

**Policy check.** No two policies disagree about this change on their face. The one place they could is listed in Open question 11. The intent does not conflict with any policy. The rules in the intent and the rules in the policies were compared one by one, and all of them can hold together.

## Out of scope

- Sending the messages. The job queues them; the mail service sends them (intent.md line 45).
- Reminders after a book is overdue (intent.md line 46). Only the reminder days in R2 and R3 are in scope.
- Wording of the message beyond the count, the date and "someone is waiting" (Open question 9).
- Changing the catalogue, the loan rules (`loan_days`, limits) or the fine rules.
- A web page, a member-facing setting or any way for members to stop reminders (see Open question 10).

## Open questions

These are things the ticket, the intent and the policies do not decide. None of them is built into a requirement above.

Intent questions (all "not known yet" in intent.md; owner: the product owner, who accepted the intent):
1. **Same items** (intent.md line 50): does "the same items" mean the same copy of a book, or any copy of the same title? R7's example assumes the title reading. A `waiting` hold has no copy, so the copy reading would only find `ready` holds (see Design notes, Data).
2. **Ready holds** (intent.md line 51): does a hold that is already `ready` on the shelf count as "waiting" for R7? The `ready` status is the one the copy reading can see.
3. **Reminders per loan** (intent.md line 52): does each loan get one reminder, or several? R2 and R3 say one reminder day per loan; confirm.
4. **Repeat runs** (intent.md lines 53-54): if the job runs twice on the same day, or stops halfway, should a member still get only one reminder per loan? Needs a stored marker (see Design notes, Duplicates).
5. **Overdue loans** (intent.md line 55): what should happen to loans already overdue? The R2 and R3 rules never match them. Confirm that nothing should be sent.
6. **Closed reminder day** (intent.md lines 56-57): R3 moves the reminder only when the due date is closed. Nothing says what to do when the reminder day itself is closed, for example a loan due Tuesday 2026-10-27 whose reminder day is Sunday 2026-10-25. Also: if the 3-days-before day is closed too, what then?
7. **Who runs the job** (intent.md line 58): the 07:00 UTC cron run in architecture.md, staff by hand, or both? R8 assumes a staff identity, as architecture.md states, but it does not say whether a staff member may trigger it by hand.
8. **Missed runs** (intent.md lines 59): if a daily run is missed, should the next run send the reminders that were missed? As written, R2 and R3 send nothing late.
9. **Wording** (intent.md lines 60-61): what exact message wording beyond the count, the date and "someone is waiting"? The existing `hold_ready` message (holds.py) is one example of the house style, but it is not a decision.
10. **Opt-outs** (intent.md lines 62-63): are there members who should never get a reminder, for example members who have asked not to be contacted? No policy answers this.

Questions the intent does not ask:
11. **Audit rules 1 and 3 when staff run the job** (owner: head of lending for `audit.md`; the product owner decides whether staff may run the job, Open question 7). Quoted:
    - audit.md rule 1: "Every change that a member of staff makes to a member's loans, holds, fines or account writes one audit entry with `audit.record`, in the same transaction as the change."
    - audit.md rule 3: "Scheduled jobs don't write audit entries."
    On their face they do not conflict, because this job changes none of those things, and R13 follows rule 3. But if a staff member runs the job by hand, it is not clear whether that run is a "change a member of staff makes" or a "scheduled job". The answer decides whether R13 holds for manual runs. This needs the head of lending to confirm.
12. **Two due dates in one run** (intent.md line 27 "One message per member" and line 28 "the due date as `YYYY-MM-DD`"; owner: the product owner). A member can have loans due on two dates whose reminders fall on the same run day. For example, a loan due Sunday 2026-10-25 (closed, reminder 2026-10-22) and a loan due Saturday 2026-10-24 (reminder 2026-10-22). The intent says "one message per member", but each message gives a single due date. Choose one: one message for the member with two dates, or one message per due date.
