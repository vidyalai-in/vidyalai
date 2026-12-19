# Spec: Waive a fine

Status: draft

Inputs: the ticket "Waive a fine"; `changes/cr03/intent.md`; `docs/architecture.md`; `docs/policies/api.md`,
`audit.md`, `catalogue.md`, `privacy.md`, `staff-data.md`; `lendline/fines.py`, `app.py`, `auth.py`, `outbox.py`,
`audit.py`, `holds.py`, `loans.py`, `errors.py`, `migrations/001_init.sql`.

"Intent bullet N" means the Nth bullet under "Rules and limits" in the intent. The intent has no numbered rules.

## Requirements

### R1. Route and reply
`POST /fines/{id}/waive` takes a JSON body with `reason` and an optional `amount_cents`, and on success replies 200 with the fine.
Source: ticket, Interface; intent, What they want.
Example: given fine 1 for 100 cents with nothing paid, when staff `s1` posts `{"reason": "Library closed that week", "amount_cents": 40}` to `/fines/1/waive`, then the reply is 200 and its `id` is 1.

### R2. Staff only
Only a staff caller may cancel a fine; a member is refused with 403 and nothing changes.
Source: intent, Rules and limits, bullet 1; API policy, rule 2 (403 for the wrong caller).
Example: given fine 1 for 100 cents owed by member 3, when member 3 posts `{"reason": "Mistake", "amount_cents": 40}` to `/fines/1/waive`, then the reply is 403 and `GET /members/3` still shows `balance_cents` 100.

### R3. Reason required
A request with no `reason`, or a blank one, is refused with 400. (What counts as blank is open; see G2.)
Source: intent, Rules and limits, bullet 2; API policy, rule 2 (400 for a malformed request).
Example: given fine 1 for 100 cents owed by member 3, when staff `s1` posts `{"amount_cents": 40}` with no reason, then the reply is 400 and `GET /members/3` still shows `balance_cents` 100.

### R4. Whole number of cents
An `amount_cents` that is not a whole number, such as 40.5 or the text "40", is refused with 400.
Source: intent, What they want (`amount_cents`, a whole number of cents); API policy, rule 3 (money is an integer number of cents).
Example: given fine 1 for 100 cents owed by member 3, when staff `s1` posts `{"reason": "Closed", "amount_cents": 40.5}`, then the reply is 400 and `GET /members/3` still shows `balance_cents` 100.

### R5. Given amount is cancelled
When `amount_cents` is given, exactly that many cents are cancelled from what is still owed.
Source: intent, Rules and limits, bullet 3.
Example: given fine 1 for 100 cents with nothing paid, when staff `s1` waives with `amount_cents` 40, then `GET /members/3` shows `balance_cents` 60.

### R6. Omitted amount cancels the whole unpaid amount
When `amount_cents` is left out, the whole amount still unpaid is cancelled.
Source: intent, Rules and limits, bullet 3.
Example: given fine 1 for 100 cents with 60 cents paid, when staff `s1` waives with only a reason, then `GET /members/3` shows `balance_cents` 0.

### R7. Paid amount does not change
Cancelling all or part of a partly paid fine does not change how much has been paid.
Source: intent, Rules and limits, bullet 4.
Example: given fine 1 for 100 cents with 60 cents paid, when staff `s1` waives 40 cents, then the reply shows `paid_cents` 60.

### R8. Ordinary staff can cancel up to 2000 cents
An ordinary staff member can cancel up to 2000 cents in one request, and 2000 itself is allowed.
Source: intent, Rules and limits, bullet 5.
Example: given fine 1 for 5000 cents with nothing paid, when ordinary staff `s1` waives 2000 cents, then the reply is 200 and `GET /members/3` shows `balance_cents` 3000.

### R9. More than 2000 cents needs a manager
A request to cancel more than 2000 cents by a staff id that does not start with `mgr-` is refused with 403 and changes nothing. (The 403 status follows the intent's word "forbidden"; see C2.)
Source: intent, Rules and limits, bullet 5.
Example: given fine 1 for 5000 cents with nothing paid, when ordinary staff `s1` waives 2001 cents, then the reply is 403 and `GET /members/3` still shows `balance_cents` 5000.

### R10. A manager can cancel more than 2000 cents
A request by a staff id that starts with `mgr-` may cancel more than 2000 cents in one request. (Whether there is a ceiling is open; see Q8.)
Source: intent, Rules and limits, bullet 5.
Example: given fine 1 for 5000 cents with nothing paid, when manager `mgr-7` waives 2500 cents, then the reply is 200 and `GET /members/3` shows `balance_cents` 2500.

### R11. The member is told about every cancellation
Each successful cancellation, including one that clears the whole fine, queues one outbox message to the fine's member saying how much was cancelled, written like `$2.50`.
Source: intent, What they want, paragraph 2.
Example: given fine 1 for 250 cents owed by member 3, when staff `s1` waives with no amount, then the outbox gains one row for member 3 whose body contains `$2.50`.

### R12. The message names no title, author, or staff id
The outbox message for a cancellation contains no title, no author, and no staff id.
Source: privacy policy, rule 4 (outbox messages never contain a title or an author); staff-data policy, rule 3 (a staff id is never shown to members).
Example: given fine 1 charged on a loan of a copy of "Dune", when staff `mgr-7` waives 25 cents, then the new outbox body contains neither "Dune" nor "mgr-7".

### R13. Each cancellation is audited
Each successful cancellation writes one audit entry that names the staff id, the action, the kind `fine` and the fine's id, and the reason as given.
Source: audit policy, rules 1 and 2; staff-data policy, rule 1 (staff are identified by staff id).
Example: given fine 1, when staff `s1` waives 40 cents with reason "Library closed that week", then the audit log gains one row with `staff_id` `s1`, `entity` `fine`, `entity_id` 1 and `reason` "Library closed that week".

### R14. Fine change, audit entry, and message are saved together
The fine change, its audit entry and its outbox message are saved in one transaction, so if any one of them fails, none of them is saved.
Source: audit policy, rule 1 (the entry is written in the same transaction as the change); architecture ("each request runs in one transaction").
Example: given fine 1 for 100 cents, when a waive of 40 cents fails while the outbox message is being written, then `GET /members/3` still shows `balance_cents` 100 and the audit log gains no row.

### R15. The reason is kept as typed
The reason is stored exactly as staff typed it: not trimmed, shortened, or translated.
Source: staff-data policy, rule 2.
Example: given fine 1, when staff `s1` waives 40 cents with reason "  Flood  " (two spaces on each side), then the audit entry's `reason` is "  Flood  " with those spaces kept.

### R16. A refused request changes nothing
A refused request changes no fine, writes no audit entry, and queues no outbox message.
Source: audit policy, rule 4 (a refused action writes nothing); intent, Rules and limits, bullets 1, 2 and 5.
Example: given fine 1 for 5000 cents with nothing paid, when ordinary staff `s1` waives 2001 cents with a reason, then `GET /members/3` still shows `balance_cents` 5000 and the audit log and outbox gain no rows.

### R17. An unknown fine is refused
A waive on a fine id that does not exist is refused with 404 and changes nothing.
Source: API policy, rule 2 (404 for something that does not exist).
Example: given no fine 999, when staff `s1` posts a valid waive to `/fines/999/waive`, then the reply is 404 and the audit log gains no row.

### R18. The balance goes down, and borrowing follows it
The member's balance goes down by the amount cancelled, and the existing rule that stops a member who owes 1000 cents or more from borrowing applies to the new balance.
Source: intent, Who it affects; intent, Out of scope (the borrowing rule itself does not change).
Example: given member 3 owes 1200 cents from fine 1 with nothing paid, when staff `s1` waives 300 cents, then `GET /members/3` shows `balance_cents` 900 and member 3 can borrow a copy (201).

### R19. Member names stay out of the application log
This change writes no member name, email, or card number to the application log.
Source: privacy policy, rule 2.
Example: given member 3 named "Asha Rao", when staff `s1` waives 40 cents, then no application log line contains "Asha Rao" or member 3's email address.

### R20. The audit entry names no member
The audit entry for a cancellation names no member id, title, author, or work id; it holds only the fields listed in R13.
Source: privacy policy, rule 3 (no titles, authors or work ids next to a member id in the audit log); audit policy, rule 2.
Example: given the cancellation in R13, then the audit row has only the columns `staff_id`, `action`, `entity`, `entity_id`, `reason` and `at`.

### R21. Refusals use the standard error body
Each refusal replies with `{"error": {"code": ..., "message": ...}}`, raised through the shared error type and not built by hand.
Source: API policy, rule 1.
Example: given fine 1 for 5000 cents, when ordinary staff `s1` waives 2001 cents, then the reply body has an `error` object with a `code` and a `message`.

## Design notes

- **Route and handler (`app.py`).** Add one route, `POST /fines/{id}/waive`, shaped like the existing `pay_fine`: read the caller, require staff before the fine is read (so a member gets 403 first), read the body, call one function in `fines.py`, record the audit entry, and return the fine view. Handlers stay thin, as the architecture requires.
- **Business rules (`fines.py`).** The new function holds the checks for R3 to R10, the owed calculation and the update. It follows `pay`: validate the amount as a non-boolean integer, then check it against what is owed. The 409 refusal for an amount above what is owed is not decided yet (see Q1), so this module should not fix its status code until Q1 is answered.
- **Who is a manager (`auth.py`).** "Manager" is a property of the caller, derived from the staff id prefix `mgr-`. It belongs with `Caller`, since `auth.py` already answers who is calling.
- **Data (new migration `002_*.sql`).** Add a column to `fines` that records how much was cancelled, with a default of 0. Do not edit `001_init.sql`: migrations run once each. Keeping `amount_cents` as the charge keeps the late fee record true, and `paid_cents` stays as it is (R7). Owed is then `amount_cents - paid_cents - cancelled`.
- **Every place that computes owed.** `fines.balance_cents` (read by `GET /members/{id}` and by `loans.borrow`) and `fines.pay` (its "more than is owed" check) both need the new term. If `pay` is left unchanged, a payment could exceed what is owed.
- **Outbox (`outbox.py`).** `outbox.send` is used unchanged. The new message kind should follow the naming of the existing `hold_ready` kind in `holds.py`. Formatting cents as `$X.YY` is a pure function and needs no clock.
- **Audit (`audit.py`).** `audit.record` already takes `reason`, so no change is needed. The action name should follow the existing `fine.pay` pattern (for example `fine.waive`); the exact name is a choice for the implementer.
- **One transaction.** `app.handle` already wraps each request in `BEGIN` and `COMMIT` and rolls back on any error. That gives R14 with no extra code.
- **Reply (`fine_view`).** The reply uses `fine_view`, which lists its fields explicitly. Any field added for Q5 must not carry a staff id, because `GET /members/{id}/fines` returns the same view to members (staff-data policy, rule 3).
- **Unchanged.** `give_back`, `late_fee_cents` and the 1000-cent borrowing check in `loans.py` are not changed. Only the balance they read changes.
- **Policies checked.**
  - API policy: rules 1 to 4 apply (R21, R17, R3/R4/R9, R1); rule 5 (lists) does not, since no list is returned.
  - Audit policy: rules 1, 2 and 4 apply (R13, R14, R16); rule 3 (scheduled jobs) does not, since no job calls this.
  - Catalogue policy: does not apply. The change does not look up titles or work ids.
  - Privacy policy: rules 2, 3 and 4 apply (R19, R20, R12); rule 1 is met by R2, since a member gets 403 and no fine data.
  - Staff-data policy: rules 1, 2 and 3 apply (R13, R15, R12).
- **Tests.** The examples above are written so they can become tests in `tests/test_fines.py`, which already has the fixture and helpers they need.

## Out of scope

- Changing how late fees are charged or how much they are (intent, Out of scope).
- Changing the rule that stops a member who owes 1000 cents or more from borrowing (intent, Out of scope).
- Building the feature. This spec only says what is wanted (intent, Out of scope).
- Reversing a cancellation. The ticket does not ask for it.

## Open questions

Questions from the intent. The requester did not answer these, so they are open and not assumed here.

1. (Intent Q1) What happens when a cancellation can't be done: the amount is more than is still owed, the fine is already cancelled, or the same request is sent twice? The existing `pay` refuses an amount above what is owed with 409 `too_much`. No status code or error code is chosen for waive. See also C2.
2. (Intent Q2) Are there limits per fine, or per member over a period, on how much can be cancelled?
3. (Intent Q3) Must the reason come from a fixed list, or is it free text that staff write? The ticket says `reason` (text), so this spec requires non-blank text (R3).
4. (Intent Q4) Does the member's message say anything besides the amount, such as the reason or what is still owed? If it includes the reason, see C1.
5. (Intent Q5) What does the reply show: the fine with how much was cancelled and what is still owed? Can staff later see past cancellations, including who made them and why?
6. (Intent Q6) Can a fine be cancelled at any time after it was charged? Is there a point after which it can no longer be cancelled?
7. (Intent Q7) Is there a daily total for one member of staff, on top of the 2000-cent limit for each request?
8. (Intent Q8) Is there a maximum for one request by a manager, or can a manager cancel any amount?
9. (Intent Q9) Does the feature apply to fines that already exist when it is built, or only to fines charged after it goes live?
10. (Intent Q10) Is anyone other than the member told about a cancellation, such as the staff member who made it? The staff id is never shown to members in any case (R12).

Gaps the intent and policies do not settle:

- **G1. Zero and negative amounts.** The intent says `amount_cents` is "a whole number of cents" but does not say whether 0 or a negative value is refused. The existing `pay` refuses both with 400. Waive has no decision yet.
- **G2. Blank reason.** Does a reason of only spaces count as blank (R3)? The intent does not say.
- **G3. Omitted amount above the staff cap.** The intent says ordinary staff can cancel "at most 2000 cents in each request", and that an omitted amount cancels "the whole amount still unpaid". When the unpaid amount is over 2000 cents and an ordinary staff member omits the amount, these two rules disagree: refuse with 403 (as R9 would), or cancel 2000 cents? Decide which.
- **G4. Order of checks.** When more than one check fails, which reply is given? For example: a member sending no reason (400 or 403?), a staff member sending no reason and an amount over 2000 (400 or 403?), or a missing fine for a member caller (403 or 404?).
- **G5. Money format.** The intent shows `$2.50`. It does not say how amounts of $1,000 or more are written (for example `$1,000.00` or `$1000.00`), which matters once a manager can cancel large amounts.
- **G6. "Good reason".** The intent says a good reason is required, but the rule it states is only that a non-blank reason is present (R3). Whether anything beyond that is checked is not stated.

Policy conflicts. Each one is listed with both rules quoted and the owner of each.

- **C1. Titles in the outbox versus staff free text.** This only matters if Q4 is answered yes.
  - Privacy policy, rule 4 (owner: data protection lead): "Messages in the outbox go out by post, text and email, where others may see them. They never contain a title or an author."
  - Staff-data policy, rule 2 (owner: head of personnel): "Free text typed by staff is kept as it was typed. Don't shorten or translate it."
  - If the message includes the reason, staff can type a title into it, and the code cannot both keep the text as typed and keep titles out of the message. The spec avoids the conflict for now: the message holds only the amount (R11, R12). The owners need to decide before Q4 is answered.
- **C2. Status code for the 2000-cent limit.** The 403 in R9 follows the intent's word "forbidden".
  - API policy, rule 2 (owner: platform lead): "403 for the wrong caller ... 409 when a library rule refuses a valid request."
  - Intent, Rules and limits, bullet 5 (owner: the product owner, who accepted the intent): an ordinary staff member asking for more than 2000 cents is "refused as forbidden".
  - Neither document says whether this limit is a "wrong caller" check (403) or a "library rule" (409). If it is a library rule, R9 and R16 change their status code to 409. The owners need to confirm which applies.
