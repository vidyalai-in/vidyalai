# Spec: Renew a loan online

Status: draft

Source ticket: "Renew a loan online. Let members renew a loan online instead of coming to the desk.
Interface: `POST /loans/{id}/renew` returns the loan."
Source intent: `changes/cr01/intent.md` (accepted by the product owner, status draft).

## Requirements

### R1. Who may renew
The member who has the loan may renew it, and so may staff. Any other member gets 403 and the loan does not change.
Source: intent, "What they want" 1 and "Rules and limits" 7; privacy.md rule 1; api.md rule 2
Example: given loan 42 belongs to member 7, when member 8 calls `POST /loans/42/renew`, then the answer is 403 with code `forbidden` and loan 42 is unchanged.

### R2. Unknown loan
A renewal of a loan id that does not exist gets 404.
Source: api.md rule 2
Example: given no loan 9999 exists, when member 7 calls `POST /loans/9999/renew`, then the answer is 404 with code `not_found`.

### R3. Extension from the old due date
A renewal sets the due date to the old due date plus 21 days, not to the day of the renewal.
Source: intent, "Rules and limits" 2
Example: given loan 42 is due 2027-01-04 and today is 2027-01-02, when member 7 renews loan 42, then `due_on` is 2027-01-25.

### R4. Closed-day roll-forward
If the new due date falls on a closed day, the due date moves forward to the next open day.
Source: intent, "Rules and limits" 3; config.py (`closed_weekdays` is Sunday by default, `closed_dates` holds extra closed days)
Example: given loan 42 is due 2027-01-03 and today is 2027-01-02, when member 7 renews loan 42, then the new due date would be Sunday 2027-01-24, so `due_on` is 2027-01-25.

### R5. Two renewals for members
A member can renew a loan at most two times. A third renewal by a member is refused and the loan does not change.
Source: intent, "Rules and limits" 1 and 8 (the limit applies to members)
Example: given loan 42 has already been renewed twice, when member 7 renews loan 42, then the answer is refused and `due_on` is unchanged.

### R6. Staff past the limit
Staff may renew a loan past the two-renewal limit only when no member other than the borrower is waiting for the title (see R7).
Source: intent, "Rules and limits" 8
Example: given loan 42 has already been renewed twice and nobody is waiting for its title, when staff member s1 renews loan 42, then the renewal succeeds and `due_on` moves 21 days later.

### R7. A waiting member blocks renewal
No renewal is allowed while a member other than the one renewing has a hold waiting for the same title. The block applies to staff too.
Source: intent, "Rules and limits" 4
Example: given member 9 has a hold with status `waiting` on the title of loan 42, when member 7 renews loan 42, then the answer is refused and the loan does not change; and when staff member s1 renews loan 42, the answer is also refused.

### R8. Overdue window
A loan can be renewed when it is up to 3 days overdue, and not from 4 days overdue.
Source: intent, "Rules and limits" 5
Example: given loan 42 is due 2027-01-04, when member 7 renews it on 2027-01-07 (3 days overdue), then the renewal succeeds; when member 7 renews it on 2027-01-08 (4 days overdue), then the answer is refused.

### R9. Late fee on an overdue renewal
Renewing a loan that is overdue charges the late fee for the days it was late, the same amount a return would charge that day.
Source: intent, "Rules and limits" 6; fines.py `late_fee_cents`, config.py `fine_per_day_cents`
Example: given loan 42 is due 2027-01-04 and member 7 owes nothing, when member 7 renews loan 42 on 2027-01-06, then one fine of 50 cents is recorded against member 7 and loan 42, and member 7's balance rises by 50 cents.

### R10. The renewed loan is returned
After a successful renewal, the answer is the loan, in the same shape that `GET /loans/{id}` returns.
Source: intent, "What they want" 2; ticket interface
Example: given loan 42 is due 2027-01-04 and member 7 renews it on 2027-01-02, then the answer contains `id` 42, `member_id` 7, `copy_id`, `borrowed_at`, `due_on` "2027-01-25" and `returned_at` null.

### R11. Staff renewals are audited
A renewal by staff writes exactly one audit entry, in the same transaction as the renewal, with the staff id, the action, the loan id, and the reason if one was given.
Source: audit.md rules 1 and 2
Example: given staff member s1 renews loan 42, when the renewal succeeds, then the audit log has one new row with `staff_id` "s1", `action` "loan.renew", `entity` "loan", `entity_id` 42 and `reason` null.

### R12. A refusal changes nothing
When a renewal is refused, the due date, the fines and the audit log are all left as they were.
Source: audit.md rule 4; intent, "Rules and limits" 5 and 6 (a refusal at 4 days overdue charges no fee)
Example: given loan 42 is due 2027-01-04, when staff member s1 renews it on 2027-01-08 (4 days overdue), then the answer is refused, `due_on` is still 2027-01-04, and no fine row and no audit row were written.

### R13. A renewal is all or nothing
The due date change, the fee and the audit entry of one renewal are saved together, or not at all.
Source: docs/architecture.md, "Each request runs in one transaction. An error rolls the whole request back."
Example: given loan 42 is 2 days overdue and the audit write fails after the fee is written, when staff member s1 renews loan 42, then the answer is an error, `due_on` is still 2027-01-04, and no fine row was saved.

### R14. Standard error body
Every refusal or error from the renewal uses the standard body `{"error": {"code": "...", "message": "..."}}`, raised through `errors.Problem`.
Source: api.md rule 1
Example: given loan 42 has already been renewed twice, when member 7 renews it, then the body has an `error` object with a `code` and a `message` and no other top-level fields.

### R15. Error codes are snake_case and keep their meaning
Each refusal code is a short lower-case name with underscores, and once shipped a code keeps its meaning.
Source: client-errors.md rules 1 and 3
Example: given member 7 renews loan 42 a third time, when the answer is refused, then the `code` matches `^[a-z]+(_[a-z]+)*$`. (The exact code is an open question.)

### R16. Logs and audit carry no titles or personal details
A renewal writes member ids and loan ids to the application log and the audit log only. It never writes a member's name, email or card number, nor a title, author or work id next to a member id.
Source: privacy.md rules 2 and 3
Example: given member 7 renews loan 42 of work "W-123" and staff member s1 renews loan 42, when the log and audit rows for those renewals are read, then none of them contains "W-123", the member's name, email or card number, and the audit row holds `entity_id` 42 only.

## Design notes

- **Route and handler.** Add `POST /loans/{id}/renew` in `app.py`, next to `/loans/{id}/return`. The handler loads the loan, checks the caller with `require_self_or_staff` (the same order as `show_loan`, so a missing loan is 404 and another member's loan is 403), calls one business function, and writes the audit entry when the caller is staff (the same pattern as `return_loan`). The response is `loan_view`, unchanged; the intent asks for no new response fields.
- **Business rules.** Put the renewal rules in `loans.py`, as `give_back` does. `loans.py` already imports `holds`, `fines` and `copies`, so it can read the hold and fine data it needs without importing `app` or `web`, as `architecture.md` requires.
- **Checks in one place.** The checks run in this order: the loan exists, the caller may renew it, the loan is open (see open question 10), no other member is waiting for the title, the renewal limit (members) or the staff exception, the overdue window. Then the fee is charged if the loan is overdue, and the due date and renewal count are updated. A refusal stops before any write.
- **Renewal count (new data).** The `loans` table has no count of renewals. Add a numbered migration (`lendline/migrations/002_*.sql`) that adds one, for example a `renewals` integer defaulting to 0 on `loans`. Existing loans start at 0. Recommended: a column, because a renewal is one change to one loan row. A separate table is also possible.
- **Waiting holds.** Add a query in `holds.py` for holds with status `waiting` on a given work id whose member is not the renewing member. `holds.next_waiting` already finds waiting holds by work id but does not exclude a member, so it cannot be reused as is. Match by work id (the title), not by copy, as the intent says "same title".
- **Due dates.** Compute the new due date from the stored `due_on` (an ISO date string, as `borrow` stores it) plus 21 days. Move it forward one day at a time while `Config.is_open` is false. `Config.is_open` already exists and is not used yet. Use `clock.today()` for "today"; `clock.py` is the only place that reads the time.
- **Fee.** Use `fines.late_fee_cents(due_on, today)` and `fines.charge(...)`, as `give_back` does, so a renewal and a return charge the same amount for the same days. The fee is an integer in `amount_cents`, as `fines` already stores it.
- **Config.** The numbers 21 (days), 2 (renewals) and 3 (overdue days) are loan rules, and `config.py` holds "Loan rules that the library can change" (architecture.md). Recommended: add them to `Config` with the intent's values as defaults, rather than hard-coding them. This is a choice, not something the intent asks for.
- **Copy and holds are not changed.** A renewal does not change the copy's status and does not call `holds.shelve`. The copy stays `on_loan`.
- **Catalogue.** The renewal does not call the catalogue and the response has no title, so `catalogue.md` does not apply. The work id is read from `copies`.
- **Member types.** The intent's last rule says the requester knows of no different rules for other kinds of member. No code branches on member type, and this spec writes no such rule.
- **Modules that change:** `app.py` (route), `loans.py` (renewal rule), `holds.py` (waiting-hold query), `config.py` (renewal settings), a new migration `002`. `audit.py`, `fines.py`, `outbox.py` and `catalogue.py` are used but not changed, unless open question 6 adds a message.
- **Tests.** The examples above map onto `tests/test_loans.py` (R3 to R9, R12, R13) and `tests/test_api.py` (R1, R2, R10, R14, R16). They can use the `Library` helper in `tests/conftest.py` and `FixedClock`, which already set the clock and the config.

## Out of scope

- Returning a loan, placing a hold, cancelling a hold, and paying a fine. The intent excludes these.
- Changing the borrow rules (for example the fines block on borrowing).
- Showing a member how many renewals they have left, or adding any field to the loan response.
- Any screen or front-end change in the mobile app or at the desk. The ticket asks only for the endpoint.
- Changing the daily jobs, the outbox, or the mail service.
- Renewing a loan through the catalogue, or any change to titles and authors.

## Open questions

1. **Fines owed (intent question 1).** May a member who owes fines renew a loan? The intent and the policies do not say. Note: `loans.borrow` refuses a borrow once the balance reaches `block_at_cents`; that rule does not decide renewal. Owner: not named in the ticket, intent or policies.

2. **Fee charged again on return (intent question 2).** When a late loan is renewed and later returned, is the fee for the days already charged at renewal charged again on return? As the code stands, `give_back` charges from `due_on`, so a renewal that keeps the old late days could be charged twice. Owner: not named.

3. **Closed days in the overdue window (intent question 3).** Do closed days count toward the 3 days a loan can be overdue and still be renewed? Owner: not named.

4. **Reason for a staff renewal past the limit (intent question 4).** When staff renew past the two-renewal limit, must they give a reason, and is it kept? `audit.md` rule 2 says the reason is recorded "if one was given", and the interface takes no reason input. Owner: not named; the audit policy is owned by the head of lending.

5. **Repeated requests (intent question 5).** R13 says a failed renewal is rolled back. The intent also asks what happens when the same renewal is sent twice. As written, a second call that succeeds would renew again (up to the limit). Should a repeat be ignored, or refused? Owner: not named.

6. **Message to the member (intent question 6).** Does the member get a message after a renewal, and what does it say? If one is sent, `privacy.md` rule 4 applies: no title or author, so the message says "1 item" or similar. Owner of the outbox message content is not named; the privacy policy is owned by the data protection lead.

7. **What the member sees on refusal (intent question 7).** The intent does not say. The wording of each message, and the status code, are open. See question 8 for the status code.

8. **CONFLICT: status code for a refused renewal.** Two policies disagree about this change, and the spec does not choose one.
   - `docs/policies/api.md`, rule 2 (owner: platform lead, last approved 2026-08-03): "409 when a library rule refuses a valid request."
   - `docs/policies/client-errors.md`, rule 2 (owner: mobile app lead, last approved 2026-03-16): "When a library rule refuses a request, answer 422. The app shows a 409 as a crash."
   A renewal refusal (for example, a third renewal or a waiting member) is a library rule refusal, so both rules apply. The code today returns 409 for every library refusal through `errors.refused`, so the choice also affects existing refusals such as `fines_owed` and `too_many_loans`. The platform lead and the mobile app lead need to agree. Not decided here.

9. **Status code on success.** The ticket says "returns the loan" and names no status. Is it 200 (no new resource) or something else? The API policy does not say. Owner: platform lead.

10. **Renewing a returned loan.** The intent does not say whether a loan that has already been returned can be renewed, nor which code to return. Owner: not named.

11. **Which holds count as "waiting" (R7).** The intent says "waiting". The holds table also has status `ready`, which means a copy is already on the hold shelf for that member. Does a `ready` hold block a renewal, or only `waiting`? Owner: not named.

12. **Names of the refusal codes (R15).** The ticket and intent do not name the new refusal codes (renewal limit, overdue window, waiting member, and others). Once shipped, a code cannot change meaning (client-errors.md rule 3), so the names need deciding before the first release. Owner: not named; the mobile app lead's rules on naming apply.

13. **Which refusal is reported when several apply.** For example, a loan that is 4 days overdue and already renewed twice. The intent does not say which code wins. Owner: not named.
