# Spec: Renew a loan online

Status: draft

Source ticket: "Renew a loan online". Interface: `POST /loans/{id}/renew` returns the loan.
Intent: `changes/cr01/intent.md` (accepted by the product owner). Policies: `docs/policies/`.

Dates in the examples are calendar dates. 2026-12-19 is a Saturday; the library is closed on Sundays
(`config.closed_weekdays`).

## Requirements

### R1. Renew online and get the loan back
`POST /loans/{id}/renew` renews the loan and replies with the loan, in the same shape as `GET /loans/{id}`: `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`, `returned_at`.
Source: ticket, Interface; intent, "What they want" bullets 1 and 2
Example: given loan 7 for member 4 with `due_on` 2026-12-19 and not yet renewed, when member 4 posts `/loans/7/renew` on 2026-12-19, then the reply is loan 7 with `due_on` "2027-01-09" and the other fields as `GET /loans/7` shows them.

### R2. A loan can be renewed twice
A loan can be renewed at most two times; a third renewal is refused.
Source: intent, "Rules and limits" bullet 1
Example: given loan 7 that has already been renewed twice and is due on 2026-12-16, when member 4 renews it on 2026-12-16, then the renewal is refused and `due_on` stays 2026-12-16.

### R3. Each renewal adds 21 days to the old due date
The new due date is 21 days after the current due date, not after the day of the renewal.
Source: intent, "Rules and limits" bullet 2
Example: given loan 7 due on 2026-12-16 and not yet renewed, when member 4 renews it on 2026-12-18, then `due_on` is "2027-01-06" and not "2027-01-08".

### R4. Renewal is refused from 4 days overdue
A loan can be renewed when it is 0 to 3 days overdue; from 4 days overdue, the renewal is refused.
Source: intent, "Rules and limits" bullet 3
Example: given loan 7 due on 2026-12-16 and not yet renewed, when member 4 renews it on 2026-12-20 (4 days overdue), then the renewal is refused and `due_on` stays 2026-12-16.

### R5. A loan can be renewed on its due date
A loan can be renewed on the day it is due.
Source: intent, "Rules and limits" bullet 4
Example: given loan 7 due on 2026-12-19 and not yet renewed, when member 4 renews it on 2026-12-19, then the renewal is accepted and `due_on` is "2027-01-09".

### R6. A new due date on a closed day moves to the next open day
If the new due date falls on a closed day, it becomes the next open day. A day is closed when it is a closed weekday (Sunday) or listed in the closed dates.
Source: intent, "Rules and limits" bullet 5; `lendline/config.py` (`closed_weekdays`, `closed_dates`, `is_open`)
Example: given loan 7 due on 2026-12-19, and 2027-01-09 is listed as a closed date, when member 4 renews it on 2026-12-19, then `due_on` is "2027-01-11" (Saturday 2027-01-09 is closed by date, Sunday 2027-01-10 by weekday).

### R7. No renewal while another member waits for the same title
A loan can't be renewed while a member other than the loan's member has a hold in status `waiting` on the same title (`work_id`) as the loan's copy.
Source: intent, "Rules and limits" bullet 6; `lendline/holds.py` (status `waiting`)
Example: given loan 7 of a copy of title "W9" and member 5 with a hold in status `waiting` on "W9", when member 4 renews loan 7, then the renewal is refused and `due_on` is unchanged.

### R8. Members renew their own loans; staff renew any loan
A member may renew a loan that is theirs, and a member of staff may renew any loan.
Source: intent, "Rules and limits" bullet 7
Example: given loan 7 of member 4, when staff member "s1" renews loan 7 on 2026-12-19, then the renewal is accepted and `due_on` is "2027-01-09".

### R9. Errors use the standard error body
Every error reply has the body `{"error": {"code": "...", "message": "..."}}`, raised as `errors.Problem`.
Source: docs/policies/api.md, rule 1
Example: given loan 7 that has already been renewed twice, when member 4 renews it, then the reply body has the keys `error.code` and `error.message` and nothing else at the top level.

### R10. An unknown loan gets 404
If the loan id does not exist, the reply is 404 with code `not_found`.
Source: docs/policies/api.md, rule 2
Example: given no loan 999, when member 4 posts `/loans/999/renew`, then the reply is 404 with code "not_found".

### R11. A caller who is not the member or staff gets 403
When the caller is neither the loan's member nor a member of staff, the reply is 403 and the loan is not changed.
Source: docs/policies/api.md, rule 2; docs/policies/privacy.md, rule 1
Example: given loan 7 of member 4, when member 5 posts `/loans/7/renew`, then the reply is 403 and `due_on` is unchanged.

### R12. A library refusal uses the refusal status, which is still open
A renewal that a library rule refuses (R2, R4, R7) gets an error reply with a refusal code. The HTTP status for it is open: see Open questions, question 9.
Source: docs/policies/api.md, rule 2 (409); docs/policies/client-errors.md, rule 2 (422)
Example: given loan 7 that has already been renewed twice, when member 4 renews it, then the reply is an error with a refusal code and the status decided under Open questions, question 9.

### R13. Error codes are lower-case words joined by underscores, and keep their meaning
Every error code the renewal returns is a short lower-case name with underscores, such as `not_found`. A code that has shipped keeps its meaning.
Source: docs/policies/client-errors.md, rules 1 and 3
Example: given a renewal refused by the two-renewal limit, when the reply is read, then its `error.code` matches `^[a-z]+(_[a-z]+)*$` (for example `renewal_limit_reached`), and it does not reuse a code that already means something else (such as `not_available`).

### R14. Dates in the reply are YYYY-MM-DD
`due_on` in the reply is a date with no time, in the form `YYYY-MM-DD`.
Source: docs/policies/api.md, rule 4
Example: given loan 7 renewed on 2026-12-19, then the reply has `due_on` "2027-01-09" and not a timestamp.

### R15. A staff renewal writes one audit entry
When a member of staff renews a loan, one audit entry is written with `audit.record`, in the same transaction as the renewal. It names the staff id, the action, the record kind and id (`loan`, 7), and the reason if one was given.
Source: docs/policies/audit.md, rules 1 and 2
Example: given loan 7 due on 2026-12-19 and not yet renewed, when staff "s1" renews it on 2026-12-19, then the audit log has one new entry with staff id "s1", action "loan.renew", entity "loan", entity id 7, and no reason.

### R16. A refused staff renewal writes no audit entry
If a staff renewal is refused, nothing is written to the audit log.
Source: docs/policies/audit.md, rule 4
Example: given loan 7 that has already been renewed twice, when staff "s1" renews it, then the renewal is refused and the audit log gets no new entry.

### R17. The application log holds no member name, email or card number
Any application log line written for a renewal names the member by id only, never by name, email or card number.
Source: docs/policies/privacy.md, rule 2
Example: given member 4 (name, email and card number on record) renews loan 7, when the application log is written, then the log line for the renewal contains "4" and none of the member's name, email or card number.

### R18. Logs and audit entries never put a title beside a member id
The application log and the audit log never show a title, author or work id next to a member id for a renewal.
Source: docs/policies/privacy.md, rule 3
Example: given member 4 renews loan 7 of title "W9", when the application log and the audit log are written, then neither shows "W9" (or the title or author) on the same line as member 4.

### R19. Outbox messages about a renewal name no title or author
If a renewal queues a message to the outbox, its body never contains a title or an author; it states counts, such as "1 item".
Source: docs/policies/privacy.md, rule 4. This applies only if a renewal writes a message at all; see Open questions, question 1.
Example: given a renewal that queues a message to member 4 about one loan, when the message is written, then its body says "1 item" and names no title or author.

## Design notes

Policies checked and found not to apply: `catalogue.md` (the reply and the checks use only local tables, so the catalogue is not called and no title is returned); `api.md` rules 3 (money), 5 (lists) and the scheduled-jobs rule in `audit.md`, rule 3 (renewal is not a job, and no money or list is returned).

- **`lendline/loans.py`**: the renewal rules live here, next to `borrow` and `give_back`, because the architecture puts business rules in business modules. It reads the loan, checks R2 to R8 in the order below, then updates the loan's due date and renewal count. It uses `clock.today()` for all date checks; no module reads the time directly.
- **Check order**: (1) the loan exists, (2) the caller is allowed (R11), (3) the rules (R2, R4, R7). This way a caller who is not allowed learns nothing about the loan's state, and a missing loan is 404 before any rule runs. The route mirrors `show_loan`, which also loads the loan before checking the caller.
- **`lendline/config.py`**: the architecture says loan rules the library can change live in `Config`. The renewal numbers (21 days, two renewals, 3 days overdue) are fixed by the intent for now. Putting them in `Config` next to `loan_days` keeps them out of the code; the choice is for the owner to confirm (see question 11).
- **Due date shift (R6)**: `Config.is_open` already tells whether a day is closed. Adding 21 days keeps the weekday, so a new due date can land on a Sunday only when the old due date was a Sunday. The Saturday example above is therefore a closed date from `closed_dates`, not a Sunday.
- **`lendline/app.py`**: one new route `POST /loans/{id}/renew`, placed with `return_loan`. The handler is thin: read the caller, load the loan, call `loans.renew`, write the audit entry if the caller is staff, and return `loan_view`. It is not `require_staff`, because members may renew their own loans.
- **`lendline/audit.py`**: used as it is, for staff renewals only (R15). A member's own renewal writes no audit entry, as `borrow` does for members; the audit policy only requires entries for staff changes. The action name `loan.renew` follows the existing `loan.create` and `loan.return`.
- **`lendline/holds.py`**: read only. R7 needs the holds in status `waiting` for a work id other than the member's. The holds module keeps the status and the queue; nothing changes there.
- **`lendline/copies.py`**: the copy's `work_id` is read for R7. The copy's status stays `on_loan` after a renewal; a renewal does not move the copy.
- **`lendline/fines.py`**: not changed. Renewal does not charge or waive fines. If open question 3 is answered yes, the check reuses `balance_cents` against `Config.block_at_cents`, as `borrow` does.
- **Schema**: a new numbered migration in `lendline/migrations/` adds a renewal count to `loans`, starting at 0, to enforce R2. The loan table has no such column today.
- **Transactions**: `app.handle` runs the handler inside one `BEGIN`/`COMMIT`, so the due date, the renewal count and the audit entry commit or roll back together (R15). Note that `handle` commits before the reply is turned into a payload in `web.wsgi`; a failure after the commit would leave the renewal stored. This is the partial-failure gap in open question 6.
- **Errors**: refusals use `errors.refused` and the other problems use `errors.forbidden` and `errors.not_found`, so the body shape (R9) comes for free. Refusal codes are new names chosen during implementation; they must not reuse a code with another meaning (R13).
- **Log and outbox**: nothing in the renewal path writes to the outbox unless open question 1 is answered (R19). The only log line the renewal writes, if any, carries the member id (R17, R18).
- **Dates**: `due_on` is stored and returned as `YYYY-MM-DD`, like the existing loan dates (R14).

## Out of scope

- Borrowing, holds, returns and fines do not change. The ticket does not ask for them to change (intent, "Out of scope").
- Holds are only read to check R7; the hold queue, its statuses and the notice to the next member do not change.
- Desk renewal is not removed or changed by this spec; whether it stays is open question 2.
- Catalogue lookups and titles in the reply are not part of this change.

## Open questions

Questions 1 to 6 are carried over from the intent, which records them as unanswered by the requester. Questions 7 to 13 come from gaps found while reading the intent, the policies and the code. None of them is decided here.

1. **Refusal message and outbox** (from intent). When a renewal is refused, what does the member see, and do they get a message? This decides whether R19 applies, and what the refusal text says.
2. **Desk renewal** (from intent). Does the desk keep renewing in person, or does the online renewal replace it?
3. **Fines** (from intent). Should a member who owes fines be stopped from renewing, as `borrow` stops them (`block_at_cents`)? Nothing in the intent or the policies says so.
4. **Old due date on a closed day** (from intent). The library is closed on Sundays. What happens when the old due date falls on a closed day? Can such a loan be renewed, and what is its new due date? R6 says only the new date moves.
5. **Same renewal sent twice** (from intent). Should the second request be refused, or do nothing? Until this is decided, a request sent twice uses up one of the two renewals (R2).
6. **Partial failure** (from intent). If a renewal goes wrong halfway, is the whole renewal undone, or is a partial result acceptable? `docs/architecture.md` says an error rolls back the whole request, but `app.handle` commits before the reply is serialized in `web.wsgi`. Which behaviour is wanted for a failure after the commit?
7. **Early renewal.** Can a loan be renewed before its due date? The intent allows renewal on the due date and up to 3 days after it, and says nothing about earlier. R4 and R5 do not allow it.
8. **Ready holds.** Does a hold in status `ready` (a copy already kept on the shelf for another member) block renewal, or only a hold in status `waiting`? The intent says "waiting". R7 follows the literal status `waiting`.
9. **Refusal status.** `docs/policies/api.md` rule 2 says a library refusal is 409, and the existing refusals in the code use 409. `docs/policies/client-errors.md` rule 2 says a library refusal is 422, because the mobile app shows a 409 as a crash. The two approved policies disagree, and their owners differ (platform lead, mobile app lead). Which status applies to the renewal?
10. **Returned loans.** Can a loan that has already been returned be renewed? The intent does not say. Today `give_back` refuses a loan that is already closed.
11. **Renewal length.** Is the 21 days a fixed rule for renewals, or does it follow `Config.loan_days` (21 today) if the library changes the loan length?
12. **Success status.** The ticket says only that the endpoint returns the loan. Should the success reply be 200, as `POST /loans/{id}/return` replies today, or some other status?
13. **Staff reason.** `docs/policies/audit.md` rule 2 asks for a reason in the audit entry "if one was given". The ticket has no body and no reason field. Should a staff renewal take a reason?
