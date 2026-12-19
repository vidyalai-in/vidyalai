# Spec: Waive a fine

Status: draft

Ticket: "Waive a fine". Let staff cancel a fine when there's a good reason. Interface:
`POST /fines/{id}/waive` with `{"reason": "...", "amount_cents": 100}`, returns the fine.
Intent: `changes/cr03/intent.md` (accepted by the product owner). Where this spec says "intent, What they want
bullet N" it means the Nth bullet under that heading in the intent; the intent's rules are unnumbered.

## Requirements

### R1. Only staff can waive
Only a caller with a staff id may waive a fine. A member's request is refused with 403, even for their own fine, and the fine is not changed.
Source: intent, What they want bullet 1 ("Staff can waive a fine"); API policy rule 2 (403 for the wrong caller); Privacy policy rule 1.
Example: given a member 7 who owes fine 77 of 500 cents with nothing paid, when member 7 posts `{"reason": "Library error", "amount_cents": 100}` to `/fines/77/waive`, then the reply is 403 and fine 77 still shows `waived_cents` 0.

### R2. A waiver needs a reason
A waiver is made only when a reason is given. A reason that is missing, empty or only spaces is refused with 400 and nothing is waived.
Source: intent, Rules and limits bullet 1 ("only made when there is a good reason"); intent, What they want bullet 5 ("A blank reason is refused"); API policy rule 2 (400 for a malformed request).
Example: given fine 77 of 500 cents with nothing paid, when staff "s-4471" posts `{"reason": "   ", "amount_cents": 100}`, then the reply is 400 with error code `bad_request` and fine 77 still shows `waived_cents` 0.

### R3. Partial waiver
`amount_cents` is the part of the fine to waive, and a waiver of part of a fine is allowed.
Source: intent, What they want bullet 2.
Example: given fine 77 of 500 cents with nothing paid, when staff "s-4471" waives 100 cents with a reason, then the reply is 200 with `amount_cents` 500, `paid_cents` 0 and `waived_cents` 100, and member 7's `balance_cents` is 400.

### R4. Waiver covers the unpaid rest after a payment
A waiver may be made after part of the fine has been paid, and it covers only the unpaid part of the fine.
Source: intent, What they want bullet 3.
Example: given fine 77 of 500 cents with 200 cents already paid, when staff "s-4471" waives 300 cents with a reason, then the reply is 200 with `paid_cents` 200, `waived_cents` 300 and member 7's `balance_cents` is 0.

### R5. Omitted amount waives the whole unpaid rest
If `amount_cents` is left out, the whole amount still unpaid on the fine is waived.
Source: intent, What they want bullet 4.
Example: given fine 77 of 500 cents with 200 cents already paid, when staff "s-4471" posts only `{"reason": "Duplicate charge"}`, then the reply is 200 with `waived_cents` 300 and `paid_cents` 200.

### R6. A waiver is not a payment
Making a waiver never changes the amount paid on the fine.
Source: intent, Rules and limits bullet 2.
Example: given fine 77 of 500 cents with nothing paid, when staff "s-4471" waives 100 cents with a reason, then the reply shows `paid_cents` 0 and `waived_cents` 100.

### R7. Staff may waive up to 2000 cents per waiver
Any member of staff may make a waiver of up to 2000 cents. The limit applies to each waiver on its own, not to the total of a fine's waivers or to a day.
Source: intent, Rules and limits bullet 3.
Example: given fine 88 of 5000 cents with nothing paid, when staff "s-4471" waives 2000 cents with a reason, then the reply is 200 with `waived_cents` 2000.

### R8. Waivers over 2000 cents need a manager
A waiver of more than 2000 cents needs a manager. A caller whose staff id starts with `mgr-` is a manager. For any other staff id, the request is refused with 403, and nothing is waived. The size tested is the amount actually waived, so a waiver with `amount_cents` left out is tested against the unpaid rest (R5).
Source: intent, Rules and limits bullet 4; API policy rule 2 (403 for the wrong caller).
Example: given fine 88 of 5000 cents with nothing paid, when staff "s-4471" waives 2001 cents with a reason, then the reply is 403 and fine 88 still shows `waived_cents` 0; and when staff "mgr-12" waives 2001 cents with a reason, then the reply is 200 with `waived_cents` 2001.

### R9. A waiver lowers the balance and can unblock borrowing
A waiver reduces what the member owes by the amount waived, and the member's balance is what the library uses to refuse new loans.
Source: intent, Who it affects bullet 3; `lendline/config.py` (`block_at_cents` = 1000, "no new loans once this much is owed"); `lendline/loans.py` (borrow).
Example: given member 7 with one unpaid fine of 1200 cents (above the 1000-cent block, so the member cannot borrow), when staff "s-4471" waives 300 cents of that fine with a reason, then member 7's `balance_cents` is 900 and a loan of a free copy to member 7 succeeds with 201.

### R10. The member is told how much was waived
When a waiver is made, one message is queued for the member, and it states the amount waived in the form `$2.50`. The message names no title, author or work id, and no reason.
Source: intent, What they want bullet 6; Privacy policy rule 4 (outbox messages never contain a title or an author); intent, Open question 5 (reason not decided, so it is left out).
Example: given member 7 with fine 77 of 500 cents unpaid, when staff "s-4471" waives 250 cents with reason "Library error", then the outbox has a new row for member 7 whose body contains "$2.50" and does not contain "Library error".

### R11. Staff ids are never shown to members
The member's message and every fine a member can read never contain the staff id of the person who made the waiver.
Source: Staff data policy rule 3 ("A staff id is never shown to members"); Staff data policy rule 1.
Example: given member 7 with fine 77 unpaid, when staff "s-4471" waives 250 cents with a reason, then the new outbox body for member 7 does not contain "s-4471", and `GET /members/7/fines` shows fine 77 without "s-4471" anywhere in the reply.

### R12. Every waiver is recorded in the audit log
Each successful waiver writes one audit entry in the same transaction as the change. The entry names the staff id, the action (`fine.waive`), the kind and id of the record (`fine`, the fine's id), and the reason given. The entry's `at` is in UTC with a `Z`.
Source: Audit policy rules 1 and 2; API policy rule 4 (times in UTC with `Z`). The reason being stored conflicts with Staff data policy rule 2 — see Open question 10.
Example: given fine 77 of 500 cents with nothing paid, when staff "s-4471" waives 100 cents with reason "Library error" at 2026-10-05T10:00:00 UTC, then the audit log has one new row with `staff_id` "s-4471", `action` "fine.waive", `entity` "fine", `entity_id` 77, `reason` "Library error" and `at` "2026-10-05T10:00:00Z".

### R13. A refused waiver changes nothing
When a waiver is refused for any reason, the fine, the balance, the outbox and the audit log stay exactly as they were.
Source: Audit policy rule 4 ("A refused action writes nothing"); Architecture ("An error rolls the whole request back").
Example: given fine 88 of 5000 cents with nothing paid, when staff "s-4471" (not a manager) waives 2001 cents with a reason, then the reply is 403, and the fine, the outbox and the audit log have no change from before the request.

### R14. An unknown fine is a 404 in the standard error body
A waiver for a fine that does not exist is refused with 404, and the error uses the standard error body with a code and a message.
Source: API policy rules 1 and 2 (404 for something that doesn't exist; errors use `{"error": {"code", "message"}}`).
Example: given no fine 999, when staff "s-4471" posts `{"reason": "Library error"}` to `/fines/999/waive`, then the reply is 404 with `error.code` "not_found".

### R15. Amounts are integer cents
`amount_cents`, when given, must be a whole number of cents; any other type is refused with 400. The reply reports the amount as `waived_cents`, which is also in cents.
Source: API policy rule 3 (money is an integer number of cents, in a field that ends in `_cents`); API policy rule 2.
Example: given fine 77 of 500 cents with nothing paid, when staff "s-4471" posts `{"reason": "Library error", "amount_cents": "100"}`, then the reply is 400 and fine 77 still shows `waived_cents` 0.

### R16. No personal or reason text in the application log
Making a waiver writes nothing to the application log that contains a reason, a member's name, email or card number, or a title, author or work id.
Source: Privacy policy rules 2 and 3; Staff data policy rule 2 ("Free text typed by staff isn't kept in any log").
Example: given member 7 named "Asha Rao" with card number "C00001", when staff "s-4471" waives 100 cents with reason "Library error", then the application log captured during the request contains none of "Asha Rao", "C00001" and "Library error".

## Design notes

These describe the modules and data that change, and why. They are suggestions for the builder, not requirements.

- **Data (`lendline/migrations/`, new migration after `001_init.sql`):** add a `waived_cents` total to `fines`, defaulting to 0. Each waiver adds to it. Per-waiver detail lives in the audit entry (R12). A separate waivers table would also work if Open question 14 needs one row per waiver; the balance rule would then sum that table instead.
- **`lendline/fines.py`:** this is where the waiver rules sit: the reason check, the 2000-cent limit and the manager check, the default to the unpaid rest, and the writing of `waived_cents`. Keep the 2000-cent limit as a constant here, not in `config.py`, because the intent does not say the library can change it. The manager check needs the caller's staff id passed in as an argument; `fines.py` should not import `auth.py` or `app.py`.
- **Owed amount:** the owed amount of a fine becomes amount minus paid minus waived. `balance_cents` (used by `borrow` in `loans.py` and by `show_member`) must use it (R9). `pay` also checks "more than is owed" against amount minus paid; it must use the same owed amount, or a payment could exceed what is still owed after a waiver. Payment recording is otherwise out of scope.
- **Routes (`lendline/app.py`):** add `POST /fines/{id}/waive`, next to `pay_fine`, following its pattern: read the caller, require staff (R1), read the body, call `fines`, write the audit entry, return the fine. Return 200, as `pay` does. The fine view gains `waived_cents`; it must not gain the staff id (R11).
- **Order of checks (recommended):** caller is staff (403) → fine exists (404) → reason present (400) → amount is an integer if given (400) → size and manager check (403) → owed amount (per Open question 1). This mirrors `pay_fine`. Every check runs before any write (R13); the request transaction also rolls back on any error.
- **Message:** `outbox.send` with a kind to be decided (Open question 13). The body is built from the amount only (R10, R11).
- **Audit:** `audit.record` already takes a `reason`; it is called once, after the waiver is applied, in the same request transaction. The action name `fine.waive` follows `fine.pay`.
- **Application log:** `app.py` logs only unexpected errors, with method and path. Make sure a reason or member detail is never put into an exception message that gets logged (R16).
- **Tests (`tests/test_fines.py`, using the `Library` helper in `tests/conftest.py`):** each R above has an example that can become a test. The existing `fine` fixture makes a 100-cent fine, so tests for 500-, 1200- and 5000-cent fines need another way to create fines (for example, a longer overdue period or a direct insert in the test).
- **Policies not affected:** Catalogue policy (no catalogue lookup is made). Audit rule 3 (no scheduled job is involved). API policy rule 5 (the list shape does not change, only an item gains a field). API policy rule 4 applies only to the audit `at` value, which already uses the same format.

## Out of scope

- Recording payments against fines (already exists; this spec only changes how the owed amount is worked out).
- Changing the amount of a fine, or the rule that sets it.
- Undoing a waiver.
- Any member-facing way to ask for a waiver.
- Any total or daily limit on waivers (not in the intent; see Open questions 4 and 14).
- Any change to the shape of the member's fines list beyond the new `waived_cents` field (see Open question 8).
- Notifications other than the one message in R10.

## Open questions

Carried over from the intent, with their numbers:

1. (Intent Q1) What does `amount_cents` mean when it is more than is still owed, and should the request be refused? Not decided. Note that `pay` already refuses an amount above what is owed with 409 `too_much`; that is a precedent, not a decision for this change. R3 to R5 assume the waiver fits within the unpaid rest.
2. (Intent Q2) Does a waiver need a second person to approve it? Not decided.
3. (Intent Q3) Are reasons a fixed list, or free text typed by staff? Not decided. This decides what a "good reason" can be. R2 only checks that the reason is not blank.
4. (Intent Q4) Is there a limit on how many waivers one person may make, or a ceiling on what a manager may waive? Not decided. R7 and R8 set no total or ceiling.
5. (Intent Q5) Should the member's message also say why the fine was waived? Not decided. R10 leaves the reason out.
6. (Intent Q6) If the same waiver is sent twice, or the fine is already paid in full or already waived, should the request be refused with a message, or do nothing? Not decided. R3 to R5 do not cover a fine with nothing left owed.
7. (Intent Q7) Is there a time limit on how old a fine can be and still be waived? Not decided.
8. (Intent Q8) On a member's fine list, how is a waived amount shown so that it can be told apart from a payment? Not decided. The spec only adds the `waived_cents` field.
9. (Intent Q9) Is any kind of fine never waivable, whatever the reason? Not decided. Fines have no kind field today.

Raised by this spec:

10. **Reason in the audit log versus Staff data policy rule 2.** Audit policy rule 2 says the audit entry names the reason if one was given (R12). Staff data policy rule 2 says free text typed by staff is not kept in any log. Both cannot hold for the reason. Which policy wins, and who decides (head of lending for the audit policy, head of personnel for the staff data policy)?
11. **Zero, negative or null `amount_cents`.** The intent is silent. `pay` refuses zero and negative amounts with 400. Should `waive` do the same, and is `null` "left out" (R5) or a malformed request?
12. **Status codes.** R2 (blank reason → 400) and R8 (over 2000 by a non-manager → 403) are this spec's reading of API policy rule 2. Confirm these, or should the over-2000 refusal be 409 because it is a library rule?
13. **Outbox kind and wording.** The intent gives only the amount format `$2.50`. Needed: the outbox `kind` value, the wording of the sentence, and how amounts under one dollar are shown (for example `$0.50` or `50 cents`).
14. **More than one waiver per fine.** R5 and R8 assume that a fine can be waived more than once and that the waived amounts add up. The intent says "per waiver", which implies this, but does not say it.
15. **Who is a manager.** The only signal is the `mgr-` prefix on the staff id, as the requester says. `auth.py` carries only the staff id, with no role. Confirm the prefix is the agreed way to tell a manager.
