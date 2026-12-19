# Spec: Renew a loan online

Status: draft

Source ticket: `POST /loans/{id}/renew` returns the loan. Let members renew a loan online instead of coming to the desk.
Source intent: `changes/cr01/intent.md` (accepted by the product owner). Bullet numbers below count the bullets under
"Rules and limits" in that file, because the intent does not number them.

## Requirements

### R1. Renew endpoint
`POST /loans/{id}/renew` renews the loan named in the path, if the rules below allow it, and returns the loan.
Source: ticket, Interface; intent, What they want, bullet 1
Example: given member 3 has loan 7 with due date 2027-01-08, not renewed before, when member 3 posts `/loans/7/renew` on 2027-01-06, then the reply is the loan with `due_on` "2027-01-29".

### R2. Two renewals at most
A loan can be renewed twice; a third renewal is refused and changes nothing.
Source: intent, Rules and limits, bullet 1
Example: given loan 7 with due date 2027-02-19 that has already been renewed twice, when member 3 renews it on 2027-02-10, then the renewal is refused and loan 7 still has due date 2027-02-19.

### R3. New due date is 21 days after the old one
Each renewal sets the new due date to the old due date plus 21 days, not the day of the renewal plus 21 days.
Source: intent, Rules and limits, bullet 2
Example: given loan 7 with due date 2027-01-08, when member 3 renews it on 2027-01-06, then the due date is 2027-01-29 and not 2027-01-27.

### R4. Renewal allowed up to 3 days overdue
A loan that is up to 3 days past its due date can be renewed.
Source: intent, Rules and limits, bullet 3
Example: given loan 7 with due date 2027-01-08, when member 3 renews it on 2027-01-11 (3 days overdue), then the renewal succeeds and the due date is 2027-01-29.

### R5. Renewal refused from 4 days overdue
A loan that is 4 or more days past its due date cannot be renewed; the renewal is refused and changes nothing.
Source: intent, Rules and limits, bullet 3
Example: given loan 7 with due date 2027-01-08, when member 3 renews it on 2027-01-12 (4 days overdue), then the renewal is refused and loan 7 keeps due date 2027-01-08.

### R6. Renewal allowed on the due date
A loan can be renewed on its own due date.
Source: intent, Rules and limits, bullet 4
Example: given loan 7 with due date 2027-01-08, when member 3 renews it on 2027-01-08, then the renewal succeeds and the due date is 2027-01-29.

### R7. Closed days move the new due date forward
If the new due date falls on a closed day, it moves to the next open day. A closed day is a weekday in `Config.closed_weekdays` (Sunday today) or a date in `Config.closed_dates`.
Source: intent, Rules and limits, bullet 5; `lendline/config.py` (`is_open`)
Example: given `closed_dates` contains 2027-01-29 and loan 7 has due date 2027-01-08, when member 3 renews it on 2027-01-06, then the new due date is 2027-01-30 (Saturday, open).

### R8. Not while another member is waiting for the title
A loan cannot be renewed while a hold by a different member is waiting for the same title (the same `work_id`). The renewal is refused and changes nothing. A hold by the renewing member itself does not block it.
Source: intent, Rules and limits, bullet 6
Example: given loan 7 of work "w1" with due date 2027-01-08, and member 4 has a hold with status "waiting" on work "w1", when member 3 renews loan 7 on 2027-01-06, then the renewal is refused and loan 7 keeps due date 2027-01-08.

### R9. Only the borrower or staff
A member can renew only their own loans. Staff can renew any loan. Another member who tries gets 403 and the loan is unchanged.
Source: intent, Rules and limits, bullet 7; `docs/policies/privacy.md` rule 1; `docs/policies/api.md` rule 2
Example: given loan 7 belongs to member 3, when member 4 posts `/loans/7/renew`, then the reply is 403 and loan 7 keeps its due date; when staff "s1" posts the same request on 2027-01-06, then the renewal succeeds.

### R10. The reply is the loan, with dates in the standard format
The reply shows the loan in the same fields as `GET /loans/{id}`: `id`, `member_id`, `copy_id`, `borrowed_at`, `due_on`, `returned_at`. Dates are `YYYY-MM-DD`.
Source: ticket, Interface; intent, What they want, bullet 2; `docs/policies/api.md` rule 4
Example: given loan 7 is renewed as in R1, then the reply has `due_on` "2027-01-29", `returned_at` null, and `copy_id` equal to the copy the loan was made with.

### R11. A refused renewal changes nothing
When a renewal is refused, the due date, the renewal count, the copy status and the audit log stay as they were.
Source: `docs/policies/audit.md` rule 4; `docs/architecture.md` ("An error rolls the whole request back")
Example: given loan 7 is 4 days overdue, when staff "s1" renews it, then the reply is an error, loan 7 keeps its due date, and `audit_log` has no new row.

### R12. A renewal is all or nothing
Each renewal runs in one transaction. If any step fails, including the audit write in R13, the due date and renewal count stay as they were.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back.")
Example: given loan 7 with due date 2027-01-08, when staff "s1" renews it on 2027-01-06 and the audit write raises an error, then the reply is an error and loan 7 keeps due date 2027-01-08 and renewal count 0.

### R13. Staff renewals are audited
When a member of staff renews a loan, exactly one audit entry is written in the same transaction. It names the staff id, the action `loan.renew`, the kind `loan` and the loan id. A renewal by the member does not write an audit entry. Renewal has no reason, so the reason is left empty.
Source: `docs/policies/audit.md` rules 1, 2
Example: given loan 7, when staff "s1" renews it on 2027-01-06, then `audit_log` gains one row with staff_id "s1", action "loan.renew", entity "loan", entity_id 7; and when member 3 renews loan 7 instead, `audit_log` gains no row.

### R14. Logs carry ids only
Nothing the renewal writes to the application log names a member's name, email or card number, and nothing puts a title, author or work id next to a member id.
Source: `docs/policies/privacy.md` rules 2, 3
Example: given member 3 renews loan 7 of work "w1" on 2027-01-06, when the application log is captured, then it does not contain the member's name, email, card number, or "w1".

### R15. Messages to members name counts, not titles
If a renewal queues a message to a member, the body uses a count such as "1 item" and never contains a title or an author. (Whether a message is queued at all is an open question.)
Source: `docs/policies/privacy.md` rule 4; intent, Open questions, bullet 1
Example: given a renewal queues a message to member 3 for loan 7 of work "w1" (title "Title of w1"), then the outbox body starts with "1 item" and does not contain "Title of w1" or "w1".

### R16. Refusals use the standard error body and snake_case codes
A refused renewal answers with `{"error": {"code": ..., "message": ...}}`, where the code is a short lower-case name with underscores. The HTTP status is an open question (see below).
Source: `docs/policies/api.md` rule 1; `docs/policies/client-errors.md` rule 1
Example: given loan 7 has been renewed twice, when member 3 renews it again, then the reply body has an `error` object whose `code` is a lower-case snake_case string and whose `message` is a text string.

## Design notes

- **Route (`lendline/app.py`).** Add `POST /loans/{id}/renew` next to `POST /loans/{id}/return`. The handler stays thin, as `docs/architecture.md` asks: read the caller, load the loan, check `require_self_or_staff` against its `member_id`, call one function in `loans.py`, write the audit entry if the caller is staff, and return `loan_view`. It follows `show_loan`, so an unknown loan id gives 404 for any caller and a loan of another member gives 403.
- **Rules (`lendline/loans.py`).** A new `renew` function holds R2 to R8 and computes the new due date. It reads "today" from `ctx.clock`, because `clock.py` is the only module that reads the time. It runs inside the request's transaction (R12).
- **Waiting holds (`lendline/holds.py`).** Add a query for waiting holds on a `work_id` by members other than the renewing one (R8). `loans.py` already imports `holds`, so there is no new import cycle. Use the `work_id` of the loan's copy, which is in `copies`, so no catalogue call is needed.
- **Renewal count (`lendline/migrations/002_renewals.sql`).** Add a column to `loans` for the number of renewals, `NOT NULL DEFAULT 0`, so existing loans start at 0. The count changes in the same transaction as the due date, so R11 and R12 hold. A new migration file is the only way the schema changes; existing migrations are not edited.
- **Renewal limits (`lendline/config.py`).** The limits the library may change (two renewals, 3 days of overdue grace) belong in `Config`, next to `max_loans` and `block_at_cents`. The 21 days: see open questions about whether to reuse `loan_days`.
- **Refusals (`lendline/errors.py`).** The existing `refused()` helper builds a 409, which every current library refusal uses. Its status is the subject of an open question, so do not change `refused()` until that is decided, since a change would affect borrowing and holds too.
- **Audit (`lendline/audit.py`).** Use `audit.record` with action `loan.renew`, which follows `loan.create` and `loan.return`. The renewal writes no other audit rows.
- **Copies and holds state.** A renewal does not change `copies.status` (the copy stays `on_loan`) and does not change any hold.
- **Catalogue.** `docs/policies/catalogue.md` does not apply to this change, because nothing the renewal returns needs a title. If a later change adds a title to the reply or to a message, the catalogue rules apply then.
- **Tests.** Each Example above can become a test in `tests/test_loans.py`, using the existing `Library` fixture and `FixedClock`.

## Out of scope

- Changing borrowing, holds, returns or fines (the ticket says these do not change). This includes the existing borrow rules, such as the fines block at `block_at_cents`.
- A way to renew at the desk, or any change to the desk process (open question).
- Mobile app screens. The app lead handles the screen side.
- Renewal history, or a list of renewals.
- Sending a confirmation message to the member, unless the open question on messages is decided.
- Changes to the catalogue service.

## Open questions

Policy conflict (not chosen here):

1. **Status code for refused renewals: 409 or 422?**
   - `docs/policies/api.md` rule 2: "409 when a library rule refuses a valid request."
   - `docs/policies/client-errors.md` rule 2: "When a library rule refuses a request, answer 422. The app shows a 409 as a crash."
   - Owners: `api.md` is owned by the platform lead; `client-errors.md` is owned by the mobile app lead.
   - Today every library refusal in the code is 409 (`lendline/errors.py` `refused()`, and `tests/test_loans.py` and `tests/test_holds.py`). Changing the renewal status alone would split the codes, and changing `refused()` would change borrowing and holds too.
   - Needs a decision by both owners before R16 can name a status.

Undecided by the ticket, intent and policies:

2. **Refusal messages and whether the member is told** (intent open question 1). Also whether a renewal queues any message (R15).
3. **Desk renewals** (intent open question 2): does the desk keep renewing in person?
4. **Fines** (intent open question 3): should a member who owes fines be stopped from renewing, as in `borrow`, which uses `block_at_cents`? If yes, is the threshold the same?
5. **Old due date on a closed day** (intent open question 4). Also: `loans.borrow` sets the due date to today plus 21 days without moving it off a closed day, so existing loans can have a Sunday due date. Should renewal also apply R7 to the old due date?
6. **Duplicate renewal** (intent open question 5): should a second identical request be refused or do nothing? The renewal count rule (R2) would refuse it the second time, which is not the same as doing nothing.
7. **Lost reply after commit** (intent open question 6). R12 covers a failure inside the request. The request commits before the reply is sent, so if the reply is lost after the commit, the renewal has happened and the member does not know. The intent asks whether that is acceptable. Not decided.
8. **Staff and the limits**: the intent says staff can renew, not whether the limits in R2, R4, R5 and R8 apply to staff or whether staff can override them.
9. **Renewed loans that are already returned**: can a loan with `returned_at` set be renewed? The intent is silent. Current draft refuses nothing about this.
10. **Overdue days**: are "3 days" and "4 days" calendar days or open days? `fines.late_fee_cents` counts calendar days, which is a precedent, but the intent does not say.
11. **Is a "ready" hold waiting?** R8 uses "waiting" as the status. `holds.OPEN` also includes "ready", which means a copy is already on the shelf for another member. Does a ready hold block renewal?
12. **Length of the renewal**: fixed at 21 days, or its own setting? `Config.loan_days` is also 21 and is the length of a loan. The intent says 21 days; it does not say whether a later change to the loan period should change renewals too.
13. **Success status code**: the ticket says only "returns the loan". `POST /loans/{id}/return` returns 200. Should the renewal return 200 too?
14. **Error code names** for each refusal (R2, R4, R5, R8, R9 and any other refusal). They become part of the app's contract and cannot change once shipped (`client-errors.md` rule 3), so the mobile app lead should agree them.
