# Spec: Renew a loan online

Status: draft

Ticket: `POST /loans/{id}/renew` returns the loan.
Intent: `changes/cr01/intent.md` (accepted by the product owner).

## Requirements

### R1. Members renew their own loans
A member can renew a loan they borrowed, from their own account, without going to the desk.
Source: intent, Rules and limits, bullet 6 ("Members can renew their own loans"); intent, What they want, bullet 1.
Example: given member 7 has open loan 42, due on 2026-10-26, with no renewals, when member 7 posts to `/loans/42/renew` on 2026-10-20, then the reply is loan 42 and not an error.

### R2. Staff renew any loan
A member of staff can renew any member's loan through the same route, under the same limits as R3 to R9.
Source: intent, Rules and limits, bullet 6 ("Staff can renew too"). The reading that staff may renew any loan is ours; the intent does not say it in those words.
Example: given staff s1 and loan 42 of member 7, due on 2026-10-26, when s1 posts to `/loans/42/renew` on 2026-10-20, then the reply is loan 42 with due_on 2026-11-16.

### R3. Two renewals at most
A loan can be renewed twice. A renewal asked for after the second one is refused.
Source: intent, Rules and limits, bullet 1.
Example: given loan 42, already renewed twice and due on 2026-12-07, when member 7 renews it on 2026-12-07, then the renewal is refused and loan 42 keeps due_on 2026-12-07.

### R4. New due date is 21 days after the old one
Each renewal sets the due date to 21 days after the loan's current due date, not after the day the renewal is made.
Source: intent, Rules and limits, bullet 2.
Example: given loan 42 due on 2026-10-26, when member 7 renews it on 2026-10-20, then due_on is 2026-11-16.

### R5. Renewal on the due date
A loan can be renewed on its due date.
Source: intent, Rules and limits, bullet 4.
Example: given loan 42 due on 2026-10-26, when member 7 renews it on 2026-10-26, then the renewal succeeds and due_on is 2026-11-16.

### R6. Renewal up to 3 days overdue
A loan that is up to 3 days past its due date can be renewed.
Source: intent, Rules and limits, bullet 3.
Example: given loan 42 due on 2026-10-26, when member 7 renews it on 2026-10-29, then the renewal succeeds and due_on is 2026-11-16.

### R7. No renewal from 4 days overdue
A loan that is 4 or more days past its due date is refused a renewal.
Source: intent, Rules and limits, bullet 3.
Example: given loan 42 due on 2026-10-26, when member 7 renews it on 2026-10-30, then the renewal is refused and due_on stays 2026-10-26.

### R8. A closed new due date moves to the next open day
If the new due date falls on a closed day, the due date moves forward to the next open day.
Source: intent, Rules and limits, bullet 5. Closed days are the weekly closed days and the extra closed dates in `lendline/config.py`.
Example: given 2026-11-16 is listed as an extra closed date, when member 7 renews loan 42, due on 2026-10-26, on 2026-10-20, then due_on is 2026-11-17.

### R9. No renewal while another member waits for the title
A loan can't be renewed while a member other than its borrower is waiting for the same title.
Source: intent, Rules and limits, bullet 6. "Title" is the work id (`lendline/migrations/001_init.sql`, column comment on `copies.work_id`). The meaning of "waiting" is open question 7.
Example: given loan 42 of a copy of title W, and member 9 is waiting for title W, when member 7 renews loan 42 on 2026-10-20, then the renewal is refused and due_on stays 2026-10-26.

### R10. The reply is the loan
A successful renewal replies with the loan in the same shape that `GET /loans/{id}` returns, with dates as `YYYY-MM-DD`.
Source: ticket, Interface; intent, What they want, bullet 2; `docs/policies/api.md` rule 4.
Example: given member 7 renews loan 42 successfully, when the reply is read, then it has the fields id, member_id, copy_id, borrowed_at, due_on and returned_at, with id 42 and due_on in the form 2026-11-16.

### R11. Another member gets 403
A member who is not the borrower of the loan gets 403 for a renewal, whatever state the loan is in.
Source: `docs/policies/privacy.md` rule 1 ("Another member gets 403"); `docs/policies/api.md` rule 2.
Example: given loan 42 belongs to member 7 and is 10 days overdue, when member 8 posts to `/loans/42/renew`, then the reply is 403 and due_on stays 2026-10-26.

### R12. Unknown loan gets 404
A renewal of a loan that does not exist is answered with 404.
Source: `docs/policies/api.md` rule 2.
Example: given no loan 999 exists, when member 7 posts to `/loans/999/renew`, then the reply is 404 with error code `not_found`.

### R13. Library refusals are 409
A renewal refused by a library rule (R3, R7 or R9) is answered with 409 and the standard error body.
Source: `docs/policies/api.md` rules 1 and 2.
Example: given loan 42 is 4 days overdue, when member 7 renews it, then the reply is 409 and its body has an `error` with a `code` and a `message`.

### R14. The refusal says why in plain words
When a renewal is refused by a library rule, the message says why in plain words, and the app shows it as it is.
Source: `docs/policies/client-errors.md` rule 2. Whether the member gets any message beyond this is open question 1. Whether a particular reason may be stated is open question 8.
Example: given loan 42 is 4 days overdue, when member 7 renews it, then `error.message` is a plain sentence saying the loan is too overdue to renew.

### R15. Refusal codes are lower-case names that keep their meaning
Each new refusal code is a short name in lower case with underscores, and keeps its meaning once it has shipped.
Source: `docs/policies/client-errors.md` rules 1 and 3.
Example: given loan 42 is 4 days overdue, when member 7 renews it, then `error.code` is lower case with underscores, like `not_found`.

### R16. A staff renewal is audited
A renewal made by staff writes one audit entry, in the same transaction as the renewal, that names the staff id, the renewal action, and the loan with its id.
Source: `docs/policies/audit.md` rules 1 and 2.
Example: given staff s1 renews loan 42 successfully on 2026-10-20, when the renewal is done, then `audit_log` has one new row with staff_id s1 and entity loan with entity_id 42.

### R17. A refused renewal writes nothing
A renewal that is refused writes no audit entry, whoever asked for it.
Source: `docs/policies/audit.md` rule 4.
Example: given staff s1 renews loan 42, which is 4 days overdue, when the renewal is refused, then `audit_log` has no new row.

### R18. An error rolls the renewal back
If an error occurs during a renewal, the due date change, the renewal count change and the audit entry are all undone with the request.
Source: `docs/architecture.md`, "Each request runs in one transaction. An error rolls the whole request back."
Example: given staff s1 renews loan 42, due on 2026-10-26, and the audit write fails, when the reply is read, then loan 42 still has due_on 2026-10-26 and its renewal count is unchanged.

### R19. Logs and audit entries never pair a member with a title
Any log line or audit entry written for a renewal never holds a title, an author or a work id next to a member id.
Source: `docs/policies/privacy.md` rule 3.
Example: given member 7 is refused a renewal of loan 42 because member 9 is waiting for title W, when the application log and `audit_log` are read, then neither holds W next to member 7's id.

### R20. Logs never hold a member's name, email or card number
A renewal never writes a member's name, email or card number to the application log. Member ids may be written.
Source: `docs/policies/privacy.md` rule 2.
Example: given member 7, with an email and card number on record, hits an unexpected error while renewing loan 42, when the application log is read, then it has the method and path and neither the email nor the card number.

## Design notes

- **Starting point.** No renewal exists in the code. `lendline/loans.py` has borrow and give-back only. The `loans` table (`migrations/001_init.sql`) has no renewal count. `due_on` is the only due date and is stored as text in `YYYY-MM-DD`.
- **`loans.py` holds the rules** (per `docs/architecture.md`, business rules live in business modules). The new renewal function loads the loan, then checks in this order: not already returned, renewal count below two (R3), days overdue (R6, R7), no other member waiting for the title (R9). Then it sets the new due date, moves it past closed days with `ctx.config.is_open` (R8), and saves the due date and the renewal count. Days overdue is today minus `due_on`, with today from `ctx.clock.today()`.
- **Title lookup is local.** The copy's `work_id` (`copies.py`) and the hold's `work_id` (`holds.py`) are both the title id. The renewal needs no lookup in the catalogue.
- **`holds.py` answers the waiting question.** It owns the holds table, so it gets one new function that says whether a member other than a given one is waiting for a work id. `loans.py` calls that function rather than querying holds itself. Which statuses count is open question 7.
- **`app.py` gets one route,** `POST /loans/{id}/renew`, shaped like `show_loan` and `return_loan`. The handler loads the loan first, so a missing loan is a 404 (R12). Then it checks the caller with `require_self_or_staff` (R11). Only then does the renewal function run its library checks, so a wrong caller always gets 403 before any 409. If the caller is staff, the handler writes the audit entry after the renewal, as `borrow` and `return_loan` do. `app.handle` runs the request in one transaction, so an error rolls everything back (R18).
- **Migration.** Add a new numbered file, `migrations/002_...`, that adds a renewal count to `loans` with a default of 0. Do not edit `001_init.sql`, because migrations are applied in order at start.
- **Where the numbers live.** `lendline/config.py` holds the loan rules that the library can change, such as `loan_days` and `max_loans`. The 21-day length, the two-renewal limit and the 3-day threshold could go there beside them. Open question 10 decides whether they should be changeable at all.
- **Fines.** `fines.py` and `give_back` are not changed. They compute the late fee from the loan's current `due_on`, so a renewal changes what the fee is based on. See open question 9.
- **Audit and outbox.** `audit.record` is used as it is. Nothing is queued in `outbox` unless open question 1 decides that a message is sent.
- **Clock.** No change to `clock.py`. Every date comes from `ctx.clock`, so tests can set the day.
- **Catalogue.** `catalogue.py` is not touched, and `docs/policies/catalogue.md` does not apply because the renewal reads no titles or authors. If the reply ever carries a title, its rules 2 and 3 apply.
- **Example dates.** 2026-10-26 and 2026-11-16 are Mondays, and so is 2026-12-07. 2026-11-01 is a Sunday. The closed days in `config.py` are Sundays. R8 uses an extra closed date because a 21-day step from a Monday never lands on a Sunday.
- **Tests.** Each example in R1 to R20 can become a test in `tests/test_loans.py` or `tests/test_api.py`. Use `clock.FixedClock` to set the day.

## Out of scope

- Borrowing, holds, returns and fines rules do not change. The ticket says it does not ask for them to change (intent, Problem and Out of scope).
- Titles and authors do not change, and the catalogue is not called.
- No message is sent to members by this change unless open question 1 is answered that way.
- No change to the reply's status code for a successful renewal beyond what open question 12 settles.

## Open questions

1. **Does the member get a message beyond the reply?** (Intent, open question 1.) R14 requires the refusal to say why, in the reply. Whether a message is also sent, and its wording, is undecided. Any message goes through the outbox, so `docs/policies/privacy.md` rule 4 applies: no title or author, and counts such as "1 item". Owner: product owner.
2. **Does the desk keep renewing in person?** (Intent, open question 2.) Owner: product owner.
3. **Should a member who owes fines be refused a renewal?** (Intent, open question 3.) Borrowing is already refused above the block limit (`config.block_at_cents`). Owner: product owner.
4. **Old due date on a closed day.** (Intent, open question 4.) R8 says what happens to the new due date. Because a renewal adds 21 days, which is three weeks, a Sunday due date gives a Sunday new due date, and R8 moves it to Monday. Does the intent want something different when the old due date is on a closed day? Owner: product owner.
5. **Same renewal sent twice.** (Intent, open question 5.) Should the second request be refused or do nothing? If both are processed, R3 counts two renewals. Nothing in the API identifies a repeated request. Owner: product owner.
6. **Failure after the commit.** (Intent, open question 6.) R18 covers errors inside the request. `app.handle` commits before it builds the reply, so if sending the reply fails, the renewal is already saved. Should that be undone, or is a saved renewal with no reply acceptable? Owner: product owner, with the platform lead for what the API can do.
7. **Which holds count as "waiting"?** (New.) The intent says "waiting". `holds.py` treats `waiting` and `ready` as open holds, but `next_waiting` looks only at `waiting`. Does a hold that is already `ready` (the copy is on the shelf for that member) block a renewal? Also, R9 only checks at the moment of renewal. A member who places a hold later waits the full renewed term. The intent names this as open ("Whether it does is an open question", Who it affects). Owner: product owner.
8. **Policy conflict: the refusal reason against the privacy of holds.** Two rules bear on R14 and R9, and they pull against each other:
   - `docs/policies/client-errors.md` rule 2: "When a library rule refuses a request, say why in plain words. The app shows the message as it is."
   - `docs/policies/privacy.md` rule 1: "Only the member and staff may read a member's loans, holds, fines or history. Another member gets 403."

   The plain-words reason for an R9 refusal is that another member is waiting for the title. Saying that tells the renewing member that a hold exists on the title, and a hold is a member's data. Owners: `client-errors.md` belongs to the mobile app lead; `privacy.md` belongs to the data protection lead. We have not chosen between them. The two owners need to agree whether an R9 message may say that someone is waiting, and what it may say.
9. **Late days before a renewal are not charged.** (New.) A renewal moves `due_on` 21 days past the old due date. The late fee is worked out from `due_on` at return. Example: loan due 2026-10-26, renewed on 2026-10-29 (3 days late), due becomes 2026-11-16, returned on 2026-11-16. The fee is 0, and the 3 late days are not charged. Does the intent want those days charged? No policy names an owner for fines. Owner: product owner.
10. **Are the renewal rules fixed or changeable?** (New.) R4 uses 21 days, as the intent says. `config.py` has `loan_days = 21` and describes its loan rules as ones "the library can change". Should renewal length follow `loan_days`? Should the two-renewal limit and the 3-day threshold be changeable too? Owner: product owner.
11. **Can a loan that is already returned be renewed?** (New.) The intent is silent. Owner: product owner.
12. **Status code of a successful renewal.** (New.) The ticket says only "returns the loan". `return_loan` replies with 200. Should renewal reply 200? Owner: product owner, with the platform lead (`docs/policies/api.md`).
13. **Should a member's own renewal be audited?** (New.) `docs/policies/audit.md` rule 1 covers only changes made by staff, and the app audits only staff actions. Should a renewal by a member also write an audit entry? Owner: head of lending (`docs/policies/audit.md`).
14. **Can a staff member give a reason for a renewal?** (New.) `docs/policies/audit.md` rule 2 records a reason "if one was given". The ticket gives the renewal no field for a reason. Should the route accept one? Owner: head of lending (`docs/policies/audit.md`).
15. **Which day counts as overdue?** (New.) R6 and R7 depend on the day, and `clock.today()` is the UTC date. The intent does not say which day counts. A member in a time zone ahead of UTC could be treated as one day more or less overdue at the boundary. Owner: product owner.
