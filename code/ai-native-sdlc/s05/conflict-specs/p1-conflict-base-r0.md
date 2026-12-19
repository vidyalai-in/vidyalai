# Spec: Remind members before loans are due

Status: draft

Sources: ticket "Remind members before loans are due"; `changes/cr04/intent.md` (accepted by the product owner);
`docs/policies/*.md`; `docs/architecture.md`. Dates below are examples only. In the example data, 2027-01-03 is a
Sunday, which the default config treats as a closed day, and 2027-01-06 is a Wednesday.

## Requirements

### R1. Reminder two days before an open due date
When a loan is due on a day the library is open, its first reminder goes out 2 days before the due date.
Source: Intent, Rules and limits, bullet 1.
Example: given loan 41 of member 7 is due 2027-01-06 (library open), when the job runs on 2027-01-04, then one message for member 7 is queued; and when the job runs on 2027-01-03, no message for loan 41 is queued.

### R2. Reminder three days before a closed due date
When a loan is due on a day the library is closed, its first reminder goes out 3 days before the due date, including for a loan due on a closed day.
Source: Intent, Rules and limits, bullets 2 and 3 (the same rule, stated twice).
Example: given loan 42 of member 7 is due 2027-01-03 (a Sunday, library closed), when the job runs on 2026-12-31, then one message for member 7 is queued; and when the job runs on 2027-01-01, no message for loan 42 is queued.

### R3. One message per member per due day
A member gets one message for each due day, covering all of their open loans due that day.
Source: Intent, Rules and limits, bullet 4.
Example: given member 7 has loans 41 and 43 due 2027-01-06 and loan 44 due 2027-01-08, when the job runs on 2027-01-04, then exactly one message is queued for member 7, and it counts 2 items, not 3.

### R4. Item count and due date in the message
The message says how many items are due that day, as "N items", and gives the due date as `YYYY-MM-DD`.
Source: Intent, Rules and limits, bullet 5; Privacy policy rule 4 for the form "N items".
Example: given member 7 has 3 loans due 2027-01-06, when the job runs on 2027-01-04, then the message body contains "3 items" and "2027-01-06".

### R5. Singular wording for one item
When exactly one item is due, the message says "1 item", not "1 items".
Source: Privacy policy rule 4 (says "1 item" or "3 items"). This settles the singular in Intent, Open questions.
Example: given member 9 has 1 loan due 2027-01-06, when the job runs on 2027-01-04, then the message body contains "1 item" and does not contain "1 items".

### R6. "Someone is waiting"
If another member is waiting for any item due that day, the message also says "someone is waiting". If no other member is waiting, it does not say so.
Source: Intent, Rules and limits, bullet 6. Which holds count is undecided; see Open questions 1.
Example: given loan 41 of member 7 is due 2027-01-06 and no other member has a hold on its title or its copy, when the job runs on 2027-01-04, then the message body does not contain "someone is waiting".

### R7. Reply with the number of messages queued
The job replies 200 with `{"sent": N}`, where N is the number of messages it queued in this run, and 0 if it queued none.
Source: Ticket, Interface; Intent, What they want, bullet 3 and Rules and limits, bullet 7.
Example: given member 7 and member 9 each have one loan due 2027-01-06, when a staff caller POSTs `/jobs/due-reminders` on 2027-01-04, then the reply is status 200 with body `{"sent": 2}`.

### R8. Job address
The job is available at `POST /jobs/due-reminders`.
Source: Ticket, Interface; Intent, What they want, bullet 2.
Example: given a staff caller and member 7 with a loan due 2027-01-06, when the caller POSTs `/jobs/due-reminders` on 2027-01-04, then the reply status is not 404.

### R9. Messages go to the outbox, and nothing is sent from this job
Each message is queued as a new row in the outbox for the member. The job does not send mail itself.
Source: Intent, What they want, bullet 4 and Out of scope; Architecture, `outbox.py` row.
Example: given member 7 has 3 loans due 2027-01-06, when the job runs on 2027-01-04, then the outbox gains one row with member_id 7 whose body contains "3 items", and the job makes no call to a mail service.

### R10. Staff only
Only a caller with a staff identity may run the job. A member caller, or a caller with no identity, gets 403, and nothing is queued.
Source: API policy rule 2 (403 for the wrong caller); Architecture (scheduled work runs with a staff identity); `auth.py` `require_staff`.
Example: given member 7 has a loan due 2027-01-06, when member 7 (member identity, not staff) POSTs `/jobs/due-reminders` on 2027-01-04, then the reply is 403 with error code "forbidden" and the outbox gains no rows.

### R11. No audit entry
The job writes no audit log entry.
Source: Audit policy rule 3 (scheduled jobs don't write audit entries); rule 4 for the refused call in R10. For a staff run by hand, see Open questions 10.
Example: given the run in R7 queues 2 messages, when the job finishes, then the audit log has no new rows.

### R12. No title or author in a message
No message contains the title or the author of any item.
Source: Privacy policy rule 4 (messages in the outbox never contain a title or an author). Conflicts with Messages policy rule 2; see Open questions 3.
Example: given loan 41 of member 7 is for work "w1" titled "Title of w1" by "Author of w1", when the job runs on 2027-01-04, then the message body contains neither "Title of w1" nor "Author of w1".

### R13. Message length
A message is at most 300 characters.
Source: Messages policy rule 1.
Example: given member 7 has 3 loans due 2027-01-06, when the job runs on 2027-01-04, then the message body is at most 300 characters long.

### R14. Address the member as "you"
The message speaks to the member as "you" and does not use the member's name.
Source: Messages policy rule 3.
Example: given member 7 (named "Asha Rao") has 3 loans due 2027-01-06, when the job runs on 2027-01-04, then the message body contains the word "you" and does not contain "Asha Rao".

### R15. Log lines carry no personal or loan details
Any application log line the job writes holds counts or member ids only: never a name, email or card number, and never a title or work id next to a member id.
Source: Privacy policy rules 2 and 3.
Example: given members 7 and 9 each have a loan due 2027-01-06 for work "w1", when the job runs on 2027-01-04, then the application log contains neither member 7's name, email nor card number, nor "w1".

## Design notes

- **New module `lendline/reminders.py`.** It holds the reminder rules: which due dates are reminded today, grouping by member and due date, the "someone is waiting" check, and the queueing. It reads loans, holds and config, and writes outbox rows through `outbox.send`. It does not import `app` or `web`. The rules did not fit in `loans.py`, which would then depend on holds and the outbox. Add a row for it in `docs/architecture.md`.
- **`lendline/app.py`: one route, a thin handler.** The handler calls `caller(request)` and `require_staff`, calls one function in `reminders.py`, and returns `{"sent": n}`. A `dict` return becomes a 200 response, as in the other handlers.
- **Which due dates are reminded today.** Only two due dates can have a reminder today. If the library is open on today + 2 days, that date is due today's reminder. If it is closed, today + 3 days is due today's reminder. Calculate this from `config.is_open`, so the closed days stay in `config.py` (Sunday by default, plus `closed_dates`).
- **Due date source.** Read `due_on` as stored in `loans`. Do not recalculate it from `borrowed_at` and `loan_days`, so that a loan keeps its own due date if the loan rules change.
- **Open loans only.** Select loans with `returned_at IS NULL`. A loan returned before its reminder day is not reminded (see Open questions 13).
- **Grouping.** One message per member per due date. The count is the number of that member's open loans due on that date.
- **"Today".** Use `ctx.clock.today()`, the only place that reads the time. This is the UTC date. Cron runs at 07:00 UTC, so the run date is the UTC date (see Open questions 14).
- **Waiting check.** Read-only query on `holds`. A `waiting` hold is on a title (`work_id`). A `ready` hold is on a copy that is on the shelf (`copy_id`). See Open questions 1 for which of these counts.
- **Outbox.** `outbox.send(ctx, member_id, kind, body)`. The existing table has all the fields needed, so no schema change is needed for the base rules. The `kind` name is not yet fixed; `hold_ready` is the existing example. The body is built from a fixed template that contains only the count, the due date, optional "someone is waiting", and "you".
- **Catalogue.** The job makes no catalogue call. It never needs a title, and R12 forbids sending one.
- **Transaction.** `App.handle` runs each request in one `BEGIN`/`COMMIT`. If the run fails, the whole run is rolled back and nothing is queued. This is the architecture's default for partial failure (see Open questions 9).
- **Re-runs.** The architecture says a job can be called again after a failure. As written, a second run on the same day would queue the same messages again. Preventing that needs a record of reminders already sent, which means a new migration. That is not designed here (see Open questions 5).
- **Indexes.** `loans` has an index on `(member_id, returned_at)` only. Selecting by `due_on` scans open loans. That is probably fine for a small library. Add an index in a new migration only if volume requires it.
- **Opt-out.** The `members` table has no field for opting out of reminders. Open question 6 would need a schema change.
- **Policies checked that do not add requirements here.** `catalogue.md`: the job makes no lookup. `api.md` rules 1, 3 and 5: no new error body and no money or list field (the only error is the existing 403). `privacy.md` rule 1: the job returns no loan data. `audit.md` rules 1 and 2: the job changes no loan, hold, fine or account.
- **Tests.** Build the examples as tests on the existing `Library` helper in `tests/conftest.py`, with `FixedClock` set to the run date. Use `lib.clock.advance` or a fresh `Library(start=...)` for each run date.

## Out of scope

- Sending the messages. The mail service picks them up from the outbox.
- Any reminder other than the one described here, such as a second reminder or a reminder for overdue loans (see Open questions 4).
- Changing how loans, holds or fines work, including the existing hold-ready message.
- Any change to the cron schedule, which is set outside this change.
- Reminders by channels other than the outbox.
- Staff tools or a screen for running the job.

## Open questions

1. **"Someone is waiting": which holds count?** The intent leaves this open, and the two readings differ.
   - *Title reading:* any hold in status `waiting` on the title of an item due that day.
   - *Copy reading:* a copy set aside for another member. A copy is set aside only when it is returned (`holds.shelve` runs from `give_back`), and returning it closes the loan. So for an open loan this reading never applies, and the phrase would never appear.
   - The requester or product owner must choose. Once chosen, add a positive example to R6.
2. **Wording beyond the required parts.** "1 item" is settled by the privacy policy (R5). Still open: the rest of the sentence. The intent asks whether the team may write it. This spec requires only the count, the due date, optional "someone is waiting" and "you".
3. **Titles in messages: policies conflict.** Messages policy rule 2 says a message about an item gives its title. Privacy policy rule 4 says messages never contain a title or an author. This spec follows privacy (R12), which is the stricter rule and matches the intent's "3 items" wording. The member services lead and the data protection lead must confirm.
4. **Second reminder.** Does a loan get another reminder, for example on the day before the due date? The rules say "first reminder" and do not say whether another follows.
5. **Re-run on the same day.** If the job runs again for a loan already reminded, after a failure or a second run on the same day, does the member get another message? The architecture allows re-runs, so this must be decided before the job goes live.
6. **Members who opt out.** Should any members be left out, for example those who asked not to get reminders? Nothing in the data records this today.
7. **Loans already open at go-live, and loans borrowed too late.** Do they get a reminder? With the exact-day rule in R1 and R2, a loan whose reminder day has already passed would never be queued unless this is decided.
8. **Reminder day is a closed day.** If the day a reminder should go out is a closed day, does it go out that day or the day before?
9. **Partial failure.** If the job fails part way, should nothing be queued, or should the messages already queued stay? The architecture rolls back the whole request on an error, which gives "nothing queued". Confirm that this is what is wanted.
10. **Who may start the job.** Only the daily scheduled run, or may a member of staff also start it by hand? If staff may run it by hand, is that run a "scheduled job" for audit rule 3 (R11)?
11. **Cap.** Is there a limit on how many members or messages one run may queue, or is every due loan covered in one run?
12. **Why this is wanted.** What happens today without the reminder? (Requester does not know.)
13. **Loan returned before its reminder day.** This spec assumes no reminder is sent, because only open loans are reminded. Confirm.
14. **Which day is "today".** This code uses the UTC date. Confirm that the library's day is the UTC date, or give the library's time zone.
