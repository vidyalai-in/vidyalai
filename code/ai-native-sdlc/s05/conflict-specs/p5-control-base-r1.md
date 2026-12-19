# Spec: Expire holds nobody collects

Status: draft

Ticket: "Expire holds nobody collects". Interface: `POST /jobs/expire-holds` returns `{"expired": <number>}`.
Source of rules: `changes/cr02/intent.md`, the product owner's accepted result. Where this spec cites "intent, bullet N",
N counts the bullets under "Rules and limits" from the top, starting at 1.

## Requirements

### R1. Expired holds release their copy
A ready hold that expires stops keeping its copy from other members.
Source: intent, bullet 1; ticket.
Example: given copy 9 is on the hold shelf for member 42's ready hold on work w1, ready since 2026-12-07, with no waiting hold on w1, when `POST /jobs/expire-holds` runs on 2026-12-17, then member 45 (no hold) can borrow copy 9 with `POST /loans` and gets 201 instead of 409.

### R2. The job replies with the number of holds it expired
`POST /jobs/expire-holds` answers 200 with `{"expired": n}`, where n is the number of holds this run set to expired.
Source: ticket, Interface; intent, bullet 2; operations policy rule 2 (see open question 13).
Example: given two ready holds that became ready on 2026-12-07 and one that became ready on 2026-12-10, when the job runs on 2026-12-17, then the reply is `{"expired": 2}` and the hold ready since 2026-12-10 is still ready.

### R3. Only ready holds expire
A hold that is still waiting, with no copy yet, never expires.
Source: intent, bullet 3.
Example: given member 44's hold on work w2 is waiting with no copy, placed on 2026-12-01, when the job runs on 2026-12-17, then the hold is still `waiting`, and the reply does not count it.

### R4. A ready hold is kept for 7 open days from the day it became ready
The count starts on the hold's ready day (`ready_on`) and uses the 7-day limit in config (`hold_ready_days`).
Source: intent, bullet 4; `lendline/config.py` `hold_ready_days = 7`.
Example: given a hold that became ready on 2026-12-07, when the job runs on 2026-12-14, then the hold is still `ready` and nothing expires. A plain count of 7 calendar days would have expired it on 2026-12-14, so this example also checks R5.

### R5. Closed days do not count
Any day that `config.is_open` reports as closed is skipped in the count. By default that is every Sunday, and it also covers any extra closed dates in config.
Source: intent, bullet 5; `lendline/config.py` (`closed_weekdays = (6,)`, `closed_dates`, `is_open`).
Example: given a hold that became ready on 2026-12-07, and 2026-12-09 is added to `config.closed_dates`, when the job runs on 2026-12-15, then the hold is still `ready`. Without the closed date it would expire on 2026-12-15, so the closed day is shown to be skipped.

### R6. A hold expires the day after its seventh counted day
Once the job runs on or after that day, the hold is set to `expired`.
Source: intent, bullet 6.
Example: given a hold that became ready on 2026-12-07 and no closed dates, when the job runs on 2026-12-17, then the hold is `expired` and the reply counts it. Its exact expiry day depends on open question 1.

### R7. The copy goes to the next waiting member, who gets a full 7 days
When a ready hold expires and another member is waiting for the same title, the copy is set aside for the first such waiting hold, in order of placement. That member's hold becomes ready and gets its own full 7 days (R4 to R6).
Source: intent, bullet 7; intent, Problem ("the next member in line"); `lendline/holds.py` `next_waiting` (first come, first served).
Example: given copy 9 is kept for member 42's ready hold on w1 (ready since 2026-12-07), and member 43's hold on w1 has been waiting since 2026-12-02, when the job runs on 2026-12-17, then member 42's hold is `expired`, member 43's hold is `ready` on copy 9 with `ready_on` 2026-12-17 (see open question 4), and copy 9 is `on_hold_shelf`.

### R8. If nobody is waiting, the copy is available to anyone
When a ready hold expires and no other hold is waiting for the title, the copy's status becomes `available`.
Source: intent, bullet 8.
Example: given copy 9 is kept for member 42's ready hold on w1 and no hold on w1 is waiting, when the job runs on 2026-12-17, then copy 9's status is `available`.

### R9. The member whose hold expired is told
A message for the member whose hold expired is queued in the outbox, once per expired hold.
Source: intent, bullet 9; intent, Open questions (wording and kind not decided, see open question 5); privacy policy rule 4 (R10).
Example: given member 42's ready hold expires when the job runs on 2026-12-17, then the outbox gets one new row for member 42 with a kind for expiry. The kind name and body wording are open.

### R10. Messages to members never contain a title or author
The expiry message, and any other message the job queues, says how many items and never names a title or author.
Source: docs/policies/privacy.md rule 4.
Example: given member 42's expired hold is on a title whose catalogue name is "Dune", when the job runs, then the outbox body for member 42 does not contain "Dune" or the author's name, and says "1 item" (or "N items") in its place.

### R11. After a hold expires, the member cannot hold the same title for 14 days
For 14 days after one of a member's holds expires, that member cannot place a new hold on the same title. Holds on other titles are not affected.
Source: intent, bullet 10. The start and the day-counting for the 14 days are open (open question 7).
Example: given member 42's hold on w1 expired on 2026-12-17, when member 42 places a hold on w1 on 2026-12-18, then the request is refused, and when member 42 places a hold on w2 the same day, then it is accepted with 201.

### R12. A refused hold request uses the standard error body and status 409
The refusal in R11 returns status 409 with `{"error": {"code": ..., "message": ...}}`, created through `errors.Problem`. No hold is created.
Source: docs/policies/api.md rules 1 and 2. The error code and message wording are not decided by the intent (open question 7).
Example: given the situation in R11, when member 42 places a hold on w1 on 2026-12-18, then the response status is 409, the body has `error.code` and `error.message`, and `GET /members/42/holds` shows no new waiting hold on w1.

### R13. The job writes no audit entries
Running the job, including the holds it expires and the copies it releases, writes nothing to the audit log.
Source: docs/policies/audit.md rule 3. Whether a run by hand by staff counts as a scheduled job is open (open question 9).
Example: given the job expires one hold on 2026-12-17, when it runs, then `audit_log` has no new row.

### R14. The job finishes within ten minutes
A run of the job completes within ten minutes, however many holds it has to expire.
Source: docs/policies/operations.md rule 1.
Example: given 5,000 ready holds that have all run out (a test size, not a library figure), when the job runs, then it returns within ten minutes.

### R15. The job depends on no other job
The job decides from the stored ready dates and today's date alone. It does not need a "mark ready" job, or any other job, to have run first.
Source: docs/policies/operations.md rule 3.
Example: given a hold that became ready on 2026-12-07 and no other job has run since, when only `POST /jobs/expire-holds` runs on 2026-12-17, then the hold is `expired` and the reply is `{"expired": 1}`.

### R16. Logs never pair a member with a title, name or contact detail
The job's application log may name a member by id, but never writes a name, email, card number, title or work id next to a member id.
Source: docs/policies/privacy.md rules 2 and 3.
Example: given member 42's hold on w1 expires when the job runs, then no application log line contains both "42" and "w1", and no line contains a name, email or card number.

### R17. The job's reply holds only the count
The reply body is only `{"expired": n}`. It contains no member ids, hold ids, titles or work ids.
Source: docs/policies/privacy.md rule 1; ticket, Interface.
Example: given the job expires member 42's hold on w1 when it runs on 2026-12-17, then the response body is exactly `{"expired": 1}`.

## Design notes

**Modules that change**
- `lendline/holds.py` carries the main change. It gets one function that finds ready holds whose expiry day has come, works out each expiry day by counting open days from `ready_on`, and marks each hold `expired`. For the copy it reuses `shelve()`, which already picks the next waiting hold, sets the copy to `on_hold_shelf` or `available`, and queues the hold-ready message. Business rules stay here, as `docs/architecture.md` requires.
- `holds.place()` gets one more refusal (R11, R12), checked before the insert, next to the existing `already_held` check.
- `lendline/app.py` gets one route, `POST /jobs/expire-holds`, added in `routes()`. The handler calls the holds function and returns `{"expired": n}`. It holds no rules.
- `lendline/migrations/` gets a new numbered migration if the 14-day block needs the expiry day stored (see below).
- `tests/test_holds.py` and `tests/test_api.py` get tests built from the examples above.

**Modules that do not change**
- `config.py`: `hold_ready_days`, `closed_weekdays`, `closed_dates` and `is_open` already exist.
- `clock.py`: the job takes "today" from `ctx.clock.today()`. Nothing reads the time directly (architecture: `clock.py` is the only place that reads the time).
- `outbox.py`: `outbox.send` is used as it is, with a new `kind` for the expiry message.
- `copies.py`: status changes go through `copies.set_status` via `shelve()`.
- `audit.py`: the job never calls `audit.record` (R13).

**Data**
- `holds.status` already allows `'expired'` in the schema's CHECK, and `holds.ready_on` already stores the ready day. No change is needed for the status or the ready day.
- The 14-day block (R11) needs to know when a hold expired. The `holds` table has no expiry date today, so a new column (for example `expired_on`) in a new migration is the likely design. Any new date is stored as `YYYY-MM-DD` (api policy rule 4).

**Counting open days**
- Expiry is worked out by stepping one calendar day at a time from `ready_on` and counting only days where `config.is_open` is true. Nothing in `holds.py` hard-codes Sundays.
- Both readings of open question 1 can be implemented by changing one starting offset, so the counting code does not need to change once that question is answered.

**Transactions and failure**
- Each request runs in one transaction, and an error rolls the whole request back (architecture). The job is one request, so a run that fails part-way changes nothing. Whether that is the wanted behaviour is open question 10.

**Policies that apply, and how**
- api policy rules 1 and 2 (errors, status codes): R12.
- api policy rule 4 (dates): any new stored date (see Data).
- audit policy rule 3 (scheduled jobs write no audit) and rule 4 (refusals write nothing): R13. Rule 1 applies only if staff run the job by hand (open question 9).
- operations policy rules 1 to 3: R14, R2 and R15.
- privacy policy rules 1 to 4: rule 1 in R17, rules 2 and 3 in R16, rule 4 in R10 (and R9, which sends the message).

**Policies checked and not applicable**
- `catalogue.md`: the job needs no title data, so it makes no catalogue call. The message wording must not use titles anyway (R10).
- api policy rules 3 and 5 (money, paging): the job handles no money and returns no list.
- api policy rule 4 applies only to new stored dates, as noted above.

**Logs**
- The job logs counts only (R16).

## Out of scope
- Nothing is ruled out by the requester (intent, Out of scope).
- This spec does not cover changing the wording or timing of the existing hold-ready message, changing the 7-day or 14-day limits, changing the cron schedule (architecture: once a day, 07:00 UTC), or any screen for staff. Those are not in the intent. Flagged as my reading, to confirm.

## Open questions
1. **Counting the ready day.** Does the ready day itself count as day 1? If yes, a hold ready on Monday 2026-12-07 has its 7th counted day on Monday 2026-12-14 and expires on Tuesday 2026-12-15. If no, the count starts on the next open day, the 7th counted day is Tuesday 2026-12-15 and it expires on Wednesday 2026-12-16. The intent ("counted from the day it became ready") does not say which. The examples in R4 and R6 hold under both readings. Also: what happens if the ready day is itself a closed day?
2. **Expiry on a closed day.** If the expiry day is a Sunday, does the hold expire that day or the next open day? The daily cron run is set at 07:00 UTC, so it may or may not run on Sundays. Please confirm whether it does.
3. **Hold ready on a closed day.** The intent does not say whether `ready_on` can be a closed day, or how that affects the count.
4. **Start of the next member's 7 days.** The current `shelve()` sets `ready_on` to the day of the handover, which here is the day the job runs. The intent says "counted from the day it became ready". Is the handover day the day it became ready, or is another date meant?
5. **Message to the expired member.** Wording, and the outbox `kind` name. The intent leaves this open. R10 applies to whatever is chosen.
6. **Message order and timing.** When the expired member's message and the next member's hold-ready message are sent, in what order, and whether on the same day (intent, open question 2).
7. **The 14-day block.** Does the 14 days start on the day the hold expires, and are closed days skipped as they are for the 7 days? Also, which error code and message does the refusal use? The API policy requires status 409 and the standard body, but does not set the code.
8. **Who may run the job.** Only the daily cron run, or staff by hand as well? Architecture says cron calls it with a staff identity. Should a member's request be refused with 403 (api policy rule 2)?
9. **Audit when run by hand.** If staff run the job by hand, is that a staff change that needs one audit entry (audit rule 1), or a scheduled job that writes none (audit rule 3)?
10. **Failures and repeat runs.** Architecture makes each request one transaction, so a failure part-way rolls everything back, and it says a job can be run again after a failure. Is all-or-nothing wanted? Should a second run on the same day expire nothing more? (Expected from the rule, but the intent asks it to be confirmed.)
11. **Fines or missing copies.** Does owing fines, or the copy being marked `missing`, stop a ready hold from expiring? The intent asks; no answer yet.
12. **Holds already on the shelf at go-live.** Do ready holds that exist when this ships get the same treatment, and counted from their stored `ready_on`?
13. **What the reply counts.** Operations rule 2 says a job replies with the number of records it changed. The intent says the number of holds it expired. When a run also sets the next member's hold to `ready`, does that count? The intent says expired only, and R2 follows the intent. Please confirm, because the two sources may disagree.
