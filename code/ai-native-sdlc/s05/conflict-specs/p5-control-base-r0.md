# Spec: Expire holds nobody collects

Status: draft

Source ticket: "Expire holds nobody collects" with the interface `POST /jobs/expire-holds`, which returns
`{"expired": <number>}`. Source intent: `changes/cr02/intent.md`, accepted by the product owner.

Examples use the default library config (Sundays closed, no extra closed dates) and the test clock. Monday
2026-10-05 is used as the day a hold becomes ready.

## Requirements

### R1. Ready hold expires on the day after its seventh open day
A hold in status `ready` expires on the day after the seventh open day that follows the day it became ready. The
job expires it on that day, not before.
Source: intent, "Rules and limits", bullet 2; `config.py` `hold_ready_days` = 7.
Example: given a hold that became ready on Mon 2026-10-05 for member 2, when the job runs on Wed 2026-10-14, then the
hold's status is `expired` and the reply is `{"expired": 1}`. (On Tue 2026-10-13 the same hold is still `ready`.)

### R2. Closed days do not count toward the seven
Only open days count toward the seven days. Sundays and any extra closed dates in the config are skipped.
Source: intent, "Rules and limits", bullet 2; `config.py` `is_open`, `closed_weekdays`, `closed_dates`.
Example: given a hold that became ready on Sat 2026-10-10, when the job runs on Mon 2026-10-19, then the hold is still
`ready` and the reply is `{"expired": 0}`; when the job runs on Tue 2026-10-20, then the hold is `expired`.

### R3. Copy goes to the next waiting hold, which gets its own seven days
When an expired hold had a copy, and another hold for the same title is `waiting`, the copy goes to the next waiting
hold (the one a returned copy would go to). That hold becomes `ready`, its copy is set aside for it, and its seven days
start on the day of the run.
Source: intent, "Rules and limits", bullet 3.
Example: given hold H1 for member 2 is `ready` on Mon 2026-10-05 with copy C1, and member 4 has a `waiting` hold on the
same title, when the job runs on Wed 2026-10-14, then H1 is `expired`, member 4's hold is `ready` with `ready_on`
2026-10-14, copy C1 is `on_hold_shelf`, and the reply is `{"expired": 1}`.

### R4. Copy is available again when nobody is waiting
When an expired hold had a copy and no other hold for that title is `waiting`, the copy becomes `available` for anyone
to borrow.
Source: intent, "Rules and limits", bullet 3.
Example: given H1 as in R3 and nobody else waiting for that title, when the job runs on Wed 2026-10-14, then copy C1 is
`available`, and member 3 can borrow C1 (the borrow succeeds).

### R5. The member whose hold expired is told it has expired
The member whose hold expired gets a new message in the outbox. Wording and timing are not decided (see Open questions).
Source: intent, "Rules and limits", bullet 4; `outbox.py`.
Example: given H1 as in R3, when the job runs on Wed 2026-10-14, then the outbox gains a new row addressed to member 2.

### R6. The expiry message names no title, author or work id
The message says the count of items, for example "1 item", and never names the title, author or work id.
Source: `docs/policies/privacy.md` rule 4 (outbox messages) and rule 3 (no work ids beside a member id in logs).
Example: given member 2's hold for work w1 expires, when the job runs, then the body of the new outbox row for member 2
contains neither "w1" nor the title or author of w1, and it refers to the item as "1 item".

### R7. The job answers with the number of holds it expired
The job's reply is `{"expired": <n>}`, where `n` is the number of holds the run set to `expired`. A run with nothing due
answers `{"expired": 0}`.
Source: ticket, "Interface" and "What they want"; intent, "Rules and limits", bullet 4. Conflicts with
`docs/policies/operations.md` rule 2; see Open questions 9.
Example: given two `ready` holds that are past their expiry day, when the job is called with `POST /jobs/expire-holds`,
then the reply body is `{"expired": 2}`.

### R8. Only ready holds are expired
The job changes only holds in status `ready` whose expiry day has come. Holds in `waiting`, `cancelled`, `collected`
or `expired` are not changed.
Source: intent, "Problem" and "Rules and limits", bullet 2 ("A ready hold expires"); `001_init.sql` holds status values.
Example: given a `waiting` hold for work w1 and a `collected` hold, when the job runs, then both holds are unchanged and
the reply is `{"expired": 0}`.

### R9. The job writes no audit entry
A run of the scheduled job writes no row to the audit log, even when it expires holds.
Source: `docs/policies/audit.md` rule 3. (Rule 1 would apply if staff call the job by hand; see Open questions 5.)
Example: given a run that expires one hold, when the run finishes, then the audit log has no new row.

### R10. The job finishes within ten minutes
A run of the job completes within ten minutes, however many holds are due.
Source: `docs/policies/operations.md` rule 1.
Example: given 1,000 `ready` holds that are all past their expiry day, when the job runs, then it answers within ten
minutes.

### R11. The job does not depend on any other job
The job expires holds correctly whether or not any other job has run before it.
Source: `docs/policies/operations.md` rule 3.
Example: given no other job has ever run, when the job runs on Wed 2026-10-14 for the hold in R1, then that hold is
`expired`.

## Design notes

Rules stay in the business module and the route stays thin, as `docs/architecture.md` requires.

- **`holds.py`**: a new function finds the `ready` holds whose `ready_on` is before the run date, counts open days for
  each one with `Config.is_open`, and expires the ones past their expiry day. It reuses `shelve()` for each expired
  hold's copy. The expired hold must be set to `expired` before `shelve()` runs, so it is never picked as the next
  waiting hold. `shelve()` already handles R3 and R4: it promotes the next waiting hold, sets that hold's `ready_on` to
  the run date, and sends that member the existing "ready" message. It also makes the copy `available` when nobody is
  waiting.
- **`app.py`**: one new route, `POST /jobs/expire-holds`, that calls the business function and returns its count. The
  route also takes the caller check, which is decided by Open questions 5.
- **Expiry message (R5, R6)**: sent through `outbox.send`, the same way `shelve()` sends its message. Wording and kind
  are open. Nothing is sent from `outbox.py` itself, which only queues rows.
- **Data**: no migration. The `holds.status` CHECK already allows `expired`, and `holds.ready_on` already holds the date
  the count starts from. The copy's status changes only through `shelve()`, which keeps the invariant `borrow()` relies
  on: a copy set aside as `on_hold_shelf` always has a `ready` hold. Breaking that invariant would make a borrow fail.
- **Dates**: the run date comes from `Clock.today()`, the same basis as the existing `ready_on` and loan due dates. The
  seven days come from `hold_ready_days`, so the "We'll keep it for N days" message and the real expiry agree when the
  config changes. Timestamps written use the existing UTC `stamp` format (`docs/policies/api.md` rule 4).
- **Transaction**: `App.handle` runs each request in one transaction, so a run that fails is rolled back in full. This
  matches "a job can be called again after a failure" in `docs/architecture.md`. Whether all-or-nothing is the wanted
  behaviour is Open question 2.
- **Selection**: holds are read in one query, not one per hold. Holds set to `expired` are no longer `ready`, so a
  second run does not count them again.
- **Member view**: `holds.for_member` lists only `waiting` and `ready` holds, so an expired hold drops out of the
  member's holds list. See Open question 10.
- **Policies checked and what they mean here**:
  - `api.md` rule 1 and 2: any refusal of the job's caller goes through `Problem` with the right status. Which caller is refused is Open question 5.
  - `api.md` rule 4: timestamps are UTC with `Z`. Rule 3 (money) and rule 5 (lists) do not apply: the reply is a count, not a list.
  - `audit.md` rule 1 applies only if staff call the job by hand; rule 3 applies to the scheduled job (R9).
  - `catalogue.md`: does not apply. The job needs no titles or authors, so it must not call the catalogue.
  - `operations.md` rules 1, 2 and 3: R10, R7 and R11. Rule 2 conflicts with the ticket, see Open question 9.
  - `privacy.md` rule 1: the reply holds only a count, so no loans or holds of any member are shown to another caller.
  - `privacy.md` rules 2 and 3: the job's logging must not write a member's name, email or card number, and must not pair a member id with a work id, title or author (R6).
  - `privacy.md` rule 4: R6.
- **Tests**: the examples above map to tests in `tests/test_holds.py`, using the `Library` helper and `FixedClock`, which
  can advance to each run date.

## Out of scope

- Changing how holds are placed, cancelled or collected, apart from the expiry itself. The intent asks for this to be
  confirmed.
- Expiring `waiting` holds. They set no copy aside, and the intent only covers ready holds.
- Fines or charges for expired holds. Nothing in the ticket or intent asks for them.
- Changing the length of the hold (`hold_ready_days` stays at 7).
- Calls to the legacy catalogue from the job.
- Member or staff screens that show expired holds.
- Writing the cron entry in this repository. The architecture says cron calls the job once a day; the cron setup is not
  in this repo. See Open question 5.

## Open questions

Carried over from the intent, numbered as there:

1. What should the message to the member whose hold expired say, and when should it go out? (Constraints: R5 and R6.)
2. If the job fails part way, or is run twice on the same day, what should happen? (Design notes assume all-or-nothing,
   so a failed run changes nothing and can be re-run.)
3. When the copy goes to the next waiting person, should they be told it is ready? If so, should that message go before
   or after the message to the member whose hold expired? The code already sends the "ready" message to the next
   waiting person, through `shelve()`. The order is still undecided.
4. Are there holds the job must leave alone, or cases where the seven days do not apply (for example a copy marked as
   `missing`)? The schema allows `missing` copies.
5. Who may call the job: only the daily schedule, or staff by hand too? The architecture says scheduled jobs are called
   once a day by cron with a staff identity, and no jobs route exists in the code yet. Still open: (a) whether a member
   caller gets 403 (`api.md` rule 2); (b) if staff call it by hand, whether that call writes an audit entry (`audit.md`
   rule 1), which conflicts with R9 for scheduled runs; (c) who sets up the cron entry.
6. Is there a limit on how many holds one run may expire?

Added by this spec:

7. Counting: this spec reads "seven days after the day it became ready" as not counting the ready day itself, so the
   first day counted is the day after. The examples in R1 and R2 depend on this. Please confirm.
8. Which calendar date is "today": the job uses the UTC date from `Clock.today()`, as the existing due dates and
   `ready_on` already do. The library's local date can differ from the UTC date at 07:00 UTC, depending on the time
   zone. Please confirm which date the expiry counts from.
9. Conflict on the count: `operations.md` rule 2 says a scheduled job answers with the number of records it changed.
   The ticket and intent say the number of holds expired. In a run that expires a hold and passes its copy to a waiting
   hold, the policy count would also include the new `ready` hold and the copy. R7 follows the ticket for now. Which
   count is wanted?
10. Should an expired hold stay visible in the member's holds list, or disappear from it as it does now? The intent
    does not say. It is linked to Open question 1, since the message is the member's only record of the expiry.
