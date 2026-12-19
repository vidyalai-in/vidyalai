# Spec: Remind members before loans are due

Status: draft

Ticket: "Remind members before loans are due". Interface: `POST /jobs/due-reminders` returns `{"sent": <number of messages>}`. Messages go to the outbox.
Background: `changes/cr04/intent.md` (accepted by the product owner). Dates in examples are 2026 dates; 2026-10-05 is a Monday, and the library is closed on Sundays (`lendline/config.py`, `closed_weekdays = (6,)`).

## Requirements

### R1. Response shape
`POST /jobs/due-reminders` answers with a body of `{"sent": n}`, where n is the number of messages that this run put in the outbox (0 when there are none).
Source: ticket, Interface; intent, What they want, bullets 2 and 3; intent, Rules and limits, last bullet.
Example: given no open loan is due on 2026-10-22 or 2026-10-25, when a staff caller runs the job on 2026-10-20, then the answer is 200 with the body `{"sent": 0}`.

### R2. Only staff may run the job
Only a staff caller may run the job. Any other caller, including a signed-in member, gets 403 with the standard error body, and nothing is queued.
Source: docs/architecture.md, "Scheduled work"; docs/policies/api.md, rules 1 and 2.
Example: given member 1 is signed in (header `x-member-id: 1`), when member 1 calls `POST /jobs/due-reminders`, then the answer is 403 with error code `forbidden`, and the outbox gets no new rows.

### R3. Reminder two days before the due date
A loan that is not yet returned, whose due date is an open day, gets its reminder on the day exactly 2 days before its due date.
Source: intent, Rules and limits, bullet 1.
Example: given member 1 has loan 101, not returned, due Thursday 2026-10-22 (open), when the job runs on Tuesday 2026-10-20, then one message is queued for member 1; when the job runs on 2026-10-21, loan 101 is not counted.

### R4. Closed due date: reminder three days before
When the due date of a loan is a day the library is closed, the reminder goes out 3 days before the due date instead of 2.
Source: intent, Rules and limits, bullet 2; lendline/config.py, `is_open`.
Example: given member 2 has loan 102, not returned, due Sunday 2026-10-25 (closed), when the job runs on Friday 2026-10-23, then nothing is queued for loan 102; when the job runs on Thursday 2026-10-22, then one message is queued for member 2.

### R5. Loans already out are included
Loans that were already out before the job first ran are reminded in the same way as loans borrowed later.
Source: intent, Rules and limits, bullet 4.
Example: given member 1 borrowed loan 103 on 2026-10-01 (due 2026-10-22, open), before the job existed, when the job runs on 2026-10-20, then one message is queued for member 1.

### R6. Only loans that are still out
A loan that has been returned is never reminded.
Source: intent, Who it affects, first bullet ("members who have books on loan").
Example: given member 1's loan 101 was due 2026-10-22 and was returned on 2026-10-10, when the job runs on 2026-10-20, then no message is queued for loan 101 and the answer is `{"sent": 0}`.

### R7. One message per member per due date
All of a member's loans that are still out and due on the same date are covered by one message to that member.
Source: intent, Rules and limits, bullet 3; intent, What they want, bullet 4.
Example: given member 1 has loans 101 and 104, both not returned and both due 2026-10-22, when the job runs on 2026-10-20, then exactly one message is queued for member 1.

### R8. Message says how many items
The message says how many items it covers, written as "1 item" for one and "N items" for more than one.
Source: intent, Rules and limits, bullet 3; docs/policies/messages.md, rule 2; docs/policies/privacy.md, rule 4 (examples "1 item", "3 items").
Example: given member 1 has loans 101 and 104 due 2026-10-22, when the job runs on 2026-10-20, then the message body contains "2 items"; given member 2 has only loan 102 due that day, the body contains "1 item" and does not contain "1 items".

### R9. Message gives the due date
The message gives the due date in the form `YYYY-MM-DD`.
Source: intent, What they want, bullet 4; docs/policies/api.md, rule 4.
Example: given member 1 has loans 101 and 104 due 2026-10-22, when the job runs on 2026-10-20, then the message body contains "2026-10-22".

### R10. Message speaks to the member as "you", and is short
The message speaks to the member as "you" and is at most 300 characters long.
Source: docs/policies/messages.md, rules 1 and 3.
Example: given the message from R7's example, when it is read, then the body contains the word "you" and its length is 300 characters or fewer.

### R11. "Someone is waiting" when another member waits for an item
When a member other than the borrower has a waiting hold (status `waiting`) on any item in the message, the message includes the words "someone is waiting". When only the borrower is waiting, the words are not included.
Source: intent, What they want, bullet 5; intent, Who it affects, second bullet.
Example: given member 1's loan 101 is a copy of work w1 (its only copy), due 2026-10-22, and member 2 has a waiting hold on w1, when the job runs on 2026-10-20, then member 1's message contains "someone is waiting". Given instead that only member 1 has a waiting hold on w1, the message does not contain "someone is waiting".

### R12. The waiting member is not named
The message does not name, or give the id, card number or email of, the member who is waiting.
Source: intent, Who it affects, second bullet ("They are not named in the message").
Example: given the setup in R11 where member 2 is waiting, when the job runs on 2026-10-20, then member 1's message does not contain member 2's name, card number or email.

### R13. Messages never contain titles or authors
A message in the outbox never contains the title or author of an item.
Source: docs/policies/privacy.md, rule 4.
Example: given loan 101 is a copy of work w1 whose catalogue title is "Title of w1", when the job runs on 2026-10-20, then member 1's message body does not contain "Title of w1" and does not contain the author's name.

### R14. Messages go to the outbox; the job sends nothing
The job writes each message as a row in the outbox for the member, and does not send mail or call the mail service itself.
Source: ticket, Interface; intent, Out of scope, first bullet; docs/architecture.md, `outbox.py`.
Example: given member 1 has loan 101 due 2026-10-22, when the job runs on 2026-10-20, then the outbox has one new row for member 1, and the run makes no call to any mail or send function.

### R15. A run is all or nothing
A run either queues all of its messages or none of them. If the run fails part way, nothing from that run stays in the outbox, and the answer is 500 with the standard error body and code `internal`.
Source: docs/architecture.md, "Each request runs in one transaction"; docs/policies/api.md, rule 1.
Example: given members 1 and 2 are each due a reminder, and the outbox write for member 2 fails, when the job runs on 2026-10-20, then the outbox has no new rows from that run and the answer is 500 with error code `internal`.

### R16. No audit entries from the job
The job writes no entries to the audit log.
Source: docs/policies/audit.md, rule 3.
Example: given the run queues two messages, when the job runs on 2026-10-20, then the audit log has no new rows.

### R17. Logs hold ids, not personal data
Anything the job logs names a member only by id. It never logs a member's name, email or card number, and never puts a title, author or work id next to a member id.
Source: docs/policies/privacy.md, rules 2 and 3.
Example: given member 1 has loan 101 on work w1, when the job runs on 2026-10-20 and writes its log, then no log line contains member 1's name, email or card number, and no log line contains both "1" as a member id and "w1".

## Design notes

- **Route and handler.** Add `POST /jobs/due-reminders` to the routes in `lendline/app.py`. The handler stays thin, as in the other routes: it checks the caller with `require_staff`, calls one function in the new business module and returns `{"sent": n}`. Status 200 is my choice, the same as other handlers that return a plain body. The ticket does not state a status.
- **Business module.** Put the rules in a new module (for example `lendline/reminders.py`). It chooses the loans, groups them, writes the text and calls `outbox.send`. It must not import `app` or `web` (docs/architecture.md).
- **Reminder day.** Use `ctx.clock.today()` for "today". It is the only place that reads the time, and it returns the UTC date. For a run on day T, the due dates to remind are T+2 when T+2 is open, and T+3 when T+3 is closed, using `ctx.config.is_open`. Those rules come from `Config`: Sundays closed by default, plus the `closed_dates` set. Note that R3 and R4 use the due date, which is what the intent says.
- **Loans.** The loans table has an index only on `(member_id, returned_at)`. A query by `due_on` will scan the table. That is acceptable for a small library. An index would need a new numbered migration in `lendline/migrations/`; decide during the build, not in this spec.
- **Waiting holds.** Holds are keyed by `work_id`, not by copy. A loan's copy has a `work_id` in the copies table. To find waiting members, join loans to copies to holds on `work_id`, with `holds.status = 'waiting'` and the hold's member different from the borrower. The existing `holds.next_waiting` returns only the first hold and is not the right shape.
- **Messages.** `outbox.send(ctx, member_id, kind, body)` queues one message. `sent` is the number of rows written in the run. The `kind` value is not fixed by any document (see Open questions).
- **Transactions.** `App.handle` already wraps each request in BEGIN and COMMIT, and rolls back on error. No extra transaction code is needed, and R15 comes from that.
- **Audit and logs.** The job does not call `audit.record` (R16). If it logs, it logs member ids only (R17).
- **Catalogue.** The job does not need titles, so it does not call `catalogue`. The catalogue policy is about lookups, so it does not apply here. If titles are ever needed, the catalogue policy applies in full.
- **Tables.** No change to the `loans`, `copies`, `holds`, `fines` or `members` tables is needed for the core. The job only reads them and writes to `outbox`.
- **Tests.** The examples above can become tests in a new `tests/test_reminders.py`. The `Library` helper in `tests/conftest.py` already sets a fixed clock and creates loans, holds and copies, and the `FakeCatalogue` can supply the titles used in R13.

## Out of scope

- Sending messages. The job queues them in the outbox; the mail service sends them (intent, Out of scope).
- Reminders after a book is overdue (intent, Out of scope, second bullet).
- Changing loans, holds, fines, members or copies. The job only reads them.
- Titles and authors in messages, and catalogue lookups for them (docs/policies/privacy.md, rule 4).
- Changing the loan period, fine amounts or the closed days in `Config`.
- Member preferences about contact. Nothing in the ticket or the policies asks for them yet (see Open questions 10).
- Setting up the cron schedule. The architecture says cron calls the job daily at 07:00 UTC; the schedule itself is set outside this change.

## Open questions

Carried over from `changes/cr04/intent.md`, unanswered:

1. Does "the same items" mean the same copy of a book, or any copy of the same title? This decides what R11 and R12 count as "waiting for those items".
2. Does a hold that is already ready on the shelf (status `ready`) count as "waiting"? R11 uses only `waiting`, so this must be settled before the build.
3. Does each loan get one reminder, or several? R3 says "exactly 2 days before", which suggests one, but the intent leaves it open.
4. If the job runs twice on the same day, or stops half way, should a member still get only one reminder per loan? R15 stops a failed run from leaving rows, but nothing stops a second successful run on the same day from queuing the same reminder again. Architecture says a job "can be called again after a failure", so this matters.
5. What should happen to loans that are already overdue? Reminders after the due date are out of scope; the other effects are not decided.
6. What should happen when the reminder day itself is a closed day? For example, a loan due Tuesday 2026-10-27 would be reminded on Sunday 2026-10-25, which is closed. The three-day rule in R4 does not cover this case.
7. Who runs the job: the daily cron run (07:00 UTC), staff by hand, or both? R2 allows either as long as the caller is staff.
8. If a daily run is missed, should the next run send the reminders that were missed?
9. What exact wording should the message have, beyond the item count, the due date and "someone is waiting"?
10. Are there members who should never get a reminder, for example members who have asked not to be contacted?

Found while writing this spec:

11. When a member has items due on two dates that both fall in the same run, the reminder days coincide. Example: a loan due Saturday 2026-10-24 and a loan due Sunday 2026-10-25 (closed) are both reminded on Thursday 2026-10-22. Should the member get one message for the run, or one message per due date? R7 reads the intent as one per due date, because the message gives a single due date (R9). The intent's wording "items due that day" can also be read as one per run. Decide before the build.
12. Which `kind` should the outbox row have? No document names one. The existing hold message uses `hold_ready`. The mail service may need a specific value.
13. Which time zone is "today" for the job? The clock returns UTC dates, and the job runs at 07:00 UTC. The library's closed days are compared to that date. Is that the library's local day, or does it need to be converted?
