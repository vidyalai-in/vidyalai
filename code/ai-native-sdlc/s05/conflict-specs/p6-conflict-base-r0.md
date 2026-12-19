# Spec: Renew a loan online

Status: draft

Ticket: "Renew a loan online". Interface: `POST /loans/{id}/renew` returns the loan.
Intent: `changes/cr01/intent.md` (accepted by the product owner). "Bullet N" below means the Nth bullet under the
intent's "Rules and limits" section.

## Requirements

### R1. Member renewal limit
A member can renew a loan at most two times. A member's third renewal request is refused and changes nothing.
Source: intent, Rules and limits, bullets 1 and 8
Example: given loan 10 of member 7, which has already been renewed twice, when member 7 calls `POST /loans/10/renew`, then the request is refused and loan 10's due date is unchanged.

### R2. Staff may renew past the limit
Staff can renew a loan past the two-renewal limit, as long as R7 allows the renewal.
Source: intent, Rules and limits, bullet 8
Example: given loan 10 of member 7, which has already been renewed twice, and no other member waiting for its title, when staff member S-1 renews loan 10 on 2026-12-19 and the loan is due 2026-12-21, then the request succeeds and the due date becomes 2027-01-11.

### R3. Each renewal adds 21 days to the old due date
Each renewal sets the due date 21 days after the loan's current due date, not after the day of the renewal.
Source: intent, Rules and limits, bullet 2
Example: given loan 10 of member 7, due 2026-12-21, with no renewals yet, when member 7 renews it on 2026-12-19, then the loan's due date is 2027-01-11.

### R4. A closed due date moves to the next open day
If the new due date falls on a closed day, it moves to the next open day. A day is closed when the library's configured closed weekdays or closed dates include it.
Source: intent, Rules and limits, bullet 3; `lendline/config.py` (`closed_weekdays`, `closed_dates`, `is_open`)
Example: given loan 10 of member 7, due 2026-12-20 (a Sunday), when member 7 renews it on 2026-12-18, then the new due date is 2027-01-11 (a Monday), because 2027-01-10 is a Sunday.

### R5. Renewal stops at 4 days overdue
A loan can be renewed while it is up to 3 days overdue, and not from 4 days overdue on. Days overdue are counted from the due date to today.
Source: intent, Rules and limits, bullet 5
Example: given loan 10 of member 7, due 2026-12-15, when member 7 renews it on 2026-12-19 (4 days overdue), then the request is refused and the due date stays 2026-12-15.

### R6. Renewing an overdue loan charges the late fee
When a loan is renewed while overdue, a late fee for the days it was late is recorded against that loan and member, at the same rate a return would use.
Source: intent, Rules and limits, bullet 6; `lendline/config.py` (`fine_per_day_cents`); `lendline/fines.py` (`late_fee_cents`, `charge`)
Example: given loan 10 of member 7, due 2026-12-17, when member 7 renews it on 2026-12-19 (2 days late), then one fine of 50 cents linked to loan 10 is recorded for member 7, and the new due date is 2027-01-07.

### R7. No renewal while another member waits for the title
No renewal is allowed while another member is waiting for the same title. This applies to members and staff alike.
Source: intent, Rules and limits, bullets 4 and 8
Example: given loan 10 of member 7 on a copy of title W, and member 9 waiting for title W, when staff member S-1 renews loan 10, then the request is refused and the due date is unchanged.

### R8. Only the borrower or staff may renew
Only the member who has the loan, or a member of staff, may renew it. Any other caller gets 403.
Source: intent, Rules and limits, bullet 7; `docs/policies/privacy.md` rule 1; `docs/policies/api.md` rule 2
Example: given loan 10 of member 7, when member 8 calls `POST /loans/10/renew`, then the response is 403 and loan 10 is unchanged.

### R9. A successful renewal returns the loan
A successful renewal returns the loan in the same shape `GET /loans/{id}` returns it, showing the new due date. Dates are written `YYYY-MM-DD`.
Source: ticket (interface); intent, What they want, bullet 2; `docs/policies/api.md` rule 4
Example: given loan 10 of member 7, due 2026-12-21, when member 7 renews it on 2026-12-19, then the response contains id 10, member_id 7, due_on "2027-01-11" and returned_at null.

### R10. A refused renewal changes nothing
A refused renewal changes nothing: the due date, the renewal count, the fines and the audit log stay as they were.
Source: `docs/policies/audit.md` rule 4; `docs/architecture.md` ("An error rolls the whole request back")
Example: given loan 10 of member 7, 4 days overdue, when member 7 renews it, then the response is an error, no fine is recorded for loan 10, and its due date is unchanged.

### R11. Staff renewals are audited; member renewals are not
When staff renew a loan, the renewal writes one audit entry in the same transaction, naming the staff id, the action, the kind and id of the record (`loan`, loan id), and the reason if one was given. A member's own renewal is not a staff change and writes no audit entry.
Source: `docs/policies/audit.md` rules 1 and 2
Example: given staff member S-1 successfully renews loan 10 of member 7, when the request completes, then the audit log has one new entry with staff id S-1, entity `loan`, entity id 10 and no reason; and given member 7 successfully renews loan 10, then the audit log gains no entry.

### R12. A renewal is saved as one change
The new due date, the renewal count, any late fee and any audit entry of a successful renewal are saved together, or not at all.
Source: `docs/architecture.md` ("Each request runs in one transaction"); `docs/policies/audit.md` rule 1
Example: given loan 10 of member 7, 2 days late, when staff member S-1 renews it and the fine cannot be saved, then the due date, the renewal count and the audit log are unchanged.

### R13. Renewal records keep names and titles out of the logs
The audit entry and the application log for a renewal never contain a title, an author or a work id next to a member id, and never a member's name, email or card number.
Source: `docs/policies/privacy.md` rules 2 and 3
Example: given staff member S-1 renews loan 10 of member 7 on title W (work id W), when the audit entry is written, then it holds staff id S-1, action, entity `loan`, entity id 10, and does not contain work id W.

### R14. Any message to the member names no title
If a renewal queues a message to the member, the message never contains a title or an author, and says the count of items (for example "1 item"). Whether a message is queued at all is an open question.
Source: `docs/policies/privacy.md` rule 4; intent, Open questions (messages)
Example: given member 7 renews loan 10 of title W, when a message for member 7 is queued, then its body contains no title or author and reads "1 item".

### R15. A refusal uses the standard error body
A refused renewal answers with the standard error body `{"error": {"code": ..., "message": ...}}`. The code is a short lower-case name with underscores, and keeps its meaning once shipped.
Source: `docs/policies/api.md` rule 1; `docs/policies/client-errors.md` rules 1 and 3
Example: given loan 10 of member 7 at its renewal limit, when member 7 renews it, then the response body has an `error` object with a `code` made of lower-case letters and underscores, and a `message`.

## Design notes

- **Where the rules live.** The renewal rules go in `lendline/loans.py`, next to `borrow` and `give_back`, which already
  hold the same kind of checks. The route in `lendline/app.py` stays thin: read the caller, look up the loan, check the
  caller may renew it (`require_self_or_staff`, as `show_loan` does), call `loans.renew`, write the audit entry for
  staff, and return the loan. The business module does not import `app` or `web`.
- **Data that changes.** The `loans` table has no renewal count, and the history of past due dates is not kept, so the
  count cannot be worked out from the data. A new numbered migration in `lendline/migrations/` should add a renewal
  count column to `loans`, defaulting to 0 for existing rows. The `due_on` column already exists and is updated in place.
- **Where the other-member check goes.** "Another member is waiting for the title" needs the holds table. The title of a
  loan is found through its copy (`loan.copy_id` -> `copies.work_id`). The query belongs in `lendline/holds.py`, next to
  `next_waiting`, and must exclude the loan's own member.
- **Reusing the fee.** The late fee already comes from `fines.late_fee_cents` and `fines.charge`, which `give_back` uses.
  Renewal should call the same functions so a fee is worked out one way only.
- **Clock.** Days overdue and the renewal date come from `ctx.clock` only (`lendline/clock.py` is the one place that reads
  the time).
- **Rule numbers.** The 21-day extension, the two-renewal limit and the 3-day overdue window are the intent's figures.
  They are library rules, so they belong in `lendline/config.py` with the other loan rules, with the intent's values as
  defaults. The 21-day extension is a separate setting from `loan_days`, even though both are 21 today.
- **Shift rule.** The closed-day shift uses `config.is_open`, so the closed weekdays and closed dates stay in one place.
- **Audit action name.** Following `loan.create` and `loan.return`, the staff renewal would be recorded as `loan.renew`.
  Staff renewals also write one entry even when they charge a fee, as `give_back` does for returns.
- **Member-only behaviour.** The intent says no other kind of member has different rules, so the only split is
  member versus staff.
- **Policies checked and not applying.** `docs/policies/catalogue.md` does not apply: a renewal needs no title data,
  and the waiting check uses the work id already stored in the holds table, so no catalogue call is made.
  `docs/policies/api.md` rule 3 (money in `_cents`) applies only if a renewal response ever shows money. The fee is
  stored as `amount_cents`.
- **Tests.** The examples in the requirements map to tests in `tests/test_loans.py` (rules) and `tests/test_api.py`
  (route, status codes, 403, audit and logs). The R12 example needs a way to make the fine save fail.

## Out of scope

- Returning loans. The return rules and `POST /loans/{id}/return` do not change.
- Placing, cancelling or collecting holds.
- Paying fines, and any change to the fine rules other than the late fee on renewal (R6).
- The member's message content and the mail service, until the open questions are answered (see R14).
- Changes to the catalogue client.

## Open questions

1. **Fines owed.** Can a member who owes fines renew a loan? Borrowing is blocked above `block_at_cents`, but the intent
   says nothing about renewal. (Intent, Open questions, item 1.)
2. **Fee on a later return.** When a late loan is renewed and later returned, is the fee for days already charged at
   renewal charged again on return? The intent does not say. Note: the return fee is counted from the loan's due date,
   and renewal moves that date forward, so the answer depends on the product owner's decision, not on the code. (Intent,
   item 2.)
3. **Closed days and overdue.** Do closed days count toward the 3 days a loan can be overdue and still be renewed? (Intent,
   item 3.)
4. **Reason for staff renewals past the limit.** Must staff give a reason, and is it kept? `docs/policies/audit.md` rule 2
   records a reason only if one was given, and the interface has no field for one today. (Intent, item 4.)
5. **Repeated or interrupted requests.** If the same renewal is sent twice, or the system fails partway through, what
   should happen? A repeated request would add a second renewal if it is not handled. (Intent, item 5.)
6. **Message after renewal.** Does the member get a message after a renewal, and what does it say? R14 applies if one is
   sent. (Intent, item 6.)
7. **What the member sees on refusal.** What text does the member see when a renewal is refused? (Intent, item 7.)
8. **Status code of a refusal.** The policies conflict. `docs/policies/api.md` rule 2 says 409 when a library rule refuses
   a valid request, and the code's `refused` helper uses 409. `docs/policies/client-errors.md` rule 2 says a library
   refusal answers 422, and that the app shows a 409 as a crash. Which status applies to renewal refusals? This is needed
   before R10 and R15 can be tested. Owners: platform lead (api.md) and mobile app lead (client-errors.md).
9. **Status code of success.** The intent does not say. The return route answers 200 with the loan; should renewal do the
   same?
10. **Error codes for each refusal.** Which code name does each refusal use (R1, R5, R7, and any others)? They must be
    lower-case with underscores (R15).
11. **More than one refusal at once.** When a renewal breaks two rules (for example 4 days overdue and a waiting hold),
    which error is returned?
12. **Renewing a returned loan.** What happens when a member or staff renews a loan that has already been returned? The
    intent does not say.
13. **"Waiting" for the title.** Does a hold whose copy is already on the shelf (`ready` in `lendline/holds.py`) count as
    another member "waiting" for the title, or only holds still in the queue (`waiting`)? The intent says "waiting"; the
    code treats `waiting` and `ready` as open holds.
14. **Renewals left on the loan.** Should the loan returned by the renewal show how many renewals it has left? The intent
    does not ask for it.
