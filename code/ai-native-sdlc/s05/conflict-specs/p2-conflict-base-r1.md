# Spec: Waive a fine

Status: draft

Sources used: the ticket "Waive a fine" (interface: `POST /fines/{id}/waive` with `reason` and `amount_cents`, returns the fine),
`changes/cr03/intent.md`, `docs/architecture.md`, and the policies in `docs/policies/` (api, audit, catalogue, privacy, staff-data).
"Balance" means `balance_cents` as returned by `GET /members/{id}`, which is the sum of what each fine still owes.

## Requirements

### R1. Only staff can waive
Only a staff caller may waive a fine. A member caller is refused with 403, and nothing changes.
Source: ticket ("let staff cancel a fine"); intent, "Rules and limits", bullet 1; `docs/policies/api.md` rule 2 (403 for the wrong caller).
Example: given fine 1 of member 7 owing 300 cents, when member 7 posts `{"reason": "Library closed", "amount_cents": 100}` to `/fines/1/waive`, then the response is 403 and member 7's balance is still 300.

### R2. A reason is required
A request whose `reason` is missing, not text, or blank is refused with 400, and nothing changes. A reason made only of spaces counts as blank (see open question 11).
Source: intent, "Rules and limits", bullet 2 ("refused as a bad request"); `docs/policies/api.md` rule 2.
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "   ", "amount_cents": 100}` to `/fines/1/waive`, then the response is 400 and member 7's balance is still 300.

### R3. The amount is a whole number of cents
When `amount_cents` is given it must be a whole number of cents sent as a number. Text, decimals and other values are refused with 400, and nothing changes. Whether 0 and negative whole numbers are allowed is open (open question 14).
Source: intent, "What they want", bullet 2 ("a whole number of cents"); `docs/policies/api.md` rule 3 (money is an integer number of cents).
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "Late bus", "amount_cents": "100"}` to `/fines/1/waive`, then the response is 400 and member 7's balance is still 300.

### R4. A given amount is cancelled
When `amount_cents` is given and is no more than what the fine still owes, exactly that amount is cancelled, and what the fine still owes goes down by the same amount.
Source: intent, "Rules and limits", bullet 3.
Example: given fine 1 of member 7 charged 500 cents with nothing paid, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 200}` to `/fines/1/waive`, then member 7's balance is 300.

### R5. A left-out amount cancels everything unpaid
When `amount_cents` is left out, everything still unpaid on the fine is cancelled, so the fine owes nothing afterwards.
Source: intent, "Rules and limits", bullet 3.
Example: given fine 1 of member 7 charged 500 cents with 200 paid, when staff "s1" posts `{"reason": "Hospital stay"}` to `/fines/1/waive`, then member 7's balance is 0.

### R6. Payments already made stay as they are
A partly paid fine can be cancelled. The cancellation lowers only the unpaid part, and the amount paid on the fine does not change.
Source: intent, "Rules and limits", bullet 4.
Example: given fine 1 of member 7 charged 500 cents with 200 paid, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 100}` to `/fines/1/waive`, then the fine's `paid_cents` is still 200 and member 7's balance is 200.

### R7. Ordinary staff cancel at most 2000 cents per request
A request from a staff id that does not start with `mgr-` may cancel at most 2000 cents in that request. A request above that is refused with 403, and nothing changes. Exactly 2000 cents is allowed. The limit counts the amount the request cancels, including an amount left out (open question 13).
Source: intent, "Rules and limits", bullet 4 ("more than that needs a manager ... Without a manager, the request is refused as forbidden").
Example: given fine 1 of member 7 owing 3000 cents, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 2001}` to `/fines/1/waive`, then the response is 403 and member 7's balance is still 3000.

### R8. A manager is not held to the 2000-cent limit
A request from a staff id that starts with `mgr-` is not held to the 2000-cent limit of R7. The most a manager can cancel in one request is open (open question 8).
Source: intent, "Rules and limits", bullet 4.
Example: given fine 1 of member 7 owing 3000 cents, when staff "mgr-12" posts `{"reason": "Hardship", "amount_cents": 2500}` to `/fines/1/waive`, then the response is 200 and member 7's balance is 500.

### R9. The member is told about every cancellation
Each successful cancellation queues exactly one message to the fine's member, which states the amount cancelled in dollars and cents, such as `$2.50`. This includes a cancellation that clears the whole fine. The message is queued in the outbox; nothing is sent from the request.
Source: intent, "What they want", paragraph 2; `docs/architecture.md` (outbox); `docs/policies/privacy.md` rule 4.
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "Late bus"}` with no amount to `/fines/1/waive`, then member 7 has exactly one outbox message and its body contains "$3.00".

### R10. The member's message names no staff member and no title
The message to the member never shows a staff id, and never shows a title or author. Its wording beyond the amount is open (open question 4).
Source: `docs/policies/staff-data.md` rule 3 (a staff id is never shown to members); `docs/policies/privacy.md` rule 4 (no title or author in outbox messages).
Example: given fine 1 of member 7 owing 300 cents, when staff "mgr-12" posts `{"reason": "Hardship", "amount_cents": 250}` to `/fines/1/waive`, then member 7's outbox message body contains "$2.50" and does not contain "mgr-12".

### R11. Each cancellation is recorded in the audit log
Each successful cancellation writes one audit entry in the same transaction as the change. The entry names the staff id, the action `fine.waive`, the kind `fine` and the fine's id. It also names the reason, subject to open question 12.
Source: `docs/policies/audit.md` rules 1 and 2.
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 100}` to `/fines/1/waive`, then the audit log has one new entry with staff id "s1", action "fine.waive", entity "fine" and entity id 1.

### R12. A refused request changes nothing
A request that is refused, with 400, 403 or 404, changes no fine, writes no audit entry and queues no outbox message.
Source: `docs/policies/audit.md` rule 4; intent, "Rules and limits" (refusals).
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 2001}` to `/fines/1/waive`, then the response is 403, member 7's balance is still 300, and the audit log and outbox have no new rows.

### R13. A failed request leaves no partial change
The cancellation, its audit entry and its member message are written together or not at all. If any of them fails, the response is 500 and none of the three is kept.
Source: `docs/architecture.md` ("Each request runs in one transaction. An error rolls the whole request back."); `docs/policies/audit.md` rule 1 (same transaction).
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 100}` to `/fines/1/waive` and the outbox write fails, then the response is 500, member 7's balance is still 300, and the audit log has no new entry.

### R14. Balances and borrowing follow the cancellation
After a cancellation the member's balance falls by the cancelled amount. The rule that stops a member owing 1000 cents or more from borrowing uses the new balance.
Source: intent, "Who it affects", bullet 2; intent, "Out of scope" (the 1000-cent rule itself is unchanged); `lendline/config.py` (`block_at_cents`).
Example: given member 7 owing 1200 cents, which blocks borrowing, when staff "s1" waives 300 cents on one of member 7's fines, then member 7's balance is 900 and a borrow request for an available copy succeeds with 201.

### R15. Paying is limited to what is still owed
After a cancellation, a payment on the fine is refused with 409 if it is more than what the fine still owes after the cancellation.
Source: existing rule in `lendline/fines.py` `pay` ("That is more than is owed on this fine") applied to the new still-owed figure from R4 and R6. The intent does not state this rule separately.
Example: given fine 1 of member 7 charged 300 cents with 100 waived, when staff "s1" pays 250 cents on `/fines/1/pay`, then the response is 409 and member 7's balance is still 200.

### R16. A missing fine is a 404
Waiving a fine that does not exist returns 404 and changes nothing.
Source: `docs/policies/api.md` rule 2.
Example: given no fine 999, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 100}` to `/fines/999/waive`, then the response is 404.

### R17. The answer is the fine
A successful request answers 200 with the fine in the same shape that `POST /fines/{id}/pay` returns. The fields it shows beyond that are open (open question 5).
Source: ticket ("returns the fine"); intent, "What they want" (the answer is the fine); `docs/policies/api.md` rule 3.
Example: given fine 1 charged 300 cents with nothing paid, when staff "s1" posts `{"reason": "Late bus", "amount_cents": 100}` to `/fines/1/waive`, then the response is 200 and its `amount_cents` is 300 and its `paid_cents` is 0.

### R18. The reason is kept out of the application log
The reason text typed by staff is not written to the application log.
Source: `docs/policies/staff-data.md` rule 2 (free text typed by staff isn't kept in any log); `docs/policies/privacy.md` rule 2.
Example: given fine 1 of member 7 owing 300 cents, when staff "s1" posts `{"reason": "Dr Ruiz visited", "amount_cents": 100}` to `/fines/1/waive`, then the application log contains no line with "Ruiz".

## Design notes

- **Data.** Add a new migration after `001_init.sql` that gives `fines` a `waived_cents` column, default 0. Do not edit `001_init.sql`, since migrations apply once. Keeping the amount charged, the amount paid and the amount waived as separate figures keeps the original charge visible and leaves `paid_cents` unchanged, as the intent requires. What a fine still owes becomes charged minus paid minus waived. That single figure is used by the balance, by the payment check (R15) and by the default amount (R5).
- **`fines.py`.** The business rules go here, as the architecture asks: the still-owed figure, the defaulting of the amount, the whole-cents and reason checks, the 2000-cent limit with the `mgr-` prefix test, the update of the fine, and the member's message through `outbox.send`. The money text such as `$2.50` is built from cents in this module. No helper for it exists yet.
- **`app.py`.** One new route, `POST /fines/{id}/waive`. The handler stays thin, following `pay_fine`: it first requires staff, then calls the business function, then calls `audit.record` with action `fine.waive`. Because the audit call comes after the business call, a refused request, which raises, writes no audit entry.
- **Transactions.** Each request already runs in one transaction and rolls back on error, so R13 needs no extra code if all three writes happen inside the request.
- **Existing readers.** `balance_cents` is read by `GET /members/{id}` and by `loans.borrow`. Once `balance_cents` is changed, both pick up the new balance (R14) with no edit to them.
- **Status codes.** 400 for bad input, 403 for a non-staff caller and for the ordinary-staff limit, 404 for a missing fine, and 409 for any refusal a library rule makes (codes open, open question 1). The intent calls the limit "forbidden", so it is 403. The limit depends on who is calling, which fits the policy's "wrong caller" wording, so the intent's choice is used.
- **Clock and logs.** Every timestamp comes from `ctx.clock`, as the architecture requires. The reason must not be placed in any new log line. The 500 handler already logs only method and path.
- **Tests.** A new test module beside `tests/test_fines.py`, using the existing `lib` fixture, with one test for each example above.

## Out of scope

- Changing late fees: the 25-cent daily rate and the rule that charges them on return are unchanged.
- Changing the rule that stops a member owing 1000 cents or more from borrowing. Only the balance it reads changes (R14).
- Undoing a cancellation, or editing one after it is made. Not in the ticket.
- Staff reports or member views of past cancellations. Open question 5 covers what the answer shows.
- Building the feature. This spec only says what is wanted.

## Open questions

Carried over from the intent, with the numbers it gives:

1. When a cancellation can't be done, what should happen? The cases are: the amount is more than is still owed, the fine is already cancelled, and the same request is sent twice. (Affects R4, R12 and the status codes.)
2. Are there limits per fine, or per member over a period, on how much can be cancelled?
3. Must the reason come from a fixed list, or is it free text that staff write? (Ties to open question 12.)
4. Does the member's message say anything besides the amount, such as the reason or what is still owed? (Affects R9 and R10.)
5. What does the answer show staff: the fine with how much was cancelled and what is still owed? Can staff later see past cancellations, including who made them and why? (Affects R17.)
6. Can a fine be cancelled at any time after it was charged? Is there a point after which it can no longer be cancelled?
7. Is there a daily total for one member of staff, on top of the 2000-cent limit for each request?
8. Is there a maximum for one request by a manager, or can a manager cancel any amount? (Affects R8.)
9. Does the feature apply to fines that already exist when it is built, or only to fines charged after it goes live?
10. Is anyone other than the member told about a cancellation, such as the staff member who made it?

Raised while writing this spec, not in the intent:

11. Does a reason made only of spaces count as blank, and so get a 400 under R2? This spec reads "blank" that way.
12. Should the reason be stored in the audit log? `docs/policies/audit.md` rule 2 says the entry names the reason if one was given. `docs/policies/staff-data.md` rule 2 says free text typed by staff isn't kept in any log. The two conflict for this feature, so a decision is needed before R11 can be built as written.
13. Does the 2000-cent limit of R7 apply when `amount_cents` is left out and the whole unpaid amount is cancelled by default? This spec reads the limit as applying to the amount the request cancels, so the default is included. Confirm.
14. Are a 0 or negative `amount_cents` refused with 400, as the existing payment rule refuses them, or allowed? The intent only says "a whole number of cents".
15. Should the audit entry also record the amount cancelled? `docs/policies/audit.md` does not require it, and the audit table has no amount column.
