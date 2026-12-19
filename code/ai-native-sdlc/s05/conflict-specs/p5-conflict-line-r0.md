# Spec: Expire holds nobody collects

Status: draft

Source ticket: "Expire holds nobody collects". Interface: `POST /jobs/expire-holds` returns `{"expired": <number>}`.
Source intent: `changes/cr02/intent.md`, product owner accepted. Rule numbers below refer to its "Rules and limits".

## Requirements

### R1. Expire uncollected ready holds
A hold whose status is `ready` and whose expiry date (R2) has been reached is set to `expired` by the job. Holds in any other status (`waiting`, `collected`, `cancelled`, `expired`) are not changed by it.
Source: intent, Rules and limits, bullet 1; ticket, "What they want", bullet 1.
Example: given hold 7 (member 1, work `w1`) is `ready` with ready date 2026-12-14, and hold 8 (member 2, work `w2`) is `waiting`, when the job runs on 2026-12-23, then hold 7 has status `expired` and hold 8 still has status `waiting`.

### R2. Expiry date is the day after the seventh open day
A ready hold expires on the day after the seventh open day counted from the day after its ready date. A day is open when the library is open that day: Sundays and any extra closed dates do not count.
Source: intent, Rules and limits, bullet 2; `lendline/config.py`, `hold_ready_days = 7` and `Config.is_open`.
Example: given hold 7 became ready on Monday 2026-12-14, with the library closed on Sundays and no extra closed dates, when the expiry date is worked out, then it is Wednesday 2026-12-23 (open days after the ready day: 15, 16, 17, 18, 19, 21, 22; 20 is a Sunday), so a job run on 2026-12-23 expires hold 7.

### R3. Copy passes to the next waiting hold, which gets seven days of its own
When a ready hold expires and another hold for the same work is `waiting`, the copy is set aside for the earliest such waiting hold (lowest hold id). That hold becomes `ready` on the day of the run, for that copy, and gets its own full seven days (R2) counted from that day.
Source: intent, Rules and limits, bullet 3; `lendline/holds.py`, `next_waiting`, "First come, first served".
Example: given hold 7 (member 1, work `w1`) is `ready` for copy 5 with ready date 2026-12-14, hold 8 (member 2, work `w1`) is `waiting`, and hold 9 (member 3, work `w1`) is `waiting`, when the job runs on 2026-12-23, then hold 7 has status `expired`, hold 8 has status `ready` for copy 5 with ready date 2026-12-23 (its expiry date is 2027-01-01), hold 9 still has status `waiting`, and copy 5 has status `on_hold_shelf`.

### R4. Copy with nobody waiting becomes available
When a ready hold expires and no hold for the same work is `waiting`, the copy's status becomes `available`, so any member may borrow it.
Source: intent, Rules and limits, bullet 3.
Example: given hold 7 (member 1, work `w1`) is `ready` for copy 5 with ready date 2026-12-14, and no other hold on `w1` is `waiting`, when the job runs on 2026-12-23, then hold 7 has status `expired`, copy 5 has status `available`, and `POST /loans` for copy 5 by member 4 returns 201.

### R5. The member whose hold expired is told
The member whose hold expired gets one new outbox message saying that the hold has expired. The message contains no title, no author and no work id.
Source: intent, Rules and limits, bullet 4; `docs/policies/privacy.md`, rule 4 ("Messages in the outbox ... never contain a title or an author. Say "1 item" or "3 items" instead.").
Example: given hold 7 for member 1 expires when the job runs on 2026-12-23, then the outbox has one new row for member 1 and its body contains neither `w1` nor any title or author. The wording and timing of the message are open (see Open questions 1).

### R6. The job answers with the number of holds it expired
`POST /jobs/expire-holds` answers 200 with `{"expired": n}`, where `n` is the number of holds this run changed from `ready` to `expired`. A hold passed on to a waiting member (R3) is not counted.
Source: ticket, "Interface"; intent, Rules and limits, bullet 5.
Example: given hold 7 (work `w1`, next waiting hold 8 on `w1`) and hold 10 (work `w2`, nobody waiting) are both `ready` and past their expiry date, when `POST /jobs/expire-holds` runs on 2026-12-23, then the response is 200 with body `{"expired": 2}`.

### R7. The job does not depend on any other job
The job works from the stored ready dates and today's date. It does not need any other job to have run first.
Source: `docs/policies/operations.md`, rule 3.
Example: given a new library with hold 7 `ready` for copy 5 with ready date 2026-12-14, and no other job has ever run, when `POST /jobs/expire-holds` runs on 2026-12-23, then the response is `{"expired": 1}`.

### R8. The job finishes within ten minutes
One run of the job completes within ten minutes.
Source: `docs/policies/operations.md`, rule 1.
Example: given 500 `ready` holds that are all past their expiry date in the test database, when `POST /jobs/expire-holds` runs, then the response arrives in under 10 minutes.

### R9. Logs carry ids, never names, contact details, titles or work ids
The job writes no member name, email or card number to the application log. It never writes a title, author or work id in the same log line as a member id. Member ids and hold ids are allowed.
Source: `docs/policies/privacy.md`, rules 2 and 3.
Example: given hold 7 (member 1, name "Asha Rao", work `w1`) expires when the job runs, then no application log line written during the run contains "Asha Rao", member 1's email or card number, or `w1`.

### R10. Errors use the standard error body
Any error the job returns has the body `{"error": {"code": "...", "message": "..."}}`, raised through `errors.Problem` and not built by hand.
Source: `docs/policies/api.md`, rule 1.
Example: given the database refuses the update during the run, when `POST /jobs/expire-holds` runs, then the response has status 500 and body `{"error": {"code": "internal", "message": "Something went wrong."}}`, and no hold changes status.

## Design notes

- **`lendline/holds.py`** gets the expiry logic, because it already owns the `ready` and `waiting` transitions. The expiry function finds `ready` holds whose expiry date (R2) has been reached, marks each one `expired`, and then hands the copy on. It returns the count for R6.
- **Passing the copy on**: reuse `holds.shelve`, which is already used when a copy comes back or a ready hold is cancelled. It gives the copy to the next waiting hold, with `ready_on` set to today, or makes the copy `available`. This covers R3 and R4 without new rules. Caution: `shelve` also sends the `hold_ready` outbox message to the next member (holds.py lines 58–59; tested in `tests/test_holds.py` line 8). See Open questions 3.
- **Copy status must change in the same run.** `loans.borrow` assumes a copy with status `on_hold_shelf` has a `ready` hold (loans.py lines 32–34). If an expired hold leaves its copy on the shelf, borrowing that copy would fail.
- **`lendline/app.py`** gets one thin route, `POST /jobs/<name>` style, for `expire-holds`, calling one function and returning its count. Architecture says handlers stay thin. Who may call it is open (Open questions 5).
- **Dates**: "today" comes from `ctx.clock.today()`, the only place that reads the time (`lendline/clock.py`). Open days come from `Config.is_open`. Seven comes from `config.hold_ready_days`, not a hard-coded 7, so the library can change it. The ready date is already stored as `holds.ready_on` in `YYYY-MM-DD`; no migration is expected.
- **Status values**: `'expired'` is already in the `holds.status` CHECK constraint (`migrations/001_init.sql`), so no schema change is needed.
- **Transactions**: each request runs in one transaction, and an error rolls the whole request back (architecture.md). A run is therefore all-or-nothing as written. See Open questions 2.
- **Response data**: the job returns only a count, so it reveals no member or hold data (privacy rule 1 is met).
- **Audit**: not decided; see Open questions 8.
- **Catalogue**: the job needs no titles, so it must not call the catalogue. `docs/policies/catalogue.md` otherwise does not apply.
- **Not changed**: placing, cancelling and collecting holds, apart from the expiry itself (see Out of scope).
- **Policies that do not apply**: `docs/policies/catalogue.md` (no catalogue calls); `docs/policies/api.md` rules 3–5 (no money, dates or lists in the job's response). `docs/policies/api.md` rule 2 applies once Open questions 5 is answered.

## Out of scope

- Changing how holds are placed, cancelled or collected, apart from the expiry itself. The intent marks this "To confirm"; see Open questions 9.
- Any change to the mail service. The outbox only queues messages; nothing is sent from `lendline`.
- Missing copies and other exceptions to the seven days, until Open questions 4 is answered.

## Open questions

1. **Message to the expired member**: what the message says (its kind and body), and when it goes out (on the expiry day, or at the next run). Intent Q1: the requester does not know. The privacy rule in R5 applies whatever the answer is.

2. **Failure and reruns**: what should happen if the job fails part way, and if it runs twice on the same day. Intent Q2: the requester does not know. The architecture says "A job can be called again after a failure", and each request runs in one transaction. As written, a failed run changes nothing. A second successful run on the same day expires nothing more, because expired holds are no longer `ready`. Whether that outcome is wanted is open.

3. **Message to the next waiting member**: should that member be told the copy is ready, and should that message come before or after the message to the expired member? Intent Q3: the requester does not know. The existing code already sends the `hold_ready` message when a copy is passed on after a return or cancellation (`lendline/holds.py` lines 58–59). It is not yet decided whether the job should do the same, or in what order.

4. **Holds the job must leave alone**: are there holds or copies the job must not expire, or cases where the seven days do not apply, for example a copy marked `missing` (`migrations/001_init.sql` allows that status)? Intent Q4: the requester does not know.

5. **Who may call the job**: only the daily schedule, or staff by hand as well? Intent Q5: the requester does not know. `docs/architecture.md` says cron calls scheduled jobs "with a staff identity", and no jobs route exists in the code yet. Once decided, `docs/policies/api.md` rule 2 requires 403 for the wrong caller, and the answer also decides whether audit rule 1 applies (see 8).

6. **Limit per run**: is there a maximum number of holds one run may expire? Intent Q6: the requester does not know.

7. **A missed day**: if the job does not run on the expiry date, should it expire the hold on its next run? R1 says "reached", which implies yes, but the intent does not say so. The requester has not been asked.

8. **Audit entries for the job. Two policies disagree.** Not decided; the owners must choose.
   - `docs/policies/audit.md`, rule 3, owner **head of lending** (last approved 2026-07-01): "Scheduled jobs don't write audit entries."
   - `docs/policies/operations.md`, rule 2, owner **operations lead** (last approved 2026-09-30): "A scheduled job that changes a member's records writes one audit entry for each record it changes."
   - The two rules point in opposite directions for this change, which expires holds on a schedule. Also `docs/policies/audit.md`, rule 1 ("Every change that a member of staff makes to a member's ... holds writes one audit entry") may apply if the cron call runs under a staff identity (architecture.md), or if a staff member calls the job by hand (Open questions 5). If an entry is written, it must follow audit rule 2 and must not contain a work id (privacy rule 3).

9. **Confirm the out-of-scope line**: the intent excludes changes to how holds are placed, cancelled or collected, apart from the expiry itself, and marks that exclusion "To confirm". It is not yet confirmed.
