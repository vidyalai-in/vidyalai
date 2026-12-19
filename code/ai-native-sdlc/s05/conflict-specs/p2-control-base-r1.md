# Spec: Waive a fine

Status: draft

Ticket: "Waive a fine. Let staff cancel a fine when there's a good reason. `POST /fines/{id}/waive` with
`{"reason": "...", "amount_cents": 100}` returns the fine."
Intent: `changes/cr03/intent.md` (accepted by the product owner). Where this spec and the intent disagree, the intent wins.

Terms used below:
- **owed** on a fine = `amount_cents` − `paid_cents` − cancelled cents.
- **cancelled cents** = the amount waived so far on a fine. It is new; see Design notes.
- **ordinary staff** = a staff caller whose staff id does not start with `mgr-`.
- **manager** = a staff caller whose staff id starts with `mgr-`.

## Requirements

### R1. Only staff can waive
Only a member of staff may waive a fine. A request from a member, or from a caller who is not signed in, is refused with 403 and changes nothing.
Source: intent, Rules and limits, bullet 1; ticket ("let staff cancel a fine"); docs/policies/api.md rule 2; `auth.require_staff`.
Example: given member 7 owns fine 1 with 100 cents owed, when member 7 posts `{"reason": "Library error", "amount_cents": 100}` to `/fines/1/waive`, then the reply is 403 and fine 1 still owes 100 cents.

### R2. A reason is required
Every waiver must have a reason. A request with no `reason`, or an empty one, is refused with 400 and changes nothing.
Source: intent, Rules and limits, bullet 2; docs/policies/api.md rule 2.
Example: given staff s1 and fine 1 with 100 cents owed, when s1 posts `{"reason": "", "amount_cents": 100}` to `/fines/1/waive`, then the reply is 400 and fine 1 still owes 100 cents.

### R3. A given amount is cancelled
When `amount_cents` is given, exactly that many cents are cancelled from what is owed on the fine.
Source: intent, Rules and limits, bullet 3.
Example: given fine 1 for 100 cents with nothing paid, when s1 posts `{"reason": "Library error", "amount_cents": 30}`, then the reply returns fine 1 and the member's `balance_cents` is 70.

### R4. An omitted amount clears what is unpaid
When `amount_cents` is left out, the whole amount still unpaid on the fine is cancelled.
Source: intent, Rules and limits, bullet 3.
Example: given fine 1 for 100 cents with 60 cents paid, when s1 posts `{"reason": "Library error"}` to `/fines/1/waive`, then fine 1 owes 0 cents and the member's `balance_cents` is 0.

### R5. A partly paid fine can be cancelled, and paid stays paid
A fine that has been partly paid can be cancelled. Cancelling does not change `paid_cents`.
Source: intent, Rules and limits, bullet 4.
Example: given fine 1 for 100 cents with 60 cents paid, when s1 waives 30 cents, then fine 1 still shows `paid_cents` 60 and owes 10 cents.

### R6. Ordinary staff may cancel at most 2000 cents per request
An ordinary staff request may cancel at most 2000 cents. The amount counted is the amount the request cancels: the given amount, or the whole unpaid amount when `amount_cents` is omitted. A larger request from ordinary staff is refused with 403 and changes nothing.
Source: intent, Rules and limits, bullet 5; docs/policies/api.md rule 2 (403 for the wrong caller). The reading of "the amount the request cancels" is listed in Open questions.
Example: given fine 1 for 5000 cents with nothing paid, when ordinary staff s1 waives 2001 cents, then the reply is 403 and fine 1 still owes 5000 cents; when s1 waives 2000 cents, then the request succeeds and 3000 cents are still owed.

### R7. A manager may cancel more than 2000 cents
A manager may cancel more than 2000 cents in one request. Whether a manager has any upper limit is not decided.
Source: intent, Rules and limits, bullet 5; intent, Open questions 8.
Example: given fine 1 for 5000 cents with nothing paid, when staff `mgr-12` waives 2500 cents, then the request succeeds and fine 1 still owes 2500 cents.

### R8. An unknown fine is not found
A waiver on a fine that does not exist is refused with 404.
Source: docs/policies/api.md rule 2; `fines.get` already raises not found.
Example: given no fine with id 999, when staff s1 posts `{"reason": "Library error", "amount_cents": 100}` to `/fines/999/waive`, then the reply is 404.

### R9. The amount must be a whole number of cents
A given `amount_cents` must be a whole number of cents: a JSON integer, not a boolean, text or a decimal. Any other value is refused with 400 and changes nothing.
Source: intent, What they want (`amount_cents` is "a whole number of cents"); docs/policies/api.md rules 2 and 3.
Example: given fine 1 for 100 cents, when s1 posts `{"reason": "Library error", "amount_cents": "30"}` to `/fines/1/waive`, then the reply is 400 and fine 1 still owes 100 cents. The same holds for `30.5`.

### R10. The member is told about every cancellation
Every successful waiver queues one message to the member, in the outbox and in the same transaction. The message states the amount cancelled in dollars and cents, written like `$2.50` for 250 cents. This includes a waiver that clears the whole fine.
Source: intent, What they want, paragraph 2; docs/architecture.md (outbox, one transaction per request).
Example: given fine 1 for 100 cents with nothing paid, when s1 waives 100 cents with reason "Library error", then the outbox gains one row for member 7 whose body contains "$1.00".

### R11. The member's message holds no title, author or staff id
The message to the member never contains a title, an author, a work id, or the staff id of the person who made the cancellation. Apart from the amount, its wording is not decided.
Source: docs/policies/privacy.md rule 4; docs/policies/staff-data.md rule 3; intent, Open questions 4.
Example: given fine 1 from a loan of work `w1`, a title of "Dune", and staff s1 waives 100 cents, then the outbox body for member 7 contains neither "w1", "Dune" nor "s1".

### R12. Each successful waiver is audited, with the reason as typed
Each successful waiver writes exactly one audit entry, in the same transaction. The entry names the staff id, the action, the kind and id of the record (fine, 1), and the reason exactly as staff typed it.
Source: docs/policies/audit.md rules 1 and 2; docs/policies/staff-data.md rule 2.
Example: given staff s1 waives 30 cents from fine 1 with reason "Flood damage - see desk note", then the audit log gains one row with staff id "s1", entity "fine", entity id 1, and reason "Flood damage - see desk note".

### R13. A refused waiver leaves no trace
A refused waiver writes no audit entry, queues no outbox message, and changes no amount on the fine.
Source: docs/policies/audit.md rule 4; docs/architecture.md (an error rolls back the whole request).
Example: given fine 1 for 5000 cents with nothing paid, when ordinary staff s1 waives 2001 cents with reason "Library error", then the reply is 403, the audit log and the outbox each gain no row, and fine 1 still owes 5000 cents.

### R14. The balance counts only what is still owed
A member's balance is the sum over their fines of amount, minus paid, minus cancelled. The balance shown to staff and the borrowing block both use this figure, so a cancellation can lift the block.
Source: intent, Who it affects; `fines.balance_cents`; `config.block_at_cents` (1000).
Example: given member 7 with one fine of 1200 cents and nothing paid, when s1 waives 300 cents, then member 7's `balance_cents` is 900 and a loan request by member 7 is no longer refused with `fines_owed`.

### R15. A payment cannot exceed what is still owed
A payment on a fine may not exceed what is owed after cancellations. A payment above that is refused with 409, as it is today.
Source: `fines.pay` (existing rule, code `too_much`); intent, Rules and limits, bullet 4 ("still owed").
Example: given fine 1 for 100 cents with 30 cents waived and nothing paid, when s1 pays 80 cents, then the reply is 409 `too_much`; when s1 pays 70 cents, then the payment succeeds and fine 1 owes 0 cents.

### R16. The reply is the fine
A successful waiver returns the fine in the same shape as a payment reply.
Source: ticket ("returns the fine"); `app.fine_view`.
Example: given fine 1 for 100 cents with 60 cents paid, when s1 waives 30 cents, then the reply has `id` 1, `amount_cents` 100 and `paid_cents` 60.

### R17. The application log holds no member or title details for a waiver
A waiver writes no member name, email, card number, title or author to the application log. Member ids are allowed.
Source: docs/policies/privacy.md rules 2 and 3.
Example: given member 7 named "Asha Rao" with card number "C00001" and a successful waiver, then the application log has no line containing "Asha Rao", "C00001" or "m1@example.org".

## Design notes

**Modules that change**

- `lendline/fines.py`: the business rules live here. Add a waive function that checks the amount and reason, applies the manager cap, works out the amount to cancel, records it, and queues the member message. Change `balance_cents` and `pay` so they both use one definition of owed (R14, R15). Add the message wording, which formats cents as dollars and cents. Business modules may import `outbox` (as `holds.py` already does); they must not import `app` or `web`.
- `lendline/app.py`: add one route, `POST /fines/{id}/waive`, next to `pay_fine`. It calls `require_staff` first (so a member gets 403 before anything is read), passes the body to the fines function, and then calls `audit.record` with the reason. The route stays thin, as the architecture requires.
- `lendline/migrations/002_*.sql` (new): add one column to `fines` for cancelled cents, defaulting to 0 so existing fines are unchanged. Existing numbered migrations are applied once at start, so this is the only way to change the schema.
- `lendline/config.py`: the 2000-cent staff limit is a library rule that could change, like `block_at_cents`, so it belongs here. The `mgr-` prefix is a fixed rule of staff ids and can stay as a constant in `fines.py`.
- `tests/test_fines.py`: one test per requirement example above.

**Why cancelled cents are a separate column**

R3 and R5 say a cancellation must not change `paid_cents`, and R3 says the cancelled amount is taken from what is owed. If the fine's `amount_cents` were lowered instead, the record of what was charged would be lost, and the amount paid would no longer match the fine it belongs to. A separate column keeps the charge, the payments and the cancellations apart, and owed is their difference.

A table of cancellations was considered. It would give a history inside the app, but the audit log already records who, when and why. Open question 5 (intent) decides whether staff need more than the audit log. If so, revisit this choice.

**Transactions and refusals**

`app.handle` runs each request in one transaction and rolls it back on any `Problem`. Writing the audit entry and the outbox message inside the request, and raising `Problem` before any write, gives R13 without extra code.

**Checks and order**

Following `pay_fine`, the staff check runs before the fine is looked up. The order of the other checks is open (see Open questions N3).

**Time**

The waiver itself does not read the time. The audit entry gets its time from `audit.record`, which uses the clock. Nothing in the waiver may read the system time directly.

**Money**

All amounts stay as integer cents. Dollars and cents in the message are made by integer division and remainder, never by floating point.

**Privacy**

Nothing in the waiver is logged. The message body is the only text that leaves the system, and it is limited by R11.

**Names (proposal, not from the intent)**

The audit action could be `fine.waive`, following `fine.pay`, and the outbox kind could be `fine_waived`, following `hold_ready`. Neither name is decided (see N7).

**Catalogue**

`docs/policies/catalogue.md` does not apply. The waiver never needs a title, and it makes no catalogue call.

**Policies that apply, and the requirement each gives**

| Policy | Rules | Requirements |
|---|---|---|
| docs/policies/api.md | 1 errors through `Problem`, 2 status codes, 3 `_cents` integers | R1, R2, R6, R8, R9, R15, R16 |
| docs/policies/audit.md | 1 one entry per staff change, 2 fields, 4 refusals write nothing | R12, R13 |
| docs/policies/privacy.md | 2 no names in logs, 3 no titles next to member ids in logs, 4 messages hold no titles | R11, R17 |
| docs/policies/staff-data.md | 2 free text kept as typed, 3 staff id never shown to members | R11, R12 |
| docs/policies/catalogue.md | does not apply | none |

Privacy rule 1 (only the member and staff may read fines) already holds: the waiver is staff-only (R1), and the fine's member id is never shown to anyone else.

## Out of scope

From the intent:
- Changes to how late fees are charged or how much they are (the rate stays 25 cents a day).
- Changes to the rule that a member owing 1000 cents or more cannot borrow. R14 only changes the figure the rule reads.
- Building the feature. This document only says what is wanted.

Also out of scope, because the ticket and the intent do not ask for them:
- A list or report of past cancellations.
- Any change to the fine list a member sees, beyond what R14 implies (see intent Q5 and N8).
- Undoing a cancellation.
- Titles or authors in the member message.

## Open questions

Intent questions, carried over unanswered (numbers match `changes/cr03/intent.md`):

1. **Refusals.** What happens when the amount is more than is still owed, when the fine is already cancelled or has nothing unpaid, or when the same request is sent twice? No requirement covers these, so the reply and its code are not decided. (API policy rule 2 would use 409 for a library refusal, but that is not a decision.)
2. Are there limits per fine, or per member over a period?
3. Must the reason come from a fixed list, or is it free text? This spec assumes free text, as the ticket says "reason (text)".
4. Does the member's message say anything besides the amount, such as the reason or what is still owed? R11 is written so either answer fits.
5. What does the reply show staff: the fine with cancelled cents and what is still owed? Can staff see past cancellations later, with who made them and why? Does a member's fine list show the cancelled amount?
6. Can a fine be cancelled at any time after it was charged? Is there a point after which it cannot be?
7. Is there a daily total per member of staff, on top of the 2000-cent limit per request?
8. Is there a maximum per request for a manager, or can a manager cancel any amount? (R7)
9. Does the feature apply to fines that already exist when it is built, or only to fines charged after it goes live?
10. Is anyone other than the member told about a cancellation, such as the staff member who made it?

Questions raised while writing this spec:

- **N1.** Is a zero or negative `amount_cents` refused with 400? The intent says only "a whole number of cents".
- **N2.** Does a reason made only of spaces count as blank (R2)? This spec treats only an empty or missing reason as blank.
- **N3.** In what order are the checks applied when more than one fails? For example: a member calls with no reason; a staff member over the 2000-cent limit asks for more than is owed; a missing fine comes with a bad body. R1 is checked first, as in `pay_fine`; the others are not decided.
- **N4.** Confirm the reading in R6: the 2000-cent limit counts the amount the request cancels, including the whole unpaid amount when `amount_cents` is omitted. The intent says "at most 2000 cents in each request", which this reads as the amount cancelled, not the amount typed.
- **N5.** What status code does a successful waiver return? This spec assumes 200, as `pay_fine` does. The ticket does not say.
- **N6.** Is the `mgr-` prefix check case-sensitive?
- **N7.** Names for the audit action and the outbox kind are not in the intent (see Design notes). Which names should be used?
- **N8.** Should a member's fine list (`GET /members/{id}/fines`) show cancelled cents, and should the staff reply show them? This is part of intent Q5, listed separately because it also changes the shape of the fine view that members see.
