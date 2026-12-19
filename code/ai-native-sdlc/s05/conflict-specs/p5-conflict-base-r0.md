# Spec: Expire holds nobody collects

Status: draft

## Requirements
### R1. Uncollected ready holds expire
A ready hold that nobody collects is expired by the job, so its copy stops being set aside for that member.
Source: ticket "Expire holds nobody collects" (Problem and What they want); intent, Problem and Rules and limits, first bullet.
Example: given member 7 has a ready hold on copy 1 for work "w1" and nobody has collected it, when the job runs on the hold's expiry day (see R2), then the hold's status is `expired` and copy 1 is no longer held for member 7.

### R2. Seven open days from the day after ready
A ready hold expires on the day after its seventh open day, counting open days from the day after `ready_on`; the ready day itself is not counted. A day is open when the library is open on it (closed days are not counted).
Source: intent, Rules and limits, second bullet ("seven days after the day it became ready", "closed days do not count", "expires on the day after the seventh open day").
Example: given hold B became ready on Monday 2027-01-04, with only Sundays closed, when the job runs on Tuesday 2027-01-12 (seventh open day), then B is still `ready`; when the job runs on Wednesday 2027-01-13, then B is `expired` and the response is `{"expired": 1}`.

### R3. The copy goes to the next waiting hold, with a fresh seven days
When a ready hold expires and another hold is waiting for the same work, the copy is set aside for the first waiting hold, which becomes ready on the day of the expiry and gets its own seven open days under R2.
Source: intent, Rules and limits, third bullet ("the copy goes to the next waiting person, who gets their own full seven days").
Example: given hold B is ready on copy 1 (`ready_on` 2027-01-04) and member C's hold for the same work is `waiting`, when the job runs on 2027-01-13, then B is `expired`, C's hold is `ready` on copy 1 with `ready_on` 2027-01-13, copy 1 is still set aside, and C's hold expires on Friday 2027-01-22.

### R4. No one waiting means the copy is available
When a ready hold expires and no other hold is waiting for that work, the copy's status becomes `available`, so any member can borrow it.
Source: intent, Rules and limits, third bullet ("If nobody is waiting, the copy is available again for anyone to borrow").
Example: given hold B is ready on copy 1 with no other hold for the work, when the job runs on the expiry day, then copy 1 is `available`, and member D's `POST /loans` for copy 1 returns 201.

### R5. The expired member is told
When a hold expires, the member who held it gets one message in the outbox saying that the hold has expired.
Source: intent, Rules and limits, fourth bullet ("The member whose hold expired is told that it has expired"). Wording and timing are Open question 1.
Example: given member 7's hold on copy 1 expires in a run, when the run finishes, then the outbox has exactly one new row addressed to member 7 for that hold.

### R6. The job reports how many holds it expired
`POST /jobs/expire-holds` responds with the JSON body `{"expired": N}`, where N is the number of holds that run expired, and 0 when there were none.
Source: ticket, Interface; intent, Rules and limits, fifth bullet.
Example: given two ready holds are due on 2027-01-13 and one ready hold is not yet due, when `POST /jobs/expire-holds` runs on 2027-01-13, then the response body is `{"expired": 2}`.

### R7. The job audits each hold it expires (conflicts with R8)
The job writes one audit entry for each hold it expires. This conflicts with R8 and must not be built until Open question 7 is answered.
Source: docs/policies/operations.md, rule 2 ("A scheduled job that changes a member's records writes one audit entry for each record it changes"). Conflicts with docs/policies/audit.md, rule 3.
Example: given two holds expire in one run, when the run finishes, then the audit log has two new entries, one per hold. (Only if Open question 7 keeps this rule.)

### R8. The scheduled job writes no audit entries (conflicts with R7)
The job, when run as the daily scheduled job, writes no audit entries. This conflicts with R7 and must not be built until Open question 7 is answered.
Source: docs/policies/audit.md, rule 3 ("Scheduled jobs don't write audit entries"). Conflicts with docs/policies/operations.md, rule 2.
Example: given two holds expire in a run started by the daily schedule, when the run finishes, then the audit log has no new entries. (Only if Open question 7 keeps this rule.)

### R9. The job finishes within ten minutes
A run of the job completes within ten minutes.
Source: docs/policies/operations.md, rule 1.
Example: given 500 ready holds are past their expiry day, when `POST /jobs/expire-holds` runs, then it returns `{"expired": 500}` within ten minutes.

### R10. Each run stands alone
Each run expires every ready hold whose expiry day has already passed, whether or not earlier runs happened, so the job does not depend on another job or an earlier run.
Source: docs/policies/operations.md, rule 3 ("A scheduled job doesn't depend on another job having run first"); intent, Rules and limits, second bullet ("expires on the day after the seventh open day").
Example: given hold B became ready on 2027-01-04 and the job did not run on 2027-01-12 or 2027-01-13, when the job runs on 2027-01-20, then B is `expired` and the response is `{"expired": 1}`.

### R11. No member's name, email or card number in the application log
The job never writes a member's name, email or card number to the application log. Member ids are allowed.
Source: docs/policies/privacy.md, rule 2.
Example: given member 7 (name "Asha", card "1234") has a hold that expires in a run, when the run finishes, then no application log line contains "Asha" or "1234", and a log line may contain 7.

### R12. No title or work id next to a member id in any log
The job never writes a title, author or work id on the same log line as a member id, in the application log or the audit log.
Source: docs/policies/privacy.md, rule 3.
Example: given member 7's hold for work "w1" expires in a run, when the run finishes, then no log line contains both "7" and "w1".

### R13. Member messages carry no title or author
The expiry message in the outbox never contains a title or author, and says the count of items instead ("1 item").
Source: docs/policies/privacy.md, rule 4. Exact text is Open question 1.
Example: given member 7's hold for work "w1" with title "Dune" expires in a run, when the run finishes, then the new outbox row for member 7 contains neither "w1" nor "Dune".

### R14. Refusals use the standard error body
When the job refuses a caller, the response status is 403 and the body is `{"error": {"code": ..., "message": ...}}`, built with `errors.Problem`.
Source: docs/policies/api.md, rules 1 and 2. Which callers are refused is Open question 5.
Example: given a request that carries only the header `x-member-id: 7` and no staff identity, when `POST /jobs/expire-holds` is called, then the response status is 403 and the body has an `error` object with `code` and `message`. (Holds if Open question 5 keeps members out.)

## Design notes
- **Where the rule lives.** The expiry rules belong in `holds.py`, which already owns hold states and `shelve()`. The new route goes in `app.py` as a thin handler: check the caller, call one function in `holds.py`, return `{"expired": N}`. This matches `docs/architecture.md`. The route is `POST /jobs/<name>` in the architecture, with name `expire-holds`.
- **Finding the expiry day.** Use the existing `holds.ready_on` column, which `shelve()` already sets from the clock. Walk forward from the day after `ready_on` using `Config.is_open` and `Config.hold_ready_days` (currently 7). Config already holds closed Sundays (`closed_weekdays`) and extra closed dates (`closed_dates`). Nothing in the repo sets `closed_dates`, so it is empty today.
- **Reusing `shelve()` for the next waiting hold.** `shelve()` already does what R3 and R4 need: it gives the copy to `next_waiting(work_id)` and sets `on_hold_shelf`, or sets the copy `available` when nobody waits. It also sets `ready_on` to today and queues a `hold_ready` message to the next member. Whether that message is wanted here is Open question 3.
- **Data.** `holds.status` already allows `expired`, and `ready_on` already exists. No migration is expected. Copy statuses used are `on_hold_shelf` and `available`, both already in the schema.
- **Time.** Read the date only through `ctx.clock`, as `clock.py` requires. `clock.today()` is the UTC date, and the job runs at 07:00 UTC (architecture). See Open question 10.
- **Transactions.** The app wraps each request in one transaction and rolls it back on error (`app.py`, `docs/architecture.md`). A failed run therefore changes nothing. Whether that is what the requester wants is Open question 2.
- **Outbox and audit.** Messages go through `outbox.send`, whose text must follow R13. Audit writes go through `audit.record`, which the job must not call unless Open question 7 says so. The job logs only counts and member ids, per R11 and R12.
- **Success status.** The router returns a plain dict with the app's default success status, so no special status is needed.
- **Policies checked and not applied.** `catalogue.md`: the job makes no catalogue call. `api.md` rules 3 to 5: the job has no money, date-only or list fields in its response. `privacy.md` rule 1: the job reads no member's loans, holds or fines for anyone; its response is a count. Who may call it is still open (Open question 5).
- **Reading of "seven days".** The spec counts open days starting the day after `ready_on`, so the ready day itself does not count. The intent's "seven days after the day it became ready" supports this, but it is the reading taken here.

## Out of scope
- Changing how holds are placed, cancelled or collected, apart from the expiry itself. The intent marks this "to confirm"; see Open question 9.
- Setting up the daily cron entry. The repo has no scheduler; the architecture notes say cron calls the job once a day at 07:00 UTC.
- Calling the legacy catalogue.

## Open questions
1. **Expired-hold message.** What does the message to the member say (wording within R13), and when does it go out? Its kind name is also undecided. The requester does not know (intent Q1).
2. **Partial failure and repeat runs.** If a run fails part way, or runs twice on the same day, what should happen? The architecture rolls back a failed request and says a failed job can be called again. The requester does not know what they want (intent Q2).
3. **Message to the next waiting member.** Should the next waiting member be told the copy is ready? `shelve()` already sends that message on cancellation, so the question is whether expiry does the same, and whether the expiry message to the first member goes before or after it. The requester does not know (intent Q3).
4. **Holds the job must leave alone.** Are there holds to skip, such as holds on a copy marked `missing`, or cases where the seven days do not apply? The requester does not know (intent Q4).
5. **Who may call the job.** Only the daily schedule, or staff by hand too? May a member identity call it at all? The architecture says scheduled jobs run with a staff identity, and no jobs route exists in the code yet. The requester does not know (intent Q5).
6. **Limit per run.** Is there a cap on how many holds one run may expire? The requester does not know (intent Q6).
7. **Audit conflict.** `operations.md` rule 2 requires one audit entry per record a scheduled job changes (R7). `audit.md` rule 3 says scheduled jobs write no audit entries (R8). These cannot both hold. If staff call the job by hand, `audit.md` rule 1 may also apply to that call, which would need the staff id and a reason. Which rule governs, and does a manual call count as a staff change?
8. **Waiting holds.** The intent only talks about ready holds. Should a `waiting` hold ever expire, for example one left too long without a copy? No rule covers it.
9. **Scope of the change.** The intent's Out of scope says placing, cancelling and collecting holds stay as they are, but marks this "to confirm". Does the requester confirm it?
10. **Which day and which closed days.** The job runs at 07:00 UTC and `clock.today()` is the UTC date, but the library's own day and time zone are not stated. The library is closed on Sundays in `Config`, but no source for other closed dates exists in the repo. Which time zone defines the day, and where do closed dates come from?
11. **The expired row.** When a hold expires, should its `copy_id` and `ready_on` stay on the row for history, or be cleared? Nothing says.
