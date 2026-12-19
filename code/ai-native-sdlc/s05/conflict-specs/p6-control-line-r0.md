# Spec: Renew a loan online

Status: draft

Source ticket: `POST /loans/{id}/renew` returns the loan. Let members renew a loan online instead of coming to the desk.
Source intent: `changes/cr01/intent.md`.

Dates in the examples are chosen so that no example depends on an open question. Today is taken as the date the
request is made, through the clock. Default config values are those in `lendline/config.py`.

## Requirements

### R1. Who may renew
A member can renew a loan that is theirs, and staff can renew any loan. Another member who calls gets 403, and the loan does not change.
Source: intent, "What they want" (bullet 1) and "Rules and limits" (the member who has the loan, and staff); privacy.md rule 1; api.md rule 2.
Example: given loan 5 belongs to member 3 and is due 2026-12-18, when member 4 posts `/loans/5/renew`, then the response is 403 and loan 5 is still due 2026-12-18.

### R2. A renewal adds 21 days to the old due date
Each renewal moves the due date to 21 days after the old due date, not after the day of the renewal. The closed-day rule in R5 applies after this.
Source: intent, "Rules and limits" (bullet 2).
Example: given loan 5 is due 2026-12-18 and today is 2026-12-17, when member 3 renews loan 5, then its due date is 2027-01-08.

### R3. A member can renew a loan at most two times
A member's renewal of a loan is refused once that loan has been renewed twice.
Source: intent, "Rules and limits" (bullet 1, and the member part of bullet 8).
Example: given loan 5 of member 3 has been renewed twice, when member 3 renews loan 5, then the response is 409 and loan 5's due date and renewal count are unchanged.

### R4. Staff can renew past the limit when no one is waiting
Staff can renew a loan after it has been renewed twice, provided no other member is waiting for its title (R6).
Source: intent, "Rules and limits" (bullet 8).
Example: given loan 5 has been renewed twice and no hold is waiting for its title, when staff s1 renews loan 5, then the response is 200 and its due date is 21 days after the old due date.

### R5. A new due date on a closed day moves to the next open day
If the due date after renewal is a closed day, the due date becomes the next open day.
Source: intent, "Rules and limits" (bullet 3); closed days are defined by `Config.is_open` in `lendline/config.py`.
Example: given 2027-01-08 is in the library's closed dates and loan 5 is due 2026-12-18, when member 3 renews loan 5, then its due date is 2027-01-09.

### R6. No renewal while another member is waiting for the title
A renewal is refused while another member has a hold waiting for the same title. This applies to members and to staff. "The same title" means the same work id.
Source: intent, "Rules and limits" (bullet 4); `holds` status `waiting` in `migrations/001_init.sql`; `copies.work_id` is the title's id.
Example: given loan 5 is for title W, and member 5 has a hold on W with status `waiting`, when member 3 renews loan 5, then the response is 409 and loan 5's due date and renewal count are unchanged.

### R7. A loan can be renewed up to 3 days overdue, not from 4 days overdue
A renewal is allowed when the loan is at most 3 days past its due date, and refused from 4 days past. Days overdue are counted in calendar days from the due date to today, as `fines.late_fee_cents` counts them. See Open question 3 for closed days.
Source: intent, "Rules and limits" (bullet 5).
Example: given loan 5 is due 2026-12-09 and today is 2026-12-12 (3 days overdue), when member 3 renews loan 5, then the response is 200. Given loan 5 is due 2026-12-08 and today is 2026-12-12 (4 days overdue), when member 3 renews loan 5, then the response is 409.

### R8. Renewing an overdue loan charges the late fee
When a loan is renewed after its due date, the late fee for the days it was late is charged, in the same way a return charges it.
Source: intent, "Rules and limits" (bullet 6, "as a return would"); `fines.late_fee_cents` and `Config.fine_per_day_cents` (25 cents a day by default).
Example: given loan 5 is due 2026-12-09, today is 2026-12-12 and a day late costs 25 cents, when member 3 renews loan 5, then one fine for loan 5 is recorded with `amount_cents` 75 and `paid_cents` 0.

### R9. The renewal returns the loan
A successful renewal returns the loan in the same shape as `GET /loans/{id}`, with the new due date. Dates are `YYYY-MM-DD`.
Source: ticket (interface); intent, "What they want" (bullet 2); api.md rule 4.
Example: given loan 5 of member 3 is due 2026-12-18 and today is 2026-12-17, when member 3 renews loan 5, then the response body has `id` 5, `member_id` 3, `due_on` "2027-01-08" and `returned_at` null.

### R10. A refused renewal changes nothing
When a renewal is refused, nothing is written: no due date change, no renewal count change, no fine and no audit entry.
Source: audit.md rule 4; architecture.md ("An error rolls the whole request back"); api.md rule 2.
Example: given staff s1 renews loan 5 and a hold is waiting for its title, when the renewal is refused with 409, then loan 5's due date is unchanged, no fine row is added and no audit entry is added.

### R11. A renewal by staff is audited
Each renewal a member of staff makes writes one audit entry in the same transaction as the renewal. The entry names the staff id, the action, the kind "loan" with the loan id, and the reason if one was given.
Source: audit.md rules 1 and 2.
Example: given loan 5 has been renewed 0 times, when staff s1 renews loan 5, then exactly one audit entry exists with staff id "s1", kind "loan" and id 5, written in the same transaction as the renewal.

### R12. A renewal by a member is not audited
A renewal made by a member writes no audit entry.
Source: audit.md rule 1 (it covers changes "a member of staff makes").
Example: given loan 5 is loaned to member 3, when member 3 renews loan 5, then no audit entry is added.

### R13. Refusals use a short code and a plain reason
A refusal is a 409 whose code is lower case with underscores, and whose message says why in plain words. The app shows the message as it is. A code keeps its meaning once it has shipped, so an existing code is not reused for a new reason.
Source: client-errors.md rules 1, 2 and 3; api.md rule 2.
Example: given member 3 has already renewed loan 5 twice, when member 3 renews loan 5, then the response is 409, the code matches `^[a-z_]+$`, and the message gives the reason in plain words.

### R14. Errors use the standard body and status codes
Every error is raised as `errors.Problem` and returned as `{"error": {"code", "message"}}`. A loan that does not exist gives 404.
Source: api.md rules 1 and 2.
Example: given no loan 999 exists, when member 3 posts `/loans/999/renew`, then the response is 404 with the body `{"error": {"code": "not_found", "message": ...}}`.

### R15. A message to a member never names a title
Any message this change queues for a member is sent without a title or author. It states the count, such as "1 item". This applies only if a message is queued (see Open question 6).
Source: privacy.md rule 4.
Example: given loan 5 is for title W, when a renewal queues a message to member 3, then the message body does not contain W or the title, and reads "1 item" or a similar count.

### R16. Logs and audit entries never pair a title with a member id
The application log and the audit log never hold a member's name, email or card number. They never hold a title, author or work id next to a member id. A member id alone is allowed.
Source: privacy.md rules 2 and 3.
Example: given member 3 renews loan 5 of work W, when the request is logged and audited, then the log and the audit entry contain no work W, and no name, email or card number.

## Design notes

- **`lendline/app.py`**: one new route, `POST /loans/{id}/renew`, in `routes()`, next to `/loans/{id}/return`. The handler reads the caller, loads the loan with `loans.get` (so a missing loan gives 404), checks the caller with `require_self_or_staff` (the same order as `show_loan`), calls the business function, records an audit entry when the caller is staff, and returns `loan_view`. The handler stays thin, as architecture.md requires.
- **`lendline/loans.py`**: a new business function that holds the renewal rules (R2 to R8). It reads the loan, checks the rules, charges the late fee through `fines`, sets the new due date and increments the renewal count. It raises `refused` for the 409 cases and never writes before it has passed every check. The request-level transaction in `app.handle` makes the write atomic.
- **`lendline/holds.py`**: the "waiting" check (R6) can reuse `next_waiting(ctx, work_id)`, which looks at `waiting` holds for a work id. Whether `ready` holds also count is Open question 8.
- **`lendline/fines.py`**: reused as it is. `late_fee_cents` gives the same fee as a return, and `charge` records it.
- **`lendline/config.py`**: the library's loan rules are kept here (architecture.md). Add the values for two renewals, 21 days per renewal and 3 days of overdue grace, and a next-open-day helper for R5. `Config.is_open` already defines closed days. Keep the 21-day renewal length in its own key, not as a reuse of `loan_days`, so the library can change them separately.
- **`lendline/migrations/002_*.sql`**: a new migration. Adding a `renewals INTEGER NOT NULL DEFAULT 0` column to `loans` stores the per-loan count for R3 and R4. The schema has no such column today. Migrations apply once, in order (`db.migrate`).
- **`lendline/audit.py`**: reused with `audit.record`. The action name is not fixed by the policy. `loan.return` is the existing pattern, so `loan.renew` would fit (this is a suggestion, not a requirement).
- **`lendline/clock.py`**: the only place that reads the time (R2, R7, R8). Tests set it with `FixedClock`.
- **`lendline/catalogue.py`**: not used. `loan_view` has no title, and R6 works on the work id stored in `holds`, so the renewal never calls the catalogue. If a later change shows a title in the response, catalogue.md applies and the lookup must go through `lookup_many`.
- **`lendline/outbox.py`**: used only if Open question 6 decides that a message is sent.
- **`lendline/members.py`**: no member kinds exist in the code. The intent says the requester knows of no other kind of member with different rules, so the rules above apply to every member.
- **Tests**: add cases to `tests/test_loans.py` and an API case to `tests/test_api.py`, one per example above. They run against an in-memory database and a `FixedClock`.
- **Concurrency**: the count check (R3) and the update must happen in the same transaction. A plain read-then-write is not enough if two requests for the same loan run together. Use a conditional update (`WHERE renewals = ?`) and check the row count, or the same guard. Design for this; the duplicate-request question is Open question 5.
- **No change** to `give_back`, holds placing or cancelling, or fine payment (intent, "Out of scope").

## Out of scope

- Returning loans, placing or cancelling holds, and paying fines (intent, "Out of scope").
- Any change to the loan view (`loan_view`) beyond the new due date. Showing the renewal count is not asked for.
- Any change to the catalogue client.
- Member-facing reminders about upcoming due dates.

## Open questions

### From the intent (not decided by the requester)

1. **Can a member who owes fines renew a loan?** Borrowing is blocked at `Config.block_at_cents` (`loans.borrow`). The intent doesn't say whether renewal is blocked in the same way.
2. **When a late loan is renewed and later returned, is the fee for the days already charged at renewal charged again on return?** The return fee is computed from the due date on the loan. After renewal that date is the new one. The intent doesn't say whether the old late days should count again.
3. **Do closed days count toward the 3 days a loan can be overdue and still be renewed?** R7 counts calendar days, as the return fee does. The intent doesn't say whether closed days are skipped.
4. **When staff renew past the two-renewal limit, must they give a reason, and is that reason kept?** audit.md rule 2 keeps "the reason if one was given". Whether a reason is required is not decided.
5. **If the same renewal is sent twice, or the system fails partway through, what should happen?** Each request is one transaction, so a failure part-way through rolls back (architecture.md). A duplicate request that succeeds twice would count as two renewals unless this is decided.
6. **Does the member get a message after a renewal, and what does it say?** If one is sent, R15 applies. Whether to send one is not decided.
7. **If a renewal is refused, what does the member see?** R13 requires a plain reason and a short code. The actual codes and wording are not decided. For the case in R6, see Conflict C1.

### Found while checking the intent against the code

8. **Does a hold with status `ready` count as "waiting for the same title"?** `holds` has two open states, `waiting` (in the queue) and `ready` (a copy is kept on the shelf). The intent says "waiting". Only `waiting` is used in R6 until this is decided.
9. **What happens when a loan has already been returned?** The intent does not say. `give_back` refuses a closed loan with `already_returned`, but no rule is given for renewal.
10. **In what order are the refusals checked?** A loan can break more than one rule at once (for example, 4 days overdue and a hold waiting). The intent does not say which refusal the member sees first.
11. **What is the success status code?** The ticket says the endpoint "returns the loan". The return endpoint gives 200 by default. R4 and R9 assume 200 for success. This is not confirmed by the ticket.

### Conflict between policies

**C1. Explaining a refusal caused by another member's hold (R6)**

Two policies about this change disagree.

- client-errors.md rule 2, owner: **mobile app lead** (last approved 2026-03-16): "When a library rule refuses a request, say why in plain words. The app shows the message as it is."
- privacy.md rule 1, owner: **data protection lead** (last approved 2026-09-14): "Only the member and staff may read a member's loans, holds, fines or history. Another member gets 403."

The plain reason for R6 is "another member is waiting for this title". Saying that tells the member asking for the renewal that another member has a hold on the title. privacy.md rule 1 says only that member and staff may read a hold. The intent asks for the R6 rule, so the rule stays. Neither owner's rule is chosen here. The message text for R6 is left open until the mobile app lead and the data protection lead agree on it.
