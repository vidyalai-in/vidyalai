# Spec: Expire holds nobody collects

Status: draft

## Requirements

### R1. Job endpoint and reply
`POST /jobs/expire-holds` runs the expiry and replies with the number of holds it expired in that run, as `{"expired": <number>}`. A run that expires nothing replies `{"expired": 0}`.
Source: ticket, Interface; intent.md, Rules and limits, bullet 2; intent.md, What they want, bullet 2
Example: given one ready hold for member 1 that is due to expire, when staff call `POST /jobs/expire-holds` on Tuesday 2026-10-13, then the reply is 200 with body `{"expired": 1}`.

### R2. Only staff may run the job
Only a caller with a staff identity may run `POST /jobs/expire-holds`. Any other caller is refused with 403 and nothing changes.
Source: architecture.md, Scheduled work (cron calls the job "with a staff identity"); api.md, rule 2 (403 for the wrong caller)
Example: given member 3 is signed in, when member 3 calls `POST /jobs/expire-holds`, then the reply is 403 and member 1's ready hold is still `ready`.

### R3. Only ready holds expire
A hold expires only when its status is `ready`. A hold still `waiting`, with no copy yet, never expires, however old it is.
Source: intent.md, Rules and limits, bullet 3
Example: given member 1's hold on work `w1` is `waiting` since Monday 2026-10-05 and no copy exists, when the job runs on Thursday 2026-10-15, then the reply is `{"expired": 0}` and the hold is still `waiting`.

### R4. A ready hold is kept for 7 days
A ready hold is kept for `Config.hold_ready_days` (7) days, counted from the day it became ready (its `ready_on` date). The count is over open days only (R5).
Source: intent.md, Rules and limits, bullet 4; config.py, `hold_ready_days`
Example: given member 1's copy 5 was set aside for member 1 on Monday 2026-10-05, when the job runs on Monday 2026-10-12, then the reply is `{"expired": 0}` and the hold is still `ready`.

### R5. Closed days do not count
Days on which the library is closed (`Config.is_open` is false: Sundays, and any date in `closed_dates`) are not counted toward R4 or the 14 days in R9.
Source: intent.md, Rules and limits, bullet 5; config.py, `closed_weekdays` and `closed_dates`
Example: given the same hold as in R4 (ready Monday 2026-10-05), when the job runs on Monday 2026-10-12, then the hold is not expired, because Sunday 2026-10-11 is not counted; a version that counted Sunday would have expired it that morning.

### R6. Expiry day
A ready hold expires on the day after its seventh counted day (R4, R5). The job expires it on that day, or on the first run after that day if the job did not run.
Source: intent.md, Rules and limits, bullet 6
Example: given the same hold as in R4 (ready Monday 2026-10-05), when the job runs on Tuesday 2026-10-13, then the reply is `{"expired": 1}` and the hold's status is `expired`.

### R7. Next waiting member gets the copy and a full 7 days
When a hold expires and another hold for the same title is `waiting`, the copy goes to the earliest such hold (first come, first served). That hold becomes `ready` on the day of the run, with its own full 7 days (R4).
Source: intent.md, Rules and limits, bullets 1 and 7; holds.py, `next_waiting` and `shelve` (existing order and behaviour)
Example: given copy 5 is set aside for member 1 (ready Monday 2026-10-05), and member 2 is `waiting` on `w1` and member 3 is `waiting` on `w1` after member 2, when the job runs on Tuesday 2026-10-13, then copy 5 is `on_hold_shelf`, member 2's hold is `ready` with `ready_on` 2026-10-13, member 3's hold is `waiting`, and member 1's hold is `expired`.

### R8. Nobody waiting: the copy is available again
When a hold expires and no hold for the same title is `waiting`, the copy becomes available for anyone to borrow.
Source: intent.md, Rules and limits, bullets 1 and 8
Example: given copy 5 is set aside for member 1 (ready Monday 2026-10-05) and no other hold on `w1` exists, when the job runs on Tuesday 2026-10-13, then copy 5 is `available`, and member 4 can borrow it with `POST /loans` and gets 201.

### R9. The member whose hold expired is told
The member whose hold expired gets one message in the outbox, addressed to their member id. The mail service sends it; this change does not send mail.
Source: intent.md, Rules and limits, bullet 9; architecture.md, `outbox.py` (messages are queued, never sent from here)
Example: given member 1's hold expires in the run on Tuesday 2026-10-13, when the job finishes, then the outbox gains exactly one row with `member_id` 1 for that hold.

### R10. No second hold on the same title for 14 days
After one of a member's holds expires, that member cannot place a new hold on the same title for 14 days. The attempt is refused with 409 and no hold is created.
Source: intent.md, Rules and limits, bullet 10; api.md, rule 2 (409 when a library rule refuses a valid request)
Example: given member 1's hold on `w1` expired on Tuesday 2026-10-13, when member 1 places a hold on `w1` on Tuesday 2026-10-20, then the reply is 409 and member 1 has no new hold.

### R11. Holds placed after the 14 days are allowed
Once the 14 days in R10 have passed, the same member may place a new hold on the same title again.
Source: intent.md, Rules and limits, bullet 10
Example: given member 1's hold on `w1` expired on Tuesday 2026-10-13, when member 1 places a hold on `w1` on Tuesday 2026-11-03, then the reply is 201.

### R12. A failed run changes nothing, and the job can be called again
Each run is one transaction. If the run fails part way, every change from that run is rolled back, and calling the job again completes the work.
Source: architecture.md, Scheduled work ("A job can be called again after a failure") and "Each request runs in one transaction"
Example: given two ready holds are due and the run fails after expiring the first one, when the failure rolls back and the job is called again, then both holds are `expired` and the reply is `{"expired": 2}`.

### R13. A hold expires once
An expired hold is not `ready`, so no later run expires it again, and it produces no second message.
Source: intent.md, Rules and limits, bullet 3 (only ready holds expire). This is derived from bullet 3, not stated separately in the intent.
Example: given member 1's hold expired in the run on Tuesday 2026-10-13, when the job runs again that day, then the reply is `{"expired": 0}` and member 1 gets no second message.

### R14. The job finishes within ten minutes
A run of the job finishes within ten minutes.
Source: operations.md, rule 1
Example: given 10,000 ready holds that are all due (a test size, not a volume figure from the docs), when the job runs, then it finishes in under 10 minutes. The real volume is Open question 11.

### R15. The job does not depend on another job
The job works correctly when no other job has run, including when earlier days' runs were skipped.
Source: operations.md, rule 3
Example: given the job did not run on Tuesday 2026-10-13 and member 1's hold was due that day, when the job runs on Wednesday 2026-10-14, then member 1's hold is `expired` and the reply is `{"expired": 1}`.

### R16. Member messages carry no title or author
The message in R9 never contains a title or an author. It says the count of items, for example "1 item", never the title.
Source: privacy.md, rule 4 (outbox messages go out by post, text and email, where others may see them)
Example: given member 1's hold on `w1` expires on Tuesday 2026-10-13, when the outbox row for member 1 is read, then its body says "1 item" and contains neither the title nor the author of `w1`.

### R17. Dates are YYYY-MM-DD
Any date this change stores or returns is written as `YYYY-MM-DD`. Any timestamp is ISO 8601 in UTC with a `Z`.
Source: api.md, rule 4
Example: given member 1's hold expires on the run of Tuesday 2026-10-13, when the expiry date is stored, then it is stored as `2026-10-13` and not as a timestamp.

### R18. The application log holds no name, email or card number
The job's application log lines never contain a member's name, email or card number. Member ids are allowed.
Source: privacy.md, rule 2
Example: given member 1 is named "Asha Rao" with card number `C00001`, when the job expires member 1's hold, then no application log line contains "Asha Rao", her email or `C00001`, and a line may contain the member id 1.

### R19. Logs and audit never put a title next to a member id
No application log line and no audit entry written by this change holds a title, an author or a work id together with a member id.
Source: privacy.md, rule 3
Example: given member 1's hold on `w1` expires, when the run finishes, then no application log line or audit row contains both member id 1 and work id `w1`.

### R20. Refused placements write no audit entry
When a staff-placed hold is refused (R10), nothing is written to the audit log.
Source: audit.md, rule 4
Example: given staff s1 places a hold for member 1 on `w1` during the 14 days after expiry, when the placement is refused, then the reply is 409 and the audit log gains no row.

### R21. Format of an audit entry for an expired hold
If an audit entry is written for an expired hold (Open question 6 decides whether one is written), it names the staff id that caused it, the action, the kind `hold`, the hold's id, and no reason. The entry is written in the same transaction as the change.
Source: audit.md, rules 1 and 2 (applies only if an entry is written; whether it is written is open, see Open question 6)
Example: given staff s1 runs the job by hand and it expires hold 9, when the run finishes and an entry is written, then the entry has staff id `s1`, kind `hold`, entity id 9, and no reason.

### R22. Errors use the standard body
Every refusal this change returns (R2's 403, R10's 409) uses the standard error body: `{"error": {"code": "...", "message": "..."}}`, raised as `errors.Problem`.
Source: api.md, rule 1
Example: given member 1 is blocked by R10, when member 1 places a hold on `w1` on Tuesday 2026-10-20, then the reply is 409 and the body is `{"error": {"code": <code>, "message": <text>}}`.

## Design notes

**Sources and reading.** Intent "Rules and limits" bullets are unnumbered, so they are cited by position (bullets 1 to 10). Example dates use the reading in Open question 1: the day a hold becomes ready is day 1. Under the other reading every expiry date moves one open day later. The examples use the 2026-10 calendar, where Monday is 2026-10-05 and Sunday is a closed day.

**Modules that change, and why.**
- `lendline/holds.py`: the expiry rule lives here, in the module that owns holds (architecture: "business rules live here"). It adds one function that the route calls, the walk over open days from `ready_on`, the 14-day check in `place`, and the expired-member message.
- `lendline/app.py`: one thin route, `POST /jobs/expire-holds`, which requires a staff caller, calls the holds function and returns its count. It contains no business logic.
- `lendline/migrations/002_*.sql`: a new numbered migration. The `holds` table records `status` and `ready_on` but no expiry date, and the 14 days in R10 count from expiry. The migration adds a date column for it (as `YYYY-MM-DD`). The `CHECK` constraint already allows `expired`, so no status change is needed.
- `lendline/copies.py` and `outbox.py`: used as they are. No change.
- `lendline/config.py`: used as they are (`hold_ready_days`, `is_open`). No change.

**Reuse.** `holds.shelve(copy_id)` already does what R7 and R8 need: it gives the copy to the next waiting hold with `ready_on` set to today and sends that member the ready message, or sets the copy `available`. `cancel()` already follows this pattern for a ready hold. The expiry should set the hold to `expired` first, so that `next_waiting` cannot pick it, then call `shelve`.

**Keep copy and hold in step.** `loans.borrow` assumes that a copy with status `on_hold_shelf` has a `ready` hold (`hold["member_id"]` fails on `None`). The expiry must therefore never leave a copy `on_hold_shelf` without a ready hold. Going through `shelve` in the same step ensures this.

**Clock.** Use `ctx.clock` only (architecture: the clock is "the only place that reads the time"). Tests can then move time with `FixedClock` and `Library.advance`.

**Transactions and logs.** `App.handle` already wraps each route in one transaction (R12). Logs record counts and member ids only.

**Scan.** The job scans for `ready` holds. The existing index is on `(work_id, status, id)`, which does not serve a scan by status alone. Whether to add an index for the job is a choice for the implementer, weighed against R14.

**Routes and lists not affected.** `GET /members/{id}/holds` lists only `waiting` and `ready` holds (`OPEN` in `holds.py`), so an expired hold does not appear there. The change does not alter that list. Lists are not otherwise involved (api.md, rule 5 does not apply).

**Policies checked and not applied.**
- `catalogue.md`: the job and the messages never look up titles, so the catalogue is not called.
- `privacy.md`, rule 1: the change adds no read path. Expired holds are not shown to anyone.
- `api.md`, rules 3 (money) and 5 (lists): not involved.
- `audit.md`, rules 1 to 3 and `operations.md`, rule 2: conflict over audit entries for the job. See Open question 6. Only rule 4 and R21 are written as requirements.

**Status codes.** The job's success reply is 200, the default for non-create routes in `app.py`. The ticket does not say otherwise.

## Out of scope

The requester has ruled nothing out (intent.md, Out of scope). The following are left out because the ticket and intent do not ask for them:
- Sending messages. The outbox queues them and the mail service sends (architecture.md, `outbox.py`).
- Changing the wording of the existing `hold_ready` message, or the existing 7-day wording in it.
- Changing the existing ready-hold flow (`place`, `shelve`, `cancel`, `borrow`) beyond what R7 to R10 need.
- Showing expired holds in member lists.
- Catalogue lookups, and any change to `config.py` values.

## Open questions

1. **Counting the 7 days.** Intent says "kept for 7 days, counted from the day it became ready", and does not say whether the ready day itself is day 1. With the ready day as day 1, a hold ready Monday 2026-10-05 expires Tuesday 2026-10-13. If the ready day is not counted, it expires Wednesday 2026-10-14. The same question arises when the ready day is a closed day (a copy returned on a Sunday). The examples here use the first reading.
2. **Which day.** The code uses the UTC date (`clock.today()`), and the job runs at 07:00 UTC. The intent does not say whose day counts (UTC, or the library's local day). Is UTC the answer?
3. **Message to the expired member.** Intent says the member "is told", and the requester does not know what the message says or its kind (intent, Open questions, 1). R16 limits the content, but not the wording or the kind.
4. **Message order.** When a copy goes to the next member, do the "expired" message and the next member's "ready" message go out in a set order, and on the same day? (intent, Open questions, 2)
5. **14-day block.** Do the 14 days start on the expiry day or another day? Are closed days skipped, as they are for the 7 days? (intent, Open questions, 3) R10 and R11 use 2026-10-13 as the expiry day and two dates well inside and well outside the window, so they hold under either answer.
6. **Audit for the job.** Three sources conflict. `audit.md` rule 3 says "scheduled jobs don't write audit entries". `operations.md` rule 2 says a scheduled job that changes a member's records "writes one audit entry for each record it changes". Expiring a hold changes a member's holds, and `audit.md` rule 1 covers staff changes to holds. No rule says which wins. Also undecided: whether a run by hand by staff is a staff change under `audit.md` rule 1. R21 applies only if the answer is "write one". Which policy applies, and should the owners of the two policies be asked?
7. **Who may run the job.** Only the daily scheduled run, or staff by hand too? (intent, Open questions, 4) R2 settles only that a member cannot run it.
8. **Double runs and failure.** Intent asks what happens when the job runs twice in one day or stops half way (intent, Open questions, 5). R12 and R13 follow from `architecture.md`, but the requester has not confirmed them.
9. **Things that stop a ready hold expiring.** Does an unpaid balance (`fines.balance_cents`), or a copy marked `missing`, stop a ready hold from expiring? (intent, Open questions, 6) Under the intent, nothing stops expiry today.
10. **Existing holds at go-live.** Do holds already `ready` when this change goes live get the same treatment, with their `ready_on` dates counted by R4? (intent, Open questions, 7)
11. **Run volume.** How many ready holds does one run have to handle? R14 needs this number to be checked. The docs do not give it.
12. **Expiry on a closed day.** If the expiry day (R6) is a closed day such as Sunday, does the hold expire that day, or on the next open day? R6 read literally says that day.
13. **Schedule.** `architecture.md` says cron calls the job daily at 07:00 UTC. The repository has no cron entry. Is setting up that schedule part of this change, or is it operations' job?
