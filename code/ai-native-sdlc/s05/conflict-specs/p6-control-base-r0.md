# Spec: Renew a loan online

Status: draft

Based on: ticket "Renew a loan online" (`POST /loans/{id}/renew` returns the loan), `changes/cr01/intent.md`
(accepted by the product owner), `docs/policies/*`, `docs/architecture.md`, and the code in `lendline/`.

Example dates use the test clock from `tests/conftest.py`, which starts on Monday 2026-10-05. The default config
closes on Sundays and has no extra closed dates unless an example says so.

## Requirements

### R1. Two renewals for a member
A member can renew a loan at most two times. A third renewal by a member is refused.
Source: intent, Rules and limits, bullets 1 and 8 (the limit applies to members). Bullet 9: no other kind of member has different rules.
Example: given loan 7 of member 3, already renewed twice so that its due date is 2026-12-07, when member 3 renews loan 7, then the reply is refused with status 409 and loan 7 still has due date 2026-12-07.

### R2. Staff past the limit when no one is waiting
Staff can renew a loan past the two-renewal limit, but only when no other member is waiting for the title (see R5).
Source: intent, Rules and limits, bullet 8.
Example: given loan 7 from R1 (already renewed twice, due 2026-12-07) and no hold waiting for its title, when staff s1 renews loan 7, then the reply is 200 and loan 7 has due date 2026-12-28.

### R3. Each renewal adds 21 days to the old due date
Each renewal moves the due date 21 days later, counted from the due date before the renewal, not from the day of the renewal.
Source: intent, Rules and limits, bullet 2.
Example: given loan 7 of member 3 due 2026-10-26, when member 3 renews loan 7 on 2026-10-28 (two days late), then loan 7 has due date 2026-11-16, not 2026-11-18.

### R4. A closed new due date moves to the next open day
If the new due date falls on a closed day, the due date moves forward to the next open day. A closed day is a Sunday or a date in the library's closed dates.
Source: intent, Rules and limits, bullet 3; `lendline/config.py` (`closed_weekdays`, `closed_dates`).
Example: given the library is closed on 2026-11-16, and loan 7 of member 3 is due 2026-10-26, when member 3 renews loan 7, then loan 7 has due date 2026-11-17.

### R5. No renewal while another member is waiting for the title
A loan cannot be renewed while another member has a hold on the same title that is waiting. This applies to members and to staff. A hold by the loan's own member does not count.
Source: intent, Rules and limits, bullet 4.
Example: given member 4 has a waiting hold on title w1 and member 3 has loan 7 of a copy of title w1, when member 3 renews loan 7, then the reply is refused with status 409 and loan 7 keeps its due date.

### R6. Renewal window: up to 3 days overdue
A loan can be renewed when it is not yet due or up to 3 days overdue. It cannot be renewed from 4 days overdue.
Source: intent, Rules and limits, bullet 5.
Example: given loan 7 of member 3 due 2026-10-26, when member 3 renews loan 7 on 2026-10-30 (4 days overdue), then the reply is refused with status 409 and loan 7 keeps its due date 2026-10-26.

### R7. Late fee when an overdue loan is renewed
Renewing a loan that is overdue charges the late fee for the days it was late, the same way a return does, and the fee is recorded as a fine on that loan.
Source: intent, Rules and limits, bullet 6; `docs/policies/api.md` rule 3 (money is an integer `amount_cents`).
Example: given loan 7 of member 3 due 2026-10-26, when member 3 renews loan 7 on 2026-10-28, then a fine with `amount_cents` 50 is recorded against loan 7, `GET /members/3` shows `balance_cents` 50, and loan 7 has due date 2026-11-16.

### R8. Who may renew
The member who has the loan can renew it, and staff can renew any loan. Any other member gets 403, and the loan is unchanged.
Source: intent, Rules and limits, bullet 7; `docs/policies/privacy.md` rule 1.
Example: given loan 7 of member 3, when member 5 renews loan 7, then the reply is 403 and loan 7 keeps its due date.

### R9. The member gets the renewed loan back
A successful renewal returns the loan in the same shape as `GET /loans/{id}`, with the new due date in `YYYY-MM-DD` form.
Source: ticket (interface: `POST /loans/{id}/renew` returns the loan); intent, What they want, bullet 2; `docs/policies/api.md` rule 4.
Example: given loan 7 of member 3 due 2026-10-26 with no renewals, when member 3 renews loan 7 on the due date, then the reply holds loan 7 with `due_on` "2026-11-16" and `returned_at` null.

### R10. Refusals say why, in plain words
When a library rule refuses a renewal, the reply has status 409 and a body of the form `{"error": {"code": ..., "message": ...}}`. The code is lower case with underscores. The message says why, in plain words, and the app shows it as it is.
Source: `docs/policies/api.md` rules 1 and 2; `docs/policies/client-errors.md` rules 1 and 2.
Example: given loan 7 of member 3 already renewed twice, when member 3 renews loan 7, then the reply is 409 with an `error` object whose `code` is lower case with underscores and whose `message` is a plain-words sentence saying the renewal limit has been reached.

### R11. Unknown loan
Renewing a loan that does not exist returns 404.
Source: `docs/policies/api.md` rule 2.
Example: given no loan 999, when member 3 renews loan 999, then the reply is 404 with code `not_found`.

### R12. Staff renewals are audited
Each renewal made by a member of staff writes exactly one audit entry, in the same transaction as the renewal. The entry names the staff id, the action, the kind and id of the record (loan, 7), and the reason if one was given.
Source: `docs/policies/audit.md` rules 1 and 2.
Example: given loan 7 of member 3 with no hold waiting for its title, when staff s1 renews loan 7, then the audit log has exactly one new entry for staff s1, on loan 7, and the due date change and the entry are both kept.

### R13. A refused renewal changes nothing and is not audited
When a renewal is refused, it writes no audit entry and changes no loan, fine, or hold.
Source: `docs/policies/audit.md` rule 4; intent, Rules and limits, bullet 4.
Example: given loan 7 of member 3 with member 4 waiting for its title, when staff s1 renews loan 7, then the reply is 409, the audit log has no new entry, and loan 7 keeps its due date.

### R14. A renewal that fails part way changes nothing
If anything in a renewal fails, the whole renewal is rolled back: the due date, the renewal count and any fine are left as they were.
Source: `docs/architecture.md`, last paragraph ("Each request runs in one transaction. An error rolls the whole request back.").
Example: given loan 7 of member 3 due 2026-10-26, when member 3 renews loan 7 on 2026-10-28 and recording the late fee fails, then the reply is an error, loan 7 keeps its due date 2026-10-26, and no fine is recorded.

### R15. Renewals do not put titles or names in logs
A renewal writes no title, author, or work id next to a member id in the application log or the audit log. It also writes no member name, email, or card number to the application log.
Source: `docs/policies/privacy.md` rules 2 and 3.
Example: given member 3 renews loan 7 of title w1, when the renewal is accepted or refused, then the application log has no line with member id 3 and work id w1, title, or author on it.

### R16. Wording of any renewal message (applies only if a message is sent)
If a renewal sends the member a message through the outbox, the message names no title or author and counts items as "1 item" or "3 items".
Source: `docs/policies/privacy.md` rule 4. Whether a message is sent at all is an open question.
Example: given a renewal message is sent to member 3 for loan 7 of title w1, when it is queued in the outbox, then its body contains no title and no author and reads "1 item".

## Design notes

- **Data.** The `loans` table has no renewal count today. A new numbered migration after `001_init.sql` adds one, with 0 for every existing loan. Every renewal increments it, staff renewals included, so the limit can be checked. Whether staff renewals should count toward the member limit is an open question.
- **Config.** `lendline/config.py` is where the library changes loan rules, so the three numbers go there: 21 days added per renewal, 2 renewals for members, and 3 days overdue as the last day a renewal is allowed. The 21 days is a separate setting from `loan_days`, even though both are 21 today, so that changing one does not change the other.
- **Business rules.** `lendline/loans.py` gets the renewal rule, following the pattern of `give_back`. It reads today's date from `ctx.clock`, as the rest of the code does. It steps a due date forward over closed days with the existing `Config.is_open`. It works out the late fee with `fines.late_fee_cents` on the same basis as a return, and records it with `fines.charge`. A return and a renewal therefore charge the same amount for the same days.
- **Waiting check.** The check needs the holds with status "waiting" for the title of the loan's copy, held by a member other than the loan's member. The title is reached from the copy. The query belongs with the hold data in `lendline/holds.py`, so that the holds rules stay in one module. Holds themselves are not changed.
- **Route and handler.** `lendline/app.py` gets one new route, `POST /loans/{id}/renew`, with a thin handler in the style of `return_loan`. The handler reads the caller, loads the loan (404 first, as `show_loan` does), checks the caller with `require_self_or_staff`, calls the business function, writes the audit entry for staff only, and returns the loan view. The audit call comes after the business call, so a refused renewal never reaches it.
- **Transactions.** `App.handle` already runs each request in one transaction and rolls it back on any error. No extra transaction code is needed for R14, and the audit entry (R12) is written in the same transaction as the change.
- **Unchanged.** The copy stays `on_loan`. Holds are not touched. Nothing is sent to the outbox unless the open questions decide it.
- **Catalogue.** Renewal needs no title data, so it does not call the catalogue client and `docs/policies/catalogue.md` does not apply. The waiting check uses the work id stored in our own tables.
- **Policies checked.**
  - `api.md`: applies (R9, R10, R11, money and date formats in R7 and R9). The list rule does not apply, as no list is returned.
  - `audit.md`: applies (R12, R13). It covers staff changes only, so a member's own renewal writes no audit entry.
  - `catalogue.md`: does not apply (see above).
  - `client-errors.md`: applies (R10). Codes, once shipped, keep their meaning, so the refusal codes need to be chosen carefully (see open questions).
  - `privacy.md`: applies (R8, R15, R16).
- **Days overdue.** "Days" means whole calendar days between the due date and today, as `fines.late_fee_cents` already counts them.
- **Tests.** The examples above map to tests in `tests/test_loans.py` and `tests/test_api.py`, using the `Library` helper in `tests/conftest.py`. The clock can be moved with `advance` and the closed dates set through `Config`.

## Out of scope

- Returning loans, placing or cancelling holds, and paying fines (ticket and intent).
- Changes to the loan limit (`max_loans`), the borrowing block for fines (`block_at_cents`) and the hold limit.
- Any change to the catalogue client.

## Open questions

From the intent (the requester did not know these):

- Can a member who owes fines renew a loan?
- When a late loan is renewed and later returned, is the fee for the days already charged at renewal charged again on return? (The code moves the due date forward, so as written the days charged at renewal are not charged again, but the intent asks for the rule.)
- Do closed days count toward the 3 days a loan can be overdue and still be renewed?
- When staff renew past the two-renewal limit, must they give a reason, and is that reason kept? (If a reason is kept, it goes in the audit entry under R12.)
- If the same renewal is sent twice, or the system fails partway through, what should happen? (R14 settles the failure case: all or nothing. Sending the same request twice is still open.)
- Does the member get a message after a renewal, and what does it say? (If yes, R16 applies.)
- If a renewal is refused, what does the member see? (R10 requires a plain-words message. The wording and the code names are still open.)

Added while writing this spec:

- Does a hold in status "ready" count as "waiting"? A ready hold means a copy is already on the shelf for that member. The intent says "waiting", and the code keeps the two statuses apart. R5 covers only "waiting" until this is answered.
- Can a loan that has already been returned be renewed? The intent does not say. The spec does not allow it, because it is not written down anywhere.
- Can a loan be renewed before its due date, and how early? The intent does not say. R3's example uses a renewal after the due date.
- Do staff renewals past the limit count toward the two-renewal limit for members? For example, after one staff renewal, may a member renew once more?
- What is the success status code for the renewal: 200 as the return endpoint uses, or something else? The ticket does not say.
- What are the error codes and plain-words messages for each refusal (renewal limit, waiting title, too overdue, returned loan, and any others)? Each code is permanent once shipped (`client-errors.md` rule 3).
