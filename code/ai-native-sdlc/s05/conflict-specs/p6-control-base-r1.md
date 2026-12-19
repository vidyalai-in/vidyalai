# Spec: Renew a loan online

Status: draft

Ticket: members can renew a loan online. Interface: `POST /loans/{id}/renew`, which returns the loan.
Source for the rules below: `changes/cr01/intent.md`, "Rules and limits", bullets numbered 1 to 7 in that order.

## Requirements

### R1. Two renewals at most
A loan can be renewed twice. A third renewal request is refused, and the loan keeps its due date.
Source: intent, Rules and limits, bullet 1
Example: given loan 7 with due date 2026-12-07 that has already been renewed twice, when its member renews it on 2026-12-07, then the reply is 409 and the loan's due date is still 2026-12-07.

### R2. New due date counts from the old due date
Each renewal sets the new due date to 21 days after the old due date, not after the day the renewal is made.
Source: intent, Rules and limits, bullet 2
Example: given loan 7 with due date 2026-10-26, when its member renews it on 2026-10-28, then the loan's due date is 2026-11-16.

### R3. Renewal allowed up to 3 days overdue, refused from 4
A renewal is allowed on a day 1, 2 or 3 days after the due date. From 4 days after the due date, the renewal is refused and the due date does not change. Days are counted as calendar days (see Open questions, Q9).
Source: intent, Rules and limits, bullet 3
Example: given loan 7 with due date 2026-10-26, when its member renews it on 2026-10-30 (4 days after the due date), then the reply is 409 and the loan's due date is still 2026-10-26.

### R4. Renewal allowed on the due date
A renewal is allowed on the due date itself. Renewing before the due date is not covered by this rule (see Open questions, Q7).
Source: intent, Rules and limits, bullet 4
Example: given loan 7 with due date 2026-10-26, when its member renews it on 2026-10-26, then the reply shows due date 2026-11-16.

### R5. Closed day moves the new due date forward
If the new due date falls on a closed day, it moves to the next open day. Closed days are Sundays and the extra closed dates set in the library's configuration.
Source: intent, Rules and limits, bullet 5; the closed days are from `lendline/config.py` (`closed_weekdays`, `closed_dates`)
Example: given loan 7 with due date 2026-10-26 and 2026-11-16 set as a closed date, when its member renews it on 2026-10-26, then the reply shows due date 2026-11-17.

### R6. No renewal while another member waits for the title
A loan cannot be renewed while a hold from another member is waiting for the same title. "The same title" means the same work id as the loan's copy. A waiting hold of the loan's own member does not block the renewal.
Source: intent, Rules and limits, bullet 6; holds table `status = 'waiting'` (see Open questions, Q8, on the `ready` status)
Example: given loan 7 on a copy of work W1 with due date 2026-10-26, and member 9 with a waiting hold on work W1, when member 5 (the loan's member) renews loan 7 on 2026-10-26, then the reply is 409 and the due date is still 2026-10-26.

### R7. Members renew their own loans, and staff renew any loan
A member can renew a loan that is theirs. A member of staff can renew any loan. A member who tries to renew another member's loan gets 403 and nothing changes.
Source: intent, Rules and limits, bullet 7; privacy policy rule 1 (another member gets 403)
Example: given loan 7 that belongs to member 5 with due date 2026-10-26, when member 6 renews it on 2026-10-26, then the reply is 403 and the due date is still 2026-10-26.

### R8. Staff renewals are audited
When a member of staff renews a loan and the renewal succeeds, exactly one audit entry is written in the same transaction. The entry names the staff id, the action, the entity "loan", and the loan id. There is no reason field, so no reason is recorded.
Source: audit policy rules 1 and 2
Example: given loan 7 with due date 2026-10-26, when staff member "s1" renews it on 2026-10-26, then the audit log has one new entry with staff id "s1", entity "loan", entity id 7, and an action name (see Open questions, Q12).

### R9. A refused renewal changes nothing
When a renewal is refused, the loan's due date and renewal count stay as they were, and no audit entry is written.
Source: audit policy rule 4; architecture: each request runs in one transaction and an error rolls the whole request back
Example: given loan 7 already renewed twice with due date 2026-12-07, when staff member "s1" renews it on 2026-12-07, then the reply is 409, the due date is still 2026-12-07, and the audit log has no new entry.

### R10. The reply is the loan
A successful renewal replies with the loan in the same shape as other loan replies: `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`, `returned_at`. The `due_on` value is the new due date.
Source: ticket (returns the loan); API policy rule 4 (dates are `YYYY-MM-DD`)
Example: given loan 7 for member 5 with due date 2026-10-26, when member 5 renews it on 2026-10-26, then the reply contains `id` 7, `member_id` 5, `due_on` "2026-11-16", and `returned_at` null.

### R11. Refusals say why, with a snake_case code
Each refusal is a 409 whose body has the standard error shape: a `code` in lower case with underscores, and a `message` in plain words that says why the renewal was refused. The app shows the message as it is.
Source: API policy rules 1 and 2; client errors policy rules 1 and 2
Example: given loan 7 already renewed twice, when its member renews it, then the reply is 409, `error.code` is lower case with underscores (the name is set by Q10), and `error.message` is a plain sentence that says the renewal limit has been reached.

### R12. Unknown loan gives 404
If the loan id does not exist, the reply is 404 with the standard error shape.
Source: API policy rules 1 and 2
Example: given no loan with id 999, when a member renews loan 999, then the reply is 404 and `error.code` is "not_found".

### R13. Logs and audit entries hold no titles or member details
Application log lines and audit entries written for a renewal never contain a member's name, email or card number. They never put a title or work id next to a member id.
Source: privacy policy rules 2 and 3
Example: given member 5 renews loan 7, a copy of work W1, and the log is written, then no log line contains "W1" together with "5", and no log line contains the member's name, email or card number.

### R14. Messages about a renewal give item counts, not titles
If a renewal queues a message to a member, the message never contains a title or an author. It says the count of items, such as "1 item".
Source: privacy policy rule 4
Example: given member 5's renewal of loan 7 on work W1 is refused, and a message is queued for member 5 (whether one is queued is Q1), then the message body contains no title or work id and says "1 item".

## Design notes

Policies checked for this change:
- API policy: applies (R10, R11, R12). Rule 3 (money) does not apply, since renewal has no money field. Rule 5 (lists) does not apply, since renewal returns one loan.
- Client errors policy: applies (R11). Rule 3 (codes keep their meaning once shipped) applies to every new code, so the names in Q10 must be chosen with care. No requirement is written for it, because the names are not decided yet.
- Audit policy: applies (R8, R9). Rule 3 (scheduled jobs write no entries) does not apply, since no job renews loans.
- Privacy policy: applies (R7, R13, R14).
- Catalogue policy: does not apply. The renewal rules use the work id stored on the copy and never look up a title. The reply has no title in it.
- Architecture: the handler stays thin, and the rules go in `loans.py`. Each request runs in one transaction.

Modules and data that change:
- `migrations/` (new numbered migration): the loans table needs a renewal count, so that R1 can be checked. Nothing in the schema records how many times a loan was renewed today. Existing loans start at 0.
- `config.py`: the 21-day renewal length, the limit of 2 renewals, and the 3-day overdue limit are loan rules the library may change, so they belong here next to `loan_days`. The closed-day check already exists as `Config.is_open` and is reused for R5. Nothing calls it for loans yet.
- `loans.py`: a new renew function holds the rules in R1 to R6 and the new due date calculation. It reads the day from the clock module, which is the only place that reads the time. It raises `refused` for each rule, with a code and plain message, and `not_found` for an unknown loan. Each refusal happens before any change is written, so R9 follows from the request transaction rolling back.
- `holds.py`: a new query for waiting holds on a work id from another member, used by R6. It is better to keep this query next to the holds rules than to write SQL against holds inside the loans module.
- `copies.py`: unchanged. The renew function reads the copy's work id through the existing `get`.
- `app.py`: one new route, `POST /loans/{id}/renew`, which follows the pattern of the return route. It checks the caller and that they may act on the loan (R7), calls the renew function, writes the audit entry only for staff (R8), and returns the loan view (R10). The loan view stays as it is, so the reply shape does not change.
- `audit.py` and `outbox.py`: used as they are. The outbox is only touched if Q1 decides that a message is sent.
- `errors.py` and `web.py`: unchanged.

Other points:
- Order of checks: the handler looks up the loan and checks the caller before the renewal rules run. A member who asks about another member's loan therefore gets 403, not 409. This follows the same order as the existing loan view. An unknown loan gives 404 before any ownership check.
- Overdue count: days are counted the same way fines count late days (calendar days, from `fines.late_fee_cents`). See Q9.
- Duplicate and concurrent requests: one request is one transaction, and the database is SQLite. The renewal update can check the old renewal count and due date as part of the same write, so two requests cannot both pass the limit. How a repeated request is answered is Q5.
- Commit timing: the request transaction commits before the reply is written. An error in writing the reply therefore cannot undo a renewal that has already committed. This is the open part of Q6.
- Tests: new cases in `tests/test_loans.py` for R1 to R9, and a route test in `tests/test_api.py` for R10 to R12. The examples above are written so each one maps to one test.

## Out of scope

- Borrowing, holds, returns and fines do not change. The ticket says so.
- Front ends and the mobile app. The interface is the route in the ticket, and nothing else in this change.
- Any change to the catalogue client.
- The desk process for renewals, unless Q2 is decided to remove it (the desk keeps working as it does today until then).

## Open questions

- Q1. If a renewal is refused, what does the member see, and do they get a message? The message must follow R14 if one is sent. The requester has not decided.
- Q2. Does the desk keep renewing in person, or does online renewal replace it? Not decided.
- Q3. Should a member who owes fines be stopped from renewing, as they are stopped from borrowing (`fines_owed` in `loans.borrow`)? Not decided, and the rules say nothing about it.
- Q4. What happens when the old due date falls on a closed day (the library is closed on Sundays today)? Under R5, a Sunday due date always gives a Sunday new due date, because 21 days is three whole weeks. So Sundays only matter through this question. Not decided.
- Q5. What happens when the same renewal is sent twice? Should the second one be refused or do nothing? Not decided. Without an answer, a repeated request would count as a second renewal.
- Q6. If a renewal goes wrong part way, for example the due date changes but the reply fails, should the whole renewal be undone, or is a partial result acceptable? Not decided. The architecture rule rolls back a request that raises an error, but a failure after the commit is outside that rule.
- Q7. Can a loan be renewed before its due date? The intent allows renewal on the due date and up to 3 days after it, and says nothing about earlier renewal. Not decided.
- Q8. Does a hold in status `ready` (the copy is on the shelf for that member) count as "waiting" for R6? The intent says "waiting", and the holds table uses `waiting` for the queue and `ready` for a copy held for collection. Not decided.
- Q9. Are overdue days counted in calendar days, as late fees are? The design assumes yes. The intent does not say. Not decided.
- Q10. What error codes are used for each refusal (renewal limit, too overdue, closed or waiting title, and any others)? Not decided. Codes must follow R11 and client errors rule 3.
- Q11. Can a loan that has been returned be renewed? The intent is silent. Not decided. R11 and R12 do not cover it.
- Q12. What action name goes in the audit entry for a staff renewal (R8)? The existing names are `loan.create` and `loan.return`. Not decided.
- Q13. What HTTP status does a successful renewal return? The intent and the ticket do not say. Not decided. The existing return route answers 200.
- Q14. Can a renewal be made on a closed day, such as a Sunday? The intent does not say. Not decided.
- Q15. Does a renewal keep the copy out of reach of a member who is waiting for it, or does the copy stay on loan with the waiting member in line? The intent lists this as open ("Whether it does is an open question"). R6 blocks renewal while someone is waiting, so this question concerns only the ready state covered by Q8. Not decided.
