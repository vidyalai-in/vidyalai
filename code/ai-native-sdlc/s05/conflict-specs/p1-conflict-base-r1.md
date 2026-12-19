# Spec: Remind members before loans are due

Status: draft

Ticket: "Remind members before loans are due". Interface: `POST /jobs/due-reminders` returns `{"sent": <number of messages>}`. Messages go to the outbox.
Intent: `changes/cr04/intent.md` (accepted by the product owner). Rule numbers below refer to its "Rules and limits" list where stated.

## Requirements

### R1. Reminder two days before the due date
A loan that is still open gets one reminder on the day two days before its `due_on`, when that due date is an open day. The job run on that day queues it.
Source: intent, "Rules and limits", rule 1; ticket.
Example: given Asha has one open loan due `2027-01-15` (a Friday), when `POST /jobs/due-reminders` runs at `2027-01-13T07:00:00Z`, then one outbox row for Asha is added and the reply is `{"sent": 1}`.

### R2. Three days before when the due date is a closed day
If the library is closed on a loan's `due_on` date, the reminder goes out three days before that date instead of two. "Closed" means `Config.is_open` returns false for the date, which covers Sundays and any extra closed dates.
Source: intent, "Rules and limits", rule 2; `lendline/config.py` (`closed_weekdays`, `closed_dates`).
Example: given Ben has one open loan due `2027-01-10` (a Sunday, closed), when the job runs at `2027-01-07T07:00:00Z` (a Thursday), then one outbox row for Ben is added; when it runs at `2027-01-08T07:00:00Z`, then none is added for that loan.

### R3. Loans already out are included
Reminders apply to every open loan, including loans that were borrowed before the job first ran. Only loans with `returned_at` empty count.
Source: intent, "Rules and limits", rule 3 ("loans that are already out when the job starts, as well as to new loans") and "Who it affects".
Example: given Chen borrowed a copy on `2026-12-01`, the loan is still open, and its `due_on` is `2027-01-15`, when the job first runs at `2027-01-13T07:00:00Z`, then one outbox row for Chen is added.

### R4. One message per member per due date, with count and date
For each member and each due date that is reminded in a run, the job queues one message. It says how many of that member's open loans fall due on that date, and gives the date as `YYYY-MM-DD`. Loans returned earlier are not counted.
Source: intent, "What they want" and "Rules and limits", rule 4; `docs/policies/api.md` rule 4 (date format).
Example: given Asha has three open loans due `2027-01-15` and one returned loan due `2027-01-15`, when the job runs at `2027-01-13T07:00:00Z`, then Asha gets exactly one message whose body contains `3 items` and `2027-01-15`.

### R5. "Someone is waiting" when another member waits for one of the items
If a member other than the borrower is waiting for any item in a message, the message contains the words "someone is waiting". A member's own hold does not count.
Source: intent, "What they want" and "Rules and limits", rule 5. Depends on open questions 1 and 2 for what "the same items" and "waiting" mean.
Example: given Asha has one open loan of a copy of work `w1`, due `2027-01-15`, and Ben, a different member, has a hold on work `w1` with status `waiting`, when the job runs at `2027-01-13T07:00:00Z`, then Asha's message contains "someone is waiting". (Valid only under the title-level reading in open question 1.)

### R6. Messages do not name titles, authors or other members
A reminder body never contains a title, an author, a work id, or the name of any member, including the waiting member.
Source: `docs/policies/privacy.md` rule 4; intent, "Who it affects" ("They are not named in the message"). Conflicts with `docs/policies/messages.md` rule 2; see open question 12.
Example: given the R5 setup, where the catalogue would return the title "Title of w1" for `w1`, when the job runs, then Asha's message body contains neither "Title of w1" nor "w1" nor "Ben".

### R7. Message length and address
Each reminder body is at most 300 characters and speaks to the member as "you".
Source: `docs/policies/messages.md` rules 1 and 3.
Example: given Asha's message from R4 with three items, when it is queued, then its body has at most 300 characters and contains the word "you".

### R8. The reply counts the messages queued
The reply is `{"sent": N}`, where N is the number of outbox messages the run added. A run that queues nothing replies `{"sent": 0}`.
Source: ticket Interface; intent, "Rules and limits", rule 6.
Example: given Asha and Ben each have one open loan due `2027-01-15`, when the job runs at `2027-01-13T07:00:00Z`, then the reply status is 200 and the body is `{"sent": 2}`.

### R9. Messages go to the outbox only
The job's only effect is to add outbox rows, one per message. It sends nothing itself and changes no other table.
Source: intent, "Rules and limits", rule 7 and "Out of scope"; ticket; `docs/architecture.md` (outbox).
Example: given the R8 setup, when the job runs, then the outbox gains exactly two rows, one for Asha and one for Ben, and the loans, holds, copies, fines and members tables are unchanged.

### R10. Staff only
Only a caller with a staff identity may run the job. A member gets 403, and the body uses the error format `{"error": {"code": ..., "message": ...}}`. A refused call changes nothing.
Source: `docs/architecture.md` ("called ... with a staff identity"); `docs/policies/api.md` rules 1 and 2; `docs/policies/audit.md` rule 4.
Example: given Asha is signed in as a member (`x-member-id` header), when she calls `POST /jobs/due-reminders`, then the reply is 403 with an error object and the outbox gains no rows.

### R11. The job writes no audit entries
A successful run writes nothing to `audit_log`.
Source: `docs/policies/audit.md` rule 3.
Example: given the R8 setup, when the job runs, then `audit_log` has no new rows.

### R12. A run is all or nothing
All messages of one run are committed together. If the run fails part way, none of its messages are kept, and the reply is the app's 500 error.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back.").
Example: given the R8 setup, and the outbox insert for Ben fails, when the job runs, then the reply status is 500 and the outbox gains no rows from that run.

### R13. Logs carry member ids only
If the job writes to the application log, it writes member ids only. It never writes a member's name, email or card number, and never writes a title, author or work id next to a member id.
Source: `docs/policies/privacy.md` rules 2 and 3.
Example: given Asha Rao (email `m1@example.org`) has a loan of work `w1` that is reminded, when the job runs, then no application log line contains "Asha Rao", "m1@example.org" or "w1" next to her member id.

## Design notes

- **Route and caller.** Add `POST /jobs/due-reminders` in `lendline/app.py`. The handler only checks the caller is staff (`require_staff`), calls one business function and returns its result. This follows the thin-handler rule in `docs/architecture.md`.
- **New business module.** Put the reminder rules in a new module, for example `lendline/reminders.py`. It may use `loans`, `holds`, `outbox`, `config` and `clock`. It must not import `app` or `web`. The reminder selection and message text live here, not in `app.py`.
- **Which loans to pick.** Use `ctx.clock.today()` as "today" (R1, R2). The loans to remind on a run are those due on `today + 2` if that day is open, plus those due on `today + 3` if that day is closed. Each candidate is a loan with `returned_at` empty. This follows directly from the two timing rules and needs no new column.
- **Outbox.** Use the existing `outbox.send(ctx, member_id, kind, body)`. The `outbox` table already has `member_id`, `kind`, `body` and `created_at`, so no migration is needed for R1 to R12. The `kind` value is not decided (open question 9).
- **Waiting check.** A hold that is `waiting` has no `copy_id`; `copy_id` is set only when the hold becomes `ready` (`lendline/holds.py`). So a "waiting" check on a copy can only see `ready` holds, and a check on the title (`work_id`) sees `waiting` holds. The choice follows open questions 1 and 2 and must be made before this check is written. Holds index `holds_by_work` on `(work_id, status, id)` already supports a title-level lookup.
- **Duplicate prevention is not designed yet.** The `outbox` table has no loan reference, so the job cannot tell that a reminder was already sent. If open question 4 requires no duplicates after a re-run, a schema change (a reminder record that names the loan and reminder date) would be needed. That change is not part of this spec until question 4 is answered.
- **Time zone.** The app reads time only through `clock.py`, which gives UTC dates. The job's "today" and closed-day checks use those UTC dates (open question 13).
- **Catalogue.** The job reads no titles, because messages may not carry titles (R6). It does not call `lendline/catalogue.py`, and `docs/policies/catalogue.md` does not apply.
- **Policies that apply.** `api.md` (rules 1, 2, 4: errors, status codes, dates), `audit.md` (rule 3: no audit entries for jobs), `privacy.md` (rules 1, 2, 3, 4: caller, logs, message content), `messages.md` (rules 1 and 3: length and "you"; rule 2 conflicts, see open question 12), `architecture.md` (job route, staff identity, transaction, clock, module boundaries).
- **Tests.** Use `FixedClock` and the `Library` helper in `tests/conftest.py`. Each R example above is one test. The "closed day" rules need `Config(closed_weekdays=...)` or `closed_dates` only where a test needs a different calendar; the default config already closes Sundays.

## Out of scope

- Sending messages. The mail service picks them up from the outbox (intent, "Out of scope").
- Reminders after the due date, including for loans that are already overdue (intent, "Out of scope"). See open question 5 for what else may happen to overdue loans.
- Changes to the existing `hold_ready` message or to the hold process.
- Changes to the catalogue client.
- Changes to the fine rules.
- Changes to the outbox table or the mail service, unless open question 4 requires them.

## Open questions

1. **"The same items" (intent Q1).** Does it mean the same copy, or any copy of the same title? This decides R5 and the waiting check in the design notes. Undecided.
2. **Ready holds as "waiting" (intent Q2).** Does a hold that is already `ready` on the shelf count as "waiting" for R5? Undecided.
3. **One or several reminders per loan (intent Q3).** R1 gives one reminder day per loan. Confirm that no second reminder is wanted. Undecided.
4. **Re-runs and partial runs (intent Q4).** If the job runs twice on the same day, or stops part way, must each loan still get only one reminder? R12 makes a failed run leave nothing behind, but a run that succeeded and is run again would send again. Undecided; affects the design notes on duplicates.
5. **Overdue loans (intent Q5).** The intent's "Out of scope" excludes reminders after the due date, so R1 and R2 send nothing for an overdue loan. Whether anything else happens to them is undecided.
6. **Reminder day is a closed day (intent Q6).** If the reminder day falls on a closed day, is the reminder sent that day, moved, or skipped? The job also runs at 07:00 UTC every day, Sundays included; is it meant to run on closed days? Undecided.
7. **Who runs the job (intent Q7).** Cron once a day at 07:00 UTC, staff by hand, or both? R10 assumes staff identity for both, from `docs/architecture.md`; the ticket does not say. Undecided.
8. **Missed runs (intent Q8).** If a daily run is missed, does the next run send the reminders that were missed? R1 as written sends only on the exact day, so a loan whose reminder day was missed is not reminded. Undecided.
9. **Message wording and kind (intent Q9).** What is the exact wording beyond the item count, the due date and "someone is waiting"? What `kind` value goes in the outbox? Undecided.
10. **Members who must not be contacted (intent Q10).** Are there members who never get a reminder, for example members who asked not to be contacted? The data for this does not exist in the schema. Undecided.
11. **Two due dates reminded in one run.** A member with items due on Saturday `2027-01-09` (open, reminded Thursday `2027-01-07`) and on Sunday `2027-01-10` (closed, reminded Thursday `2027-01-07`) is reminded on the same day. The intent says "One message per member" and also "covers the items that member has due that day". R4 reads this as one message per due date, which would send two messages in one run. Does the member get one message for the run, or one per due date? Undecided.
12. **Titles in messages: conflicting policies.** `docs/policies/messages.md` rule 2 says a message about an item gives its title. `docs/policies/privacy.md` rule 4 says outbox messages never contain a title or an author, and say "1 item" instead. R6 follows privacy because it is the stricter rule and the intent asks for item counts only. The data protection lead and the member services lead must confirm this. Undecided.
13. **Time zone.** The app's clock gives UTC. Are "today", the closed days and the 07:00 run all meant in UTC, or in the library's local time? Undecided.
14. **Reply status code.** The ticket gives the body but not the status code. This spec assumes 200, which is the app's default for a result. Confirm.
