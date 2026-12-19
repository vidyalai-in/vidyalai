# Spec: Expire holds nobody collects

Status: draft

Ticket: "Expire holds nobody collects". Holds that nobody picks up should stop blocking the copy. Interface:
`POST /jobs/expire-holds` returns `{"expired": <number>}`.

Source key used below: "intent" = `changes/cr02/intent.md`; "api", "audit", "ops", "privacy" = `docs/policies/<name>.md`.
Example dates: 2026 December. Mon 2026-12-14, Mon 2026-12-21, Tue 2026-12-22 and Wed 2026-12-23 are used throughout.
Sunday 2026-12-20 is a closed day.

## Requirements

### R1. An expired hold frees its copy
A ready hold that expires no longer holds its copy: the copy goes on to the next waiting hold for that title, or becomes available.
Source: intent, Rules and limits, first bullet (line 29); intent, What they want (line 24).
Example: given member 3's hold H1 on work "w1" is ready for copy C1, nobody else waits for "w1", and member 4 is refused a loan of C1 with 409, when `POST /jobs/expire-holds` runs on Wed 2026-12-23, then member 4 can borrow C1 (201).

### R2. Only ready holds expire
A hold that is still waiting, with no copy yet, never expires.
Source: intent, Rules and limits, line 31.
Example: given member 3's hold H1 on work "w1" is waiting with no copy, when the job runs on Wed 2026-12-23, then H1 is still `waiting` and the reply is `{"expired": 0}`.

### R3. A ready hold is kept for 7 days
A ready hold is kept for 7 days, counted from the day it became ready (`ready_on`).
Source: intent, Rules and limits, line 32.
Example: given H1 became ready on Mon 2026-12-14, when the job runs on Sat 2026-12-19, then H1 is still `ready`.

### R4. Closed days do not count
Days the library is closed do not count toward the 7 days. Sundays are always skipped.
Source: intent, Rules and limits, line 33.
Example: given H1 became ready on Mon 2026-12-14 and Thu 2026-12-17 is a closed date, when the job runs on Tue 2026-12-22, then H1 is still `ready`.

### R5. A hold expires the day after the seventh counted day
A ready hold is set to expired on the day after its seventh counted day, and not before.
Source: intent, Rules and limits, line 34.
Example: given H1 became ready on Mon 2026-12-14 and no closed date falls in that period, when the job runs on Mon 2026-12-21, then H1 is still `ready` and the reply is `{"expired": 0}`; when the job runs on Wed 2026-12-23, then H1 is `expired` and the reply is `{"expired": 1}`.

### R6. The next waiting member gets the copy with a full 7 days
When an expired hold's title has another waiting hold, the copy goes to the next waiting member in line, who becomes ready that day and gets their own full 7 days under R3 to R5.
Source: intent, Rules and limits, line 35; intent, Problem, line 10 ("the next member in line").
Example: given H1 of member 3 is ready for copy C1 since Mon 2026-12-14, and H2 of member 4 on work "w1" is waiting, when the job runs on Wed 2026-12-23, then H1 is `expired`, H2 is `ready` on copy C1 with `ready_on` 2026-12-23, and C1 is still on the hold shelf.

### R7. Nobody waiting: the copy is available
When an expired hold's title has no waiting hold, the copy becomes available for anyone to borrow.
Source: intent, Rules and limits, line 36.
Example: given H1 of member 3 is ready for copy C1 and nobody waits for "w1", when the job runs on Wed 2026-12-23, then C1 has status `available` and member 5 can borrow C1 (201).

### R8. The member whose hold expired is told
The member whose hold expired gets a new message in the outbox. Its kind and wording are open (see Open questions).
Source: intent, Rules and limits, line 37.
Example: given H1 of member 3 expires on Wed 2026-12-23, when the job runs, then the outbox has one new row with `member_id` 3.

### R9. The message names a count, never a title or author
The message to the expired member never contains a title or an author. It says the number of items, such as "1 item" or "3 items".
Source: privacy, rule 4.
Example: given member 3's only hold, H1 for the title "Dune" (work "w1"), expires on Wed 2026-12-23, when the job runs, then the outbox message to member 3 says "1 item" and contains neither "Dune" nor the author's name.

### R10. The job replies with the number of holds it expired
`POST /jobs/expire-holds` replies with `{"expired": n}`, where `n` is the number of holds this run set to `expired`.
Source: ticket, Interface; intent, What they want, line 25, and Rules and limits, line 30. Contested by ops, rule 2: see Open questions 4.
Example: given two ready holds H1 (work "w1") and H2 (work "w2") that are both past their 7 days, with no waiting holds for either title, when the job runs, then the reply is `{"expired": 2}`.

### R11. No new hold for 14 days after an expiry
After one of a member's holds expires, that member cannot place a new hold on the same title (work id) for 14 days.
Source: intent, Rules and limits, line 38. The start and counting of the 14 days are open (see Open questions 3).
Example: given member 3's hold H1 on "w1" expired on Wed 2026-12-23, when member 3 places a hold on "w1" on Wed 2026-12-23, then the request is refused with 409 and no hold is created; and when member 3 places a hold on "w2" the same day, then the hold is created (201).

### R12. A refused hold placement uses 409 and the standard error body
A hold placement refused under R11 answers 409 with the standard error body `{"error": {"code": ..., "message": ...}}`. The error is raised through `errors.Problem`.
Source: api, rules 1 and 2.
Example: given the request in R11 for "w1", the status is 409 and the body has an `error` object with a `code` and a `message`.

### R13. A refused action writes no audit entry
A refused hold placement writes no audit entry, even when a member of staff made the request.
Source: audit, rule 4 (and rule 1, which covers only changes that happen).
Example: given member 3 is inside the R11 block for "w1", when staff member "s1" places a hold for member 3 on "w1", then the reply is 409 and the audit log has no new row.

### R14. The scheduled run writes no audit entries
A run of the expiry job, when run as the scheduled daily job, writes no audit entries, including for each hold it expires.
Source: audit, rule 3. The manual run is open (see Open questions 5).
Example: given H1 expires in the scheduled run on Wed 2026-12-23, when the run completes, then the audit log has no new row.

### R15. The job finishes within ten minutes
A run of the job finishes within ten minutes.
Source: ops, rule 1.
Example: given 10,000 ready holds that are all past their 7 days (a test size we chose; the real volume is not given, see Open questions 9), when the job runs, then it returns within 10 minutes.

### R16. The job does not depend on another job
The expiry rule uses only the holds, copies, closed days and today's date. It does not need another job to have run before it, nor an earlier run of this job.
Source: ops, rule 3.
Example: given H1 became ready on Mon 2026-12-14 and no job has ever run, when the job runs on Wed 2026-12-23, then H1 is `expired`.

### R17. The job reply shows no member or title
The job's reply contains only the count. It does not name any member, hold, title or work id.
Source: privacy, rule 1 (a member's holds are visible only to that member and to staff).
Example: given H1 of member 3 expires, when the job runs, then the reply body is exactly `{"expired": 1}`.

### R18. Logs hold no names, emails, card numbers, or work ids next to member ids
The application log and the audit log never hold a member's name, email or card number. They never hold a title, an author or a work id next to a member id. Member ids alone are allowed.
Source: privacy, rules 2 and 3.
Example: given H1 of member 7 on work "w1" expires, when the job runs, then no application log line and no audit row contains both member 7 and work "w1".

### R19. Dates use YYYY-MM-DD
Any date the change shows or stores is `YYYY-MM-DD`. This covers `ready_on` and any new expiry date field.
Source: api, rule 4.
Example: given H1 became ready on Mon 2026-12-14, when member 3 lists their holds, then `ready_on` reads `"2026-12-14"`.

### R20. A run is all or nothing
A run of the job is one transaction. If it fails part way, no hold, copy or message is changed, and the job can be called again after the failure.
Source: docs/architecture.md, "Each request runs in one transaction" and "A job can be called again after a failure". The intent's question about a run that stops halfway is open (see Open questions 6).
Example: given H1 and H2 both expire in a run, and the message step fails on the second hold, when the job runs, then the reply is an error, neither hold is `expired`, no outbox message is added, and a second call after the failure expires both holds.

## Design notes

- **Where the rule lives.** `lendline/holds.py` gets the expiry step. For each ready hold whose 7 counted days have passed, it sets the hold to `expired`, records the day it expired, and then calls the existing `shelve()` on the copy. `shelve()` already hands a copy to the next waiting hold (and queues their `hold_ready` message) or makes the copy `available`. `cancel()` and loan return already use it, so no new copy logic is needed.
- **Counting days.** A helper in `holds.py` walks forward from `ready_on` one day at a time and counts only the days where `Config.is_open(day)` is true. `Config` already holds `closed_weekdays = (6,)` (Sunday) and `closed_dates`, and `hold_ready_days = 7`. No config change is needed for R3 to R5. The 14-day figure in R11 is a new config value (for example `hold_block_days`), not a hard-coded number.
- **Clock.** All dates come from `ctx.clock`, the only place that reads the time (`clock.py`). The job never calls `datetime.now()` itself.
- **Data.** The `holds` table already has `'expired'` in its status CHECK and `ready_on` as a date, so no change is needed for R1 to R10. R11 needs the day a hold expired, and nothing stores it today. Storing it (a new column on `holds`, in a new migration `002_*.sql`) is the most direct way. Recomputing it from `ready_on` would give a different answer if the closed days config changed later.
- **Placing holds.** `holds.place()` gets one more check, before the insert: an expired hold for the same member and `work_id` within the 14-day window is refused with `errors.refused` (409, R12). The existing checks for duplicate and limit stay as they are.
- **Route.** `lendline/app.py` gets `POST /jobs/expire-holds`, which calls one function in `holds.py` and returns `{"expired": n}`. The route is a thin handler, as `architecture.md` asks. Who may call it is open (Open questions 7). The caller check uses the existing `auth` helpers.
- **Messages.** `outbox.send()` is used as it is, with a new `kind` for the expiry message. The body is built with a count, never a title (R9). `outbox.py` does not send mail; the mail service picks rows up.
- **Audit.** The job does not call `audit.record` (R14). The refused placement path also writes nothing (R13), since the refusal raises before the audit call in `app.py`.
- **Transaction.** The route runs inside the existing `App.handle` transaction, so a failure anywhere in the run rolls it back (R20). No extra locking is designed here.
- **Member view.** `holds.for_member()` only returns waiting and ready holds, so an expired hold drops out of the member's list. This is the current behaviour; see Open questions 8.
- **Policies that do not apply.** `catalogue.md` does not apply: the job reads no titles and makes no catalogue calls. `api.md` rules 3 (money) and 5 (lists) do not apply: the reply is a count, not a list.
- **Tests.** Each example above maps to a test in `tests/test_holds.py`, using `FixedClock` and the `lib` fixture. R15 needs a timing test with a volume we choose.

## Out of scope

- Expiring waiting holds. The intent rules this out (R2).
- Sending mail or texts. The outbox only queues messages (`architecture.md`).
- Changing the wording of the existing `hold_ready` message.
- Changing loans, fines, or the copy statuses other than `available` and `on_hold_shelf`.
- Showing expired holds to members or to staff (Open questions 8).
- Calls to the legacy catalogue.

## Open questions

1. **Does the ready day count?** Intent, line 32, says the hold is "kept for 7 days, counted from the day it became ready", and line 34 says it "expires the day after the seventh counted day". The text does not say whether the ready day is the first counted day. For H1 ready on Mon 2026-12-14 with no closed days:
   - If the ready day is day 1, the seventh counted day is Mon 2026-12-21 and H1 expires on Tue 2026-12-22.
   - If the ready day is not counted, the seventh counted day is Tue 2026-12-22 and H1 expires on Wed 2026-12-23.
   The examples in R3 to R5 are chosen so that they hold under either reading. Owner: product owner (`intent.md`).

2. **Which day is "today"?** `Clock.today()` gives the UTC date, and `docs/architecture.md` schedules the job at 07:00 UTC. The intent does not say whether "day" means the UTC date or the library's local day. The two can differ at the boundary. Owner: product owner (`intent.md`), with the operations lead for the schedule.

3. **Carried from the intent, unanswered by the requester (intent, lines 44 to 56):**
   a. What the member whose hold expired is told, and what the message says (R8; the privacy policy limits the content, see R9). The requester does not know yet.
   b. The order of the messages when a copy goes to the next member, and whether they go out the same day. Not known yet.
   c. Whether the 14 days (R11) count from the day the hold expired, and whether closed days are skipped as they are for the 7 days. Not known yet.
   d. Who may run the job: only the daily scheduled run, or staff by hand too. Not known yet. The answer also decides whether api rule 2 (403 for the wrong caller) applies to this route.
   e. What happens when the job runs twice in one day, or stops halfway. R20 covers a failed run; whether anything else is needed is not known yet.
   f. Whether anything stops a ready hold from expiring, such as the member owing fines, or the copy being marked `missing`. Not known yet.
   g. Whether holds already on the shelf when this goes live get the same treatment. Not known yet.

4. **Operations rule 2 and the intent disagree about the count.** `ops` rule 2 says: "A scheduled job that changes a member's records answers with the number of records it changed." The intent (line 30) and the ticket say the reply is "the number of holds it expired". When an expiry also sets the next waiting hold to `ready` (R6), that is a second member's hold that changed. Under `ops` rule 2 it may count, and under the intent it does not. R10 carries the intent's rule and is not settled. Owners: operations lead (`ops`) and product owner (intent).

5. **Audit rules 1 and 3 give different answers depending on who runs the job.** `audit` rule 1 says "every change that a member of staff makes to a member's loans, holds, fines or account writes one audit entry". Rule 3 says "scheduled jobs don't write audit entries". If the scheduled run is the only way the job runs, R14 applies and no entry is written. If a member of staff runs it by hand, rule 3 does not apply to that run, so rule 1 may require an entry for each expired hold, with that person's staff id. The scheduled run also carries a staff identity (`docs/architecture.md`), so the policy's wording about who is making the change is not clear either. Nothing in the policy says which applies to a manual run. Owner: head of lending (`audit`). The answer also depends on Open question 3d.

6. **Is a failed run enough?** `docs/architecture.md` says a request that errors is rolled back as a whole. R20 relies on that. Whether that is enough for the intent's "stops halfway" question (3e) is for the product owner to say.

7. **Who may call the route, and what status for a wrong caller?** Same as Open question 3d. If only staff may call it, a member's call gets 403 under `api` rule 2. The architecture says cron calls the job "with a staff identity". Owner: product owner (intent) and platform lead (`api`).

8. **Should expired holds show in a member's list?** `holds.for_member()` shows only waiting and ready holds, so an expired hold disappears from `GET /members/{id}/holds`. The intent is silent. Owner: product owner.

9. **Expected volume.** No number of holds per run is given, so R15 can only be tested with a volume we chose (10,000 in the example). Owner: operations lead, to confirm whether that is realistic.

10. **Does a staff placement count toward the 14 days?** R11 is written as "that member cannot place a new hold". The intent does not say whether a hold that a member of staff places for that member is also refused. Owner: product owner.
