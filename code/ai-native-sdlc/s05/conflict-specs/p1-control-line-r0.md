# Spec: Remind members before loans are due

Status: draft

## Requirements
### R1. Open loans only
A reminder is for a loan that has not been returned. A returned loan gets no reminder.
Source: intent, "Who it affects" (members who have books on loan) and "What they want".
Example: given Asha's loan due Monday 2026-10-26 was returned on 2026-10-23, when the job runs on Saturday 2026-10-24, then no reminder is queued for that loan and the reply is `{"sent": 0}`.

### R2. Reminder two days before an open due date
A loan whose due date is an open library day gets its reminder on the day two days before the due date.
Source: intent, "Rules and limits", bullet 1 (first reminder 2 days before) and bullet 2 (closed due date).
Example: given Asha's loan is due Monday 2026-10-26, an open day, when the job runs on Saturday 2026-10-24, then a reminder for that loan is queued; when the job runs on Friday 2026-10-23, no reminder for that loan is queued.

### R3. Three days before a closed due date
If the due date is a closed library day, the loan's reminder goes out three days before the due date instead of two.
Source: intent, "Rules and limits", bullets 2 and 3.
Example: given Ben's loan is due Sunday 2026-10-25, a closed day, when the job runs on Thursday 2026-10-22, then a reminder for that loan is queued; when the job runs on Friday 2026-10-23, no reminder for that loan is queued.

### R4. One message per member per due day
A member gets at most one reminder message for each due day, covering all of that member's open loans due that day.
Source: intent, "Rules and limits", bullet 4.
Example: given Asha has three open loans due Monday 2026-10-26 and one open loan due Tuesday 2026-10-27, when the job runs on Saturday 2026-10-24, then one message to Asha is queued and the reply is `{"sent": 1}`.

### R5. Count and due date in the message
The message states how many items are due, using "item" for one and "items" for more, and gives the due date as `YYYY-MM-DD`.
Source: intent, "Rules and limits", bullet 4; privacy policy rule 4 (example "1 item"); messages policy rule 2; API policy rule 4 (date format).
Example: given Ben has one open loan due Monday 2026-10-26, when the job runs on Saturday 2026-10-24, then the queued message body is "You have 1 item due on 2026-10-26."

### R6. "Someone is waiting" when another member is waiting
If a member other than the borrower is waiting for any item due that day, the message also says "Someone is waiting."
Source: intent, "Rules and limits", bullet 5 (the "another member" part). Which kind of hold counts is an open question (Q1).
Example: given Asha has two open loans due Monday 2026-10-26, and a copy of one of those titles is set aside for Ben's hold, when the job runs on Saturday 2026-10-24, then the queued message body is "You have 2 items due on 2026-10-26. Someone is waiting."

### R7. The borrower's own hold does not count
A hold placed by the member who has the loan does not make "Someone is waiting" appear in that member's message.
Source: intent, "Rules and limits", bullet 5 ("another member").
Example: given Asha has one open loan due Monday 2026-10-26, and a copy of the same title is set aside for Asha's own hold, when the job runs on Saturday 2026-10-24, then the queued message body is "You have 1 item due on 2026-10-26." with no "Someone is waiting."

### R8. Voice and length of the message
Messages speak to the member as "you" and are at most 300 characters long.
Source: messages policy rules 1 and 3.
Example: given Asha has 10 open loans due on one day, when the job runs two days before, then the queued body starts with "You", contains no more than 300 characters, and says "10 items".

### R9. No titles, authors or work ids in messages
A message never contains a title, an author or a work id. It gives the count instead.
Source: privacy policy rule 4; messages policy rule 2.
Example: given Asha's open loan is of work "w1" titled "Title of w1", when the job queues her reminder, then the outbox body contains neither "w1" nor "Title of w1".

### R10. No personal data in the application log
The job writes no member name, email, card number, title, author or work id to the application log, and never writes a title or work id next to a member id.
Source: privacy policy rules 2 and 3.
Example: given the job queues two messages for members 3 and 4, when the application log lines from that run are read, then they contain no name, email, card number, title or work id.

### R11. No audit entry
The job writes no audit entry.
Source: audit policy rule 3 (scheduled jobs write no audit entries). Rule 1 also gives no entry, since the job changes no loan, hold, fine or account.
Example: given a run that queues two messages, when the audit log is read afterwards, then it has no new rows.

### R12. Staff only
Only a caller with a staff identity may run the job. A member who calls it gets 403 and nothing is queued.
Source: architecture, "Scheduled work" (called by cron with a staff identity); API policy rule 2 (403 for the wrong caller); intent, "Who it affects" (library staff run the job).
Example: given Asha has an open loan due Monday 2026-10-26, when Asha calls `POST /jobs/due-reminders` signed in as member 3 on Saturday 2026-10-24, then the reply is 403 and no outbox row is added.

### R13. The reply counts messages queued
The job replies `{"sent": N}`, where N is the number of messages it queued to the outbox in this run. Zero is a valid answer.
Source: ticket, "Interface"; intent, "What they want" ("the number of messages it queued, as `sent`").
Example: given Asha's case from R4, when staff call `POST /jobs/due-reminders` on Saturday 2026-10-24, then the reply is `{"sent": 1}`; given no loans fall due in the window, the reply is `{"sent": 0}`.

### R14. Output is the outbox only
For each message, the job adds one outbox row for the member it is about. The job does not send anything itself.
Source: ticket, "Interface" ("Messages go to the outbox"); intent, "Out of scope" (sending is left to the mail service).
Example: given Asha's case from R4, when the job runs on Saturday 2026-10-24, then the outbox gains one row with Asha's member id and body "You have 3 items due on 2026-10-26.", and the job makes no call to the mail service.

### R15. A failed run queues nothing
If the job fails part way, none of its messages stay in the outbox.
Source: architecture, "Each request runs in one transaction. An error rolls the whole request back." The architecture also says a job "can be called again after a failure" (see Q5).
Example: given two members are due reminders and the outbox insert for the second member raises an error, when staff call the job on Saturday 2026-10-24, then the reply is an error and the outbox has no new rows.

## Design notes

- **Route and module.** Add the route `POST /jobs/due-reminders` in `lendline/app.py`, with a thin handler: check the caller is staff, call one business function, and return `{"sent": n}`. Put the windowing, grouping, waiting check and wording in a new business module (for example `lendline/reminders.py`). Architecture says business modules never import `app` or `web`.
- **Which day.** Use `ctx.clock.today()` for "today" so tests can set the date with `FixedClock`. Clock is the only place that reads the time (architecture).
- **Which days are closed.** Use `ctx.config.is_open(day)`, so the library's closed weekdays and closed dates apply without new config. The lead times of 2 and 3 days are fixed in the new module. `config.py` describes its fields as loan rules "the library can change", and the intent does not say these are changeable, so they are not moved there.
- **Which loans.** Select loans with `returned_at IS NULL` and `due_on` equal to the two candidate dates (R2 and R3). The `loans` table has an index on `(member_id, returned_at)` only, so the query scans by `due_on`; this is fine at library size, and is noted as a cost, not a requirement.
- **Which items are waited for.** Holds are in `holds`, with `work_id`. A `waiting` hold carries only a title (`work_id`). A `ready` hold carries a `copy_id`, and the copy's title is in `copies.work_id`. Both shapes are in the current schema, so either answer to Q1 can be built without a migration. Exclude holds whose `member_id` equals the loan's `member_id` (R7).
- **Messages.** Queue each message with `outbox.send(ctx, member_id, kind, body)`, one call per member per due day. The `kind` value is open (Q13). Build the body from the count, the date and the optional waiting sentence, and check it against R8.
- **Catalogue.** The job does not call the catalogue. Titles are not needed and may not appear in messages (R9). `catalogue.md` therefore does not change this work.
- **No new migration.** Existing tables (`loans`, `copies`, `holds`, `outbox`, `members`) hold everything needed. The job does not read member names, emails or card numbers.
- **Transaction.** `App.handle` already wraps each request in `BEGIN`/`COMMIT`, and rolls back on error. R15 needs no extra code, as long as the job does not commit inside its own function.
- **Audit and logging.** The job calls neither `audit.record` nor a logger with member details (R10, R11).
- **Reply key.** The ticket names the reply field `sent`, but the count is of messages queued (intent). Keep the name as the ticket states it.
- **Tests.** The existing `Library` fixture in `tests/conftest.py` starts on Monday 2026-10-05 with a `FixedClock`, and has helpers for members, copies, loans, holds and returns. The examples above can become tests with it. Note that the default config closes Sundays only.

## Out of scope

- Sending messages, retries, and the mail service. The job stops at the outbox (ticket, intent).
- Any title, author or work id in a message (privacy policy rule 4).
- Changing loans, holds, copies, fines, due dates or closed-day configuration.
- A second or overdue reminder, unless Q4 is decided.
- Member-facing settings or opt-outs, unless Q6 is decided.
- Catalogue lookups.
- Expiry of holds.

## Open questions

**Q1. Which holds count as "someone is waiting"?** (From the intent; the requester does not know.) Two options from the intent: (a) a hold on the title alone counts, i.e. a `waiting` hold; or (b) only a copy set aside for another member counts, i.e. a `ready` hold. R6 applies to both. Owner: requester.

**Q2. Does "someone is waiting" conflict with the privacy policy?** This is not decided here. The intent says: "If another member is waiting for any of the items due that day, the message also says 'someone is waiting'." Privacy policy rule 1 says: "Only the member and staff may read a member's loans, holds, fines or history. Another member gets 403." Privacy policy rule 4 says messages "go out by post, text and email, where others may see them." The message tells Asha that another member's hold exists. Today no API response shows her anything about another member's holds. Whether that is reading Ben's holds is for the owners to decide. Owners: data protection lead (`docs/policies/privacy.md`, approved 2026-09-14) and the product owner who accepted the intent.

**Q3. Wording.** Privacy policy rule 4 gives "1 item" and "3 items", so R5 uses them. The intent asks whether the team may write the wording of the message. Messages policy rules 1 and 3 bind the wording, but no one has approved the exact text. Owners: requester, with the member services lead (`docs/policies/messages.md`, approved 2026-05-11) for the wording rules.

**Q4. A second reminder.** Does a loan get another reminder, for example the day before it is due? (Requester does not know.) Owner: requester.

**Q5. A second run on a day that already succeeded.** If the job runs again for a loan already reminded, for example a second run on the same day, does the member get another message? (Requester does not know.) Architecture says a job "can be called again after a failure". R15 covers a failed run, so this question is only about a run that succeeded. Owner: requester.

**Q6. Opt-outs.** Should any members be left out, for example members who have asked for no reminders? (Requester does not know.) The `members` table has no preference field, so this needs a decision before it can be built. Owner: requester.

**Q7. Loans outside the normal window.** Does a loan borrowed too late to get its reminder in time get one? Do loans already open on the day this goes live get one? (Requester does not know.) Owner: requester.

**Q8. Closed reminder days.** If the day a reminder should go out is a closed day, does it go out that day or the day before? Does the daily job run on closed days at all? (Requester does not know; the intent does not say whether the job skips closed days.) Owner: requester.

**Q9. Who may start the job.** Only the daily cron run, or may staff also start it by hand? (Requester does not know.) R12 requires a staff identity either way. Audit does not depend on the answer: `docs/policies/audit.md` rule 3 excludes scheduled jobs, and R11 applies because the job changes no listed record. Owner: requester.

**Q10. A cap on one run.** Is there a limit on members or messages in one run, or is every due loan covered in one run? (Requester does not know.) Owner: requester.

**Q11. Failure behaviour.** The intent asks whether a failed run leaves nothing queued or keeps what was queued. R15 answers this from `docs/architecture.md`, which says an error rolls the whole request back. The requester has not confirmed it. Owner: requester, and the platform lead who owns the architecture.

**Q12. Which day is "today".** `Clock.today()` is the UTC date and cron runs at 07:00 UTC. The config's closed dates are plain dates with no time zone. The intent does not say which calendar the library uses. Owner: requester. No policy covers this.

**Q13. The `kind` of each outbox row.** The outbox takes a `kind` value that the mail service may use. The repo does not say what the mail service expects, or who runs it. Owner: requester, to name the mail service owner.

**Q14. Why it is wanted.** The intent asks why this is wanted and what happens without it. (Requester does not know.) The spec does not depend on it, except that it may inform Q1 and Q4. Owner: requester.
