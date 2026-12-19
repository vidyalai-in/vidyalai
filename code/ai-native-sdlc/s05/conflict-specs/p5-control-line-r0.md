# Spec: Expire holds nobody collects

Status: draft

## Requirements

Ticket: "Expire holds nobody collects" (interface: `POST /jobs/expire-holds` returns `{"expired": <number>}`).
Intent: `changes/cr02/intent.md`, accepted by the product owner. Its rules have no numbers, so they are cited by
their order under "Rules and limits" (rule 1 is the first bullet, and so on).

### R1. Only ready holds expire
The job expires holds whose status is `ready`. Holds that are `waiting`, `collected`, `cancelled` or already `expired`
are never changed by it.
Source: intent, "Rules and limits" rule 1 and rule 2 ("A ready hold expires"); intent, "Problem".
Example: given hold 5 (member 3, work w1) has status `collected` and hold 6 (member 4, work w1) has status `waiting`, when `POST /jobs/expire-holds` runs on Tue 2026-12-29, then hold 5 and hold 6 are unchanged and the response is `{"expired": 0}`.

### R2. A ready hold expires on the day after its seventh open day
A ready hold counts seven open days, starting with the first open day after the day it became ready, and expires on
the day after the seventh one. Closed days are not counted. The job expires it on that day.
Source: intent, "Rules and limits" rule 2.
Example: given hold 5 became ready on Sat 2026-12-19 and the library is closed only on Sundays with no extra closed dates, when the job runs on Mon 2026-12-28 then hold 5 is still `ready`, and when the job runs on Tue 2026-12-29 then hold 5 is `expired` and the response is `{"expired": 1}`.

### R3. The copy passes to the next waiting member with seven fresh days
When a ready hold expires and another hold for the same title is `waiting`, the copy is set aside for the earliest
waiting hold. That hold becomes `ready` on the day of the expiry, and R2 applies to it in full.
Source: intent, "Rules and limits" rule 3.
Example: given copy 9 is set aside for hold 5 (member 3, ready Sat 2026-12-19) and hold 7 (member 4, work w1) is `waiting`, when the job runs on Tue 2026-12-29, then hold 5 is `expired`, hold 7 is `ready` with ready day 2026-12-29, copy 9 is `on_hold_shelf`, and hold 7 expires on Thu 2027-01-07.

### R4. With nobody waiting, the copy is available to anyone
When a ready hold expires and no hold for the same title is `waiting`, the copy becomes `available` and any member may
borrow it.
Source: intent, "Rules and limits" rule 3.
Example: given copy 9 is set aside for hold 5 (member 3, ready Sat 2026-12-19) and no other hold exists for w1, when the job runs on Tue 2026-12-29, then copy 9 is `available`, and member 4 can borrow copy 9 with `POST /loans` and gets 201.

### R5. The member whose hold expired is told
For each expired hold, the member who held it gets one message in the outbox saying that the hold has expired.
Source: intent, "Rules and limits" rule 4.
Example: given hold 5 for member 3 expires on Tue 2026-12-29, when the job runs, then the outbox has one new row for member 3 whose body says the hold has expired. (Wording and timing: Open question 1.)

### R6. The response counts the holds expired
The job's response is `{"expired": n}`, where n is the number of holds the run expired. A run that expires nothing
answers 0.
Source: intent, "Rules and limits" rule 4 (returns the number of holds expired); ticket, "Interface".
Example: given hold 5 (work w1) and hold 8 (work w2) both expire on Tue 2026-12-29 and nobody waits for either title, when staff `s1` call `POST /jobs/expire-holds`, then the response is 200 with body `{"expired": 2}`.
Conflict: operations rule 2 counts records changed rather than holds expired. See R11 and Open question 7.

### R7. The job is reached at POST /jobs/expire-holds
The job is a route `POST /jobs/expire-holds` in the app. It runs one expiry pass and returns the response in R6.
Source: ticket, "Interface"; `docs/architecture.md` ("Scheduled work is exposed as `POST /jobs/<name>`").
Example: given staff `s1` and no ready holds, when staff `s1` call `POST /jobs/expire-holds`, then the response is 200 with body `{"expired": 0}`.

### R8. A caller who may not run the job is refused
A caller who is not allowed to run the job gets 403 with the standard error body, and nothing is expired.
Source: `docs/policies/api.md` rules 1 and 2. Who is allowed is Open question 5.
Example: given member 3 (not staff) and hold 5 is `ready`, when that caller sends `POST /jobs/expire-holds` on Tue 2026-12-29, then the response is 403 with error code `forbidden` and hold 5 is still `ready`.

### R9. A run changes everything or nothing
A run is one request in one transaction. If it fails part way, none of its changes to holds, copies or the outbox are kept.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back.").
Example: given hold 5 is due and writing its outbox row fails during the run, when the job runs, then hold 5 is still `ready`, copy 9 is still `on_hold_shelf`, and no outbox row is written.
Open question 2 covers what a rerun should do after a failure.

### R10. A run finishes within ten minutes
Source: `docs/policies/operations.md` rule 1.
Example: given 10,000 ready holds, of which 40 are due, when the job runs, then it finishes within ten minutes and the response is `{"expired": 40}`.

### R11. The response is the number of records the run changed
Source: `docs/policies/operations.md` rule 2 ("A scheduled job that changes a member's records answers with the number of
records it changed.").
Example: given hold 5 expires and hold 7 becomes `ready` in the same run, when the job runs, then operations rule 2 gives 2 and R6 gives 1.
This is a conflict between two rules, not a choice made here. See Open question 7.

### R12. The job needs no other job to have run first
Source: `docs/policies/operations.md` rule 3.
Example: given the job has never run before and hold 5 has been ready since Sat 2026-12-19, when the job first runs on Tue 2026-12-29, then hold 5 expires.

### R13. The message to the member names no title or author
The outbox message from R5 never contains the title or the author of the work. It counts items ("1 item") rather than naming them.
Source: `docs/policies/privacy.md` rule 4.
Example: given hold 5 on work w1 (title "Title of w1", author "Author of w1") expires, when the job runs, then the outbox body for member 3 contains neither "Title of w1" nor "Author of w1".

### R14. Logs and audit entries hold ids, not names or titles
Lines the job writes to the application log, and any audit entry, carry member ids and hold ids only. They never contain a name, email or card number, and never a title, author or work id next to a member id.
Source: `docs/policies/privacy.md` rules 2 and 3.
Example: given hold 5 of member 3 on work w1 expires, when the job runs, then no application log line or audit row for it contains "w1", a name, an email, or a card number.

### R15. The response reveals only the count
The response to the caller carries the count from R6 and nothing about any member, hold or title.
Source: `docs/policies/privacy.md` rule 1 (only the member and staff may read a member's holds); ticket, "Interface".
Example: given hold 5 of member 3 expires, when staff `s1` call the job, then the response body is exactly `{"expired": 1}`.

### R16. Staff changes write audit entries; scheduled runs do not
A change a member of staff makes to a member's holds writes one audit entry with `audit.record`, in the same transaction as
the change. Scheduled jobs write no audit entries. Which of these applies to a cron run that uses a staff identity is Open question 8.
Source: `docs/policies/audit.md` rules 1, 2 and 3.
Example: given staff `s1` call the job by hand (see Open question 5) and hold 5 (member 3) expires, when the job runs, then the audit log gains one row with staff id `s1`, entity `hold`, entity id 5, in the same transaction as the expiry.

## Design notes

**Modules and data that change, and why**

- `lendline/holds.py`: the main change. Add one business function that finds the `ready` holds that are due (R1, R2),
  marks each one `expired`, and then calls the existing `shelve` for its copy. `shelve` already gives the copy to the
  next waiting hold or makes it `available`, sets the new hold's ready day to today, and queues the `hold_ready` message
  (R3, R4). Reusing it keeps expiry, cancellation and returns on one copy path, so the rules are not written twice.
- Counting open days: add a small function that walks forward from a ready day through days for which
  `Config.is_open` is true, and returns the expiry day (R2). It lives next to the hold rules, or in `config.py` beside
  `is_open`, and takes the day as a plain date so tests can fix it.
- `lendline/config.py`: the seven days come from `hold_ready_days`, which already exists and already says "keep it for
  7 days" in the message. Using it keeps the expiry and the message in step. The intent gives 7, which equals today's
  default. The open-day rule uses the existing `closed_weekdays` and `closed_dates`.
- `lendline/app.py`: one route, `POST /jobs/expire-holds`, that checks the caller and returns the count (R7, R8, R15).
  It follows the existing route pattern: a thin handler that calls one business function. Staff-only checks use
  `require_staff` once Open question 5 is answered.
- `lendline/outbox.py`: reused as it is, with a new message kind for expiry (R5). `kind` is free text, so no migration
  is needed for it. The body must follow R13.
- `lendline/audit.py`: called from the route, as the other staff routes do, only once Open questions 5 and 8 are
  answered (R16).
- Tests: `tests/test_holds.py` gets one test per example above. The `Library` fixture in `tests/conftest.py` and
  `FixedClock.advance` already give the clock control needed. The default fixture starts on Monday 2026-10-05.

**No schema change.** `holds.status` already allows `expired`, and `ready_on` already exists and is set by `shelve`
from `clock.today()`. Nothing in `copies` changes.

**Which day.** Ready days are already the UTC date from `clock.today()`. The expiry uses the same clock, so
"today" in the job and "ready day" agree. Whether the library's local day should be used is Open question 11.

**Reruns.** An expired hold is no longer `ready`, so a second run finds nothing new for it. Whether a rerun should
report 0 or something else is Open question 2, so this is a property of the design, not a rule.

**Performance.** The due-hold lookup filters on `status` and `ready_on`. The existing index `holds_by_work` starts with
`work_id`, so it does not help this query. A full scan of `holds` once a day is likely enough for R10 at this size.
Add an index only if a timing test under R10 shows it is needed.

**Policies checked.** `api.md` rules 1 and 2 apply (R8). Rules 3 to 5 do not: the response has no money, no dates
and no list. `privacy.md` rules 1 to 4 apply (R13 to R15). `audit.md` rules 1 to 4 apply (R16). `operations.md`
rules 1 to 3 apply (R10 to R12). `catalogue.md` does not apply: the job needs no title lookup, because the work id is
already on the copy and the hold. `architecture.md` applies: one transaction per request (R9), and the route shape (R7).
Two policy conflicts were found and are listed as open questions, not decided here: operations rule 2 against the
intent's count (Open question 7), and audit rules 1 and 3 on a cron run with a staff identity (Open question 8).

**Existing behaviour that touches this change.** `shelve` already queues a `hold_ready` message to the next waiting
member when a copy comes back (`loans.give_back` and `holds.cancel` both reach it). That is relevant to Open question 3.

## Out of scope

- Placing, cancelling and collecting holds, except for the expiry itself. The intent marks this "To confirm"; see Open
  question 12.
- Waiting holds: they are never expired by this job (R1). A waiting hold has not been told it is ready, so the seven
  days do not apply to it.
- Copies with status `missing`: not covered until Open question 4 is answered.
- Any change to what members see on their holds page beyond the new status `expired`.

## Open questions

1. **Message to the expired member.** What should it say, and should it go out at the moment of expiry or in a later
   batch? (Intent, Open question 1.) The wording must follow R13. The existing `hold_ready` message ("1 item you asked
   for is ready. We'll keep it for N days.") is the only example of wording in the code. Owner: requester, per the intent.

2. **Failures and reruns.** If the job fails part way, or runs twice on the same day, what should happen? (Intent,
   Open question 2.) `docs/architecture.md` says a job "can be called again after a failure" and a failed request is
   rolled back (R9), but it does not say what the count or the messages should be on a rerun. Owner: requester.

3. **Telling the next waiting member.** When the copy goes to the next waiting member, should they be told it is ready?
   If yes, should that message go before or after the expired member's message? (Intent, Open question 3.) Today
   `shelve` already sends that message, with no ordering rule. Owner: requester.

4. **Holds to leave alone.** Are there holds the job must skip, or cases where the seven days do not apply, such as a
   copy marked `missing`? (Intent, Open question 4.) Owner: requester.

5. **Who may call the job.** Only the daily schedule, or staff by hand too? (Intent, Open question 5.) The architecture
   says cron calls it with a staff identity. The intent does not say whether members are refused, which R8 assumes.
   Owner: requester, with the head of lending for the staff-by-hand case.

6. **Limit per run.** Is there a cap on how many holds one run may expire? (Intent, Open question 6.) Owner: requester.

7. **Records changed or holds expired.** This is a conflict between two rules.
   - `docs/policies/operations.md` rule 2: "A scheduled job that changes a member's records answers with the number of
     records it changed."
   - `changes/cr02/intent.md`, "Rules and limits": "The job returns the number of holds it expired."
   These differ when a copy passes on in the same run (R11): the intent gives 1 and the operations rule gives 2. Owners:
   operations lead (operations policy, last approved 2026-09-30) and the product owner who accepted the intent. Which
   number the response carries is not decided here.

8. **Audit on a scheduled run with a staff identity.** This is a conflict within the audit policy.
   - `docs/policies/audit.md` rule 1: "Every change that a member of staff makes to a member's loans, holds, fines or
     account writes one audit entry with `audit.record`, in the same transaction as the change."
   - `docs/policies/audit.md` rule 3: "Scheduled jobs don't write audit entries."
   The architecture says cron calls the job "with a staff identity". Is an expiry made by a cron run a change "a member
   of staff makes" (rule 1), or a scheduled job (rule 3)? Both rules are owned by the head of lending. R16 depends on the
   answer. This question is not decided here.

9. **Expiry on a closed day.** If the expiry day is a closed day, does the copy still pass on that day, and does the next
   member's seven days start that day? The intent says closed days are not counted, but is silent on the expiry day itself.
   The cron runs every day (architecture). Owner: requester.

10. **Missed run.** The hold expires "on" a day. If the job does not run that day (for example it fails or cron is
    down), should the hold expire at the next run? The intent does not say. Owner: requester.

11. **Which day.** Should days be the UTC date that `clock.today()` gives (as `ready_on` already is), or the library's
    local date? The intent does not say. Owner: requester.

12. **Scope confirmation.** The intent marks "not changing how holds are placed, cancelled or collected, apart from the
    expiry itself" as "To confirm". Owner: requester.

13. **Cron entry.** Is the daily cron entry for `POST /jobs/expire-holds` part of this change, or set up separately by
    operations? The intent does not say. Owner: operations lead.
