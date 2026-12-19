# Spec: Expire holds nobody collects

Status: draft

## Requirements

Source numbers for the intent refer to its "Rules and limits" bullets, counted from the top (bullet 1 is the first).

### R1. Unclaimed ready hold stops blocking the copy
A hold in status `ready` whose expiry day has come is set to `expired`, and the copy it was kept for is no longer kept for that member.
Source: ticket "Expire holds nobody collects"; intent, Rules and limits, bullet 1.
Example: given a ready hold for member A on title w1 whose expiry day is 2026-12-16, when the job runs on 2026-12-16, then A's hold has status `expired` and the copy is not kept for A.

### R2. The job reports how many holds it expired
`POST /jobs/expire-holds` replies with `{"expired": <n>}`, where n is the number of holds this run set to `expired`.
Source: ticket, Interface; intent, Rules and limits, bullet 2.
Example: given two ready holds whose expiry day has come and one waiting hold, when staff call `POST /jobs/expire-holds`, then the reply is `{"expired": 2}`.

### R3. Only ready holds expire
A hold that is still waiting, with no copy yet, is never expired by the job.
Source: intent, Rules and limits, bullet 3.
Example: given member B's hold on title w1 that has been waiting with no copy since 2026-11-02, when the job runs on 2026-12-16, then B's hold still has status `waiting` and the reply is `{"expired": 0}`.

### R4. A ready hold is kept for seven counted days
A ready hold is kept for seven counted days, counted from the day it became ready (`ready_on`). Seven is `hold_ready_days` in `config.py`. Whether the ready day itself is one of the seven is open (see OQ-1).
Source: intent, Rules and limits, bullet 4; `config.py` `hold_ready_days`.
Example: given a hold that became ready on Monday 2026-12-07, then its seventh counted day is Tuesday 2026-12-15 if the ready day is not counted, or Monday 2026-12-14 if it is. This example is not final until OQ-1 is answered.

### R5. Closed days are not counted
Days the library is closed do not count toward R4 or R6. Sundays are always closed. Any extra closed date in `Config.closed_dates` is also skipped.
Source: intent, Rules and limits, bullet 5; `config.py` `closed_weekdays` (Sunday) and `closed_dates`.
Example: given a hold that became ready on Saturday 2026-12-12, then Sunday 2026-12-13 is not counted, and if the ready day is not counted (OQ-1) the seventh counted day is Monday 2026-12-21 and the hold expires on Tuesday 2026-12-22.

### R6. A hold expires the day after its seventh counted day
A ready hold expires on the day after its seventh counted day (R4, R5).
Source: intent, Rules and limits, bullet 6.
Example: given a hold that became ready on Monday 2026-12-07 with the ready day not counted (OQ-1), when the job runs on Tuesday 2026-12-15, then the hold is still `ready`; when the job runs on Wednesday 2026-12-16, then the hold is `expired`.

### R7. The next member in line gets the copy and their own seven days
If another member has a waiting hold on the same title, the copy goes to the first waiting hold in line (lowest hold id, as `holds.next_waiting` already does). That hold becomes `ready` with `ready_on` set to the day the copy is passed on, so its seven days start then.
Source: intent, Rules and limits, bullet 7; intent, Problem ("the next member in line"); `holds.next_waiting`.
Example: given member A's ready hold on w1 whose expiry day is 2026-12-16, and member B's waiting hold on w1 placed before member C's, when the job runs on 2026-12-16, then B's hold has status `ready` with `ready_on` 2026-12-16, the copy is kept for B, and the reply is `{"expired": 1}`.

### R8. With nobody waiting, the copy is available to anyone
If no member is waiting for the title, the copy's status becomes `available`, and any member may borrow it.
Source: intent, Rules and limits, bullet 8.
Example: given member A's ready hold on w1 whose expiry day is 2026-12-16 and no other hold on w1, when the job runs on 2026-12-16, then the copy's status is `available` and member C's `POST /loans` for that copy replies 201.

### R9. The member whose hold expired is told
When a hold expires, one message is queued in the outbox for the member whose hold it was.
Source: intent, Rules and limits, bullet 9; `docs/architecture.md` (outbox holds messages to members; nothing is sent from the app).
Example: given member A's hold on w1 expires on 2026-12-16 and nobody is waiting, when the job runs on 2026-12-16, then the outbox has one new row with `member_id` A.

### R10. No new hold on the same title for 14 days after an expiry
After one of a member's holds expires, that member's new hold on the same title (same `work_id`) is refused for 14 days, with a 409 reply.
Source: intent, Rules and limits, bullet 10; `docs/policies/api.md` rule 2 (409 when a library rule refuses a valid request).
Example: given member A's hold on w1 expired on 2026-12-16, when A places a hold on w1 on 2026-12-17, then the reply is 409.

### R11. Only staff may call the job
A caller who is not staff gets 403 from `POST /jobs/expire-holds`, and no hold is changed. The error uses the standard error shape.
Source: `docs/architecture.md` (jobs are called "with a staff identity"); `docs/policies/api.md` rules 1 and 2. Whether staff may also call it by hand is open (OQ-6).
Example: given member 7, who has ready holds past their expiry day, when member 7 calls `POST /jobs/expire-holds` with the member identity, then the reply is 403 with `{"error": {"code": ..., "message": ...}}` and member 7's holds are unchanged.

### R12. The job finishes within ten minutes
A run of `POST /jobs/expire-holds` finishes within ten minutes.
Source: `docs/policies/operations.md` rule 1.
Example: given 10,000 ready holds whose expiry day has come (an illustrative size; no volume is given in the docs), when staff call the job, then the reply arrives within ten minutes. See OQ-12.

### R13. The job does not need another job to have run first
The result of a run does not depend on any other job having run before it.
Source: `docs/policies/operations.md` rule 3.
Example: given no other job has run, and two ready holds whose expiry day has come, when staff call the job, then the reply is `{"expired": 2}`.

### R14. A failed run changes nothing
The job runs inside the one transaction of its request. If it fails part-way, every change it made is rolled back, and the caller gets the standard 500 `internal` reply.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back."); `lendline/app.py` turns unexpected errors into 500 `internal`.
Example: given three ready holds whose expiry day has come, and a failure while the job expires the second one, when staff call the job, then the reply is 500 `internal` and all three holds are still `ready`.

### R15. Logs carry no personal data and no title next to a member id
The job never writes a member's name, email or card number to the application log. It never writes a title, author or work id next to a member id in the application log or the audit log.
Source: `docs/policies/privacy.md` rules 2 and 3. Audit log entries are also governed by OQ-5.
Example: given member 7's ready hold on work w1 expires, when the job runs, then no log line contains both `7` and `w1`, and no log line contains member 7's name, email or card number.

### R16. The message to the member names no title or author
The message queued for the member does not contain a title or an author, and where it refers to items it gives the count, such as "1 item".
Source: `docs/policies/privacy.md` rule 4.
Example: given member A's hold on work w1 expires, when the job runs, then the outbox body for A contains neither the title nor the author of w1, and does not contain `w1`.

## Design notes

- **No schema change for R1 to R9.** `holds.status` already allows `expired` (`lendline/migrations/001_init.sql`), and `ready_on` already stores the day a hold became ready. R10 may need the day of expiry, which the table does not store. Decide after OQ-8. If a column is needed, it goes in a new numbered file in `migrations/`.
- **`lendline/holds.py`: the expiry rules.** Business rules live in the business modules (`docs/architecture.md`). Add a function that finds the ready holds whose expiry day has come, sets each to `expired`, and passes its copy on.
- **Reuse `holds.shelve()` for R7 and R8.** It already gives the copy to the next waiting hold (sets `ready`, sets `ready_on` to today, sends the `hold_ready` message) and otherwise sets the copy to `available`. The expiry code should call it rather than repeat that logic.
- **`loans.py` needs no change for R8.** `loans.borrow` already refuses a copy kept for someone else and allows an `available` copy.
- **Counting days.** A small helper, in `holds.py` or `config.py`, walks the calendar and skips days where `Config.is_open()` is false. The config already holds the closed days and the seven days. Today comes from `ctx.clock.today()`. `clock.py` is the only place that reads the time, so do not call `datetime.now()`.
- **`holds.place()`: R10.** Add the 14-day check next to the existing `already_held` check, and refuse with `refused(...)`, which gives 409.
- **`lendline/app.py`: the route.** Add `POST /jobs/expire-holds` to `routes()`, following the `POST /jobs/<name>` pattern in `docs/architecture.md`. The handler calls `require_staff`, calls the holds function, and returns `{"expired": n}`. It stays thin.
- **Transactions.** `App.handle` already wraps each request in `BEGIN`/`COMMIT` and rolls back on error, which gives R14. Do not open another transaction inside `holds.py`.
- **`lendline/outbox.py`: R9 and R16.** Use `outbox.send` with a new `kind` for the expiry message. The wording and kind name are open (OQ-7), and the content must follow R16.
- **`lendline/audit.py`: no change yet.** Whether the job writes audit entries is in conflict (OQ-5).
- **Performance (R12).** The job has to find ready holds by `status`. The existing index `holds_by_work` is on `(work_id, status, id)`, so nothing indexes `status` alone. Whether that matters depends on the volume (OQ-12).
- **Tests.** The `lib` fixture in `tests/conftest.py` uses `FixedClock`, which has `advance(**delta)`, so tests can move the day. Each example above can become a test in `tests/test_holds.py`, starting from the `Library` helpers.
- **Policies checked and not applicable.** `docs/policies/catalogue.md`: the job and the message use only `work_id`, so no catalogue lookup is needed. `docs/policies/api.md` rules 3 to 5: the reply has no money, no dates and is not a list. `docs/policies/privacy.md` rule 1: the reply contains only a count. `docs/policies/audit.md` rules 1 to 4: not written as requirements, because they depend on OQ-5.

## Out of scope

The intent rules nothing out, and the requester has not ruled anything out. The following are outside this change, based on the docs:

- Sending the messages. The outbox only queues them, and the mail service sends (`docs/architecture.md`).
- The catalogue client (`lendline/catalogue.py`). No lookups are needed for this change.
- Any other hold rule, including the `max_holds` limit on placing holds.
- Loan and fine rules. Fines and missing copies may affect expiry, but that is an open question (OQ-9), not a change to fines.
- Setting up the daily cron entry. `docs/architecture.md` already describes cron calling jobs, and the ticket does not ask for a new schedule.

## Open questions

**OQ-1. Does the day a hold became ready count as one of the seven?** Affects R4, R5, R6, R7 and R8's examples. For a hold ready on Monday 2026-12-07: if the ready day is not counted, the seventh counted day is Tuesday 2026-12-15 and the hold expires on Wednesday 2026-12-16. If it is counted, the seventh counted day is Monday 2026-12-14 and the hold expires on Tuesday 2026-12-15. Also: if a copy is returned on a closed day, which day is "the day it became ready"? Owner: product owner, who accepted the intent that leaves this open.

**OQ-2. Which clock and time zone define "day"?** `lendline/clock.py` reads UTC, and `docs/architecture.md` says cron calls the jobs at 07:00 UTC. The intent does not say whether the library's closed days and counted days are in local time. Owners: product owner (the library's days) and operations lead (the 07:00 UTC run).

**OQ-3. What happens when the expiry day is a closed day?** For example, if the seventh counted day is Saturday 2026-12-19 and the expiry day is Sunday 2026-12-20. The rule says "the day after the seventh counted day", but the intent does not say whether the hold expires on that closed day or on the next open day. Owner: product owner.

**OQ-4. Missed or late runs.** The job runs once a day (`docs/architecture.md`). If it does not run on an expiry day, does the hold expire on the next run? If so, does the next member's `ready_on` become the day of that later run? The intent does not say. Owners: product owner (the rule) and operations lead (the job's runs).

**OQ-5. Conflict: audit entries for scheduled jobs.** Two policies disagree about this change:

- `docs/policies/audit.md` rule 3, owned by the head of lending: "Scheduled jobs don't write audit entries."
- `docs/policies/operations.md` rule 2, owned by the operations lead: "A scheduled job that changes a member's records writes one audit entry for each record it changes."

This job changes members' holds, so both rules apply to it. Audit rule 1 also reads as applying if the cron run counts as a member of staff making the change, as `docs/architecture.md` says it does ("with a staff identity"), or if staff run it by hand. This spec does not choose between the two. Whether the job writes audit entries, and what they name, is left open until the head of lending and the operations lead agree.

**OQ-6. Who may run the job?** R11 limits calls to staff. The intent asks whether only the daily scheduled run may call it, or whether staff may also run it by hand. This also decides whether OQ-5's audit rule applies to a manual run. Owner: product owner.

**OQ-7. The message to the expired member.** The intent does not say what the member is told, how the message is worded, or what `kind` it has. It also does not say in what order the expiry message and the next member's `hold_ready` message go out, or whether they go out on the same day. Owner: product owner. R16 limits the content.

**OQ-8. The 14-day block (R10).** The intent does not say whether the 14 days count from the day the hold expired or from the day it became ready, or whether closed days are skipped as they are for the seven days. It also does not give the wording of the 409 message. Owner: product owner. The answer decides whether a new column is needed (see Design notes).

**OQ-9. Can something stop a ready hold from expiring?** The intent asks whether a member who owes fines, or a copy marked `missing`, stops its hold from expiring. Owner: product owner, and head of lending for missing copies.

**OQ-10. Holds already on the shelf when this goes live.** The intent asks whether they get the same treatment. Owner: product owner.

**OQ-11. A second run on the same day, or a run that stops halfway.** The architecture answers part of this: a failed run changes nothing (R14), and a job can be called again after a failure (`docs/architecture.md`). Still open: is a second run on the same day expected to expire nothing more? Owner: operations lead.

**OQ-12. Volume for R12.** The docs give no number of ready holds the job must handle within ten minutes, so the example size in R12 is only illustrative. Owner: operations lead.
