# Spec: Waive a fine

Status: draft

Sources: ticket "Waive a fine" (Interface); intent `changes/cr03/intent.md`; policies in `docs/policies/`
(api.md, audit.md, privacy.md, staff-data.md) and the existing code in `lendline/fines.py`, `lendline/loans.py`,
`lendline/app.py`, `lendline/config.py`.

## Requirements

### R1. Staff only
Only a member of staff can waive a fine. A call from a member, or from nobody, is refused with 403 and changes nothing.
Source: ticket "Waive a fine" ("lets staff cancel a fine"); API policy 2 (403 for the wrong caller); privacy policy 1.
Example: given fine 1 of member 3 (amount 250, nothing paid), when member 3 posts `{"reason": "Bus strike", "amount_cents": 100}` to `/fines/1/waive`, then the reply is 403 and member 3's balance is still 250.

### R2. Endpoint and reply
`POST /fines/{id}/waive` with `{"reason": "...", "amount_cents": N}` waives the fine and replies 200 with the fine, in the same shape as the other fine replies (id, member_id, loan_id, amount_cents, paid_cents, created_at). An unknown fine id is 404.
Source: ticket "Waive a fine" (Interface); intent "What they want", first bullet; API policy 2 (404).
Example: given fine 1 (amount 250, nothing paid), when staff s1 posts `{"reason": "Bus strike", "amount_cents": 100}` to `/fines/1/waive`, then the reply is 200 and the body has `id` 1, `amount_cents` 250 and `paid_cents` 0.

### R3. Partial waiver
A staff member can waive part of a fine. The rest of the fine stays owed and can still be paid.
Source: intent "What they want", bullet 1 ("`amount_cents` is the part of the fine to waive. A partial waiver is allowed").
Example: given fine 1 (amount 250, nothing paid), when staff s1 waives 100 with a reason, then member 3's balance is 150, and when s1 then pays 150 on fine 1, the payment is accepted (200).

### R4. Whole unpaid amount when amount is left out
If `amount_cents` is left out, the whole amount still unpaid on the fine is waived.
Source: intent "What they want", bullet 3 ("If `amount_cents` is left out, the whole amount still unpaid on the fine is waived").
Example: given fine 1 (amount 250, paid 60), when staff s1 waives with a reason and no `amount_cents`, then the reply is 200, member 3's balance is 0 and `paid_cents` is still 60.

### R5. Waiver after part payment covers only the unpaid rest
A waiver can be made after part of the fine has been paid. The amount waived is taken from the unpaid rest, and the amount already paid is not changed by it.
Source: intent "What they want", bullet 2 ("A waiver can be made after part of the fine has been paid. It covers the unpaid rest.").
Example: given fine 1 (amount 250, paid 60), when staff s1 waives 100 with a reason, then the reply is 200, member 3's balance is 90 and `paid_cents` is still 60.

### R6. A waiver is not a payment
Making a waiver does not change `paid_cents` on the fine.
Source: intent "Rules and limits", bullet 2 ("A waiver is not a payment. Making a waiver does not change the amount paid on the fine.").
Example: given fine 1 (amount 250, nothing paid), when staff s1 waives 100 with a reason, then `paid_cents` on fine 1 is 0.

### R7. Waiver lowers the balance
The member's balance goes down by the amount waived.
Source: intent "Who it affects" (members: "Their balance goes down when a fine is waived").
Example: given member 3 owes 250 on fine 1 with 60 paid (balance 190), when staff s1 waives 100 with a reason, then `GET /members/3` shows `balance_cents` 90.

### R8. A blank reason is refused
A waiver with a blank reason (missing or empty) is refused with 400, and nothing changes.
Source: intent "What they want", bullet 4 ("A reason is required. A blank reason is refused."); the 400 code is from API policy 2 (malformed request). See open question 10.
Example: given fine 1 (amount 250, nothing paid), when staff s1 posts `{"reason": "", "amount_cents": 100}`, then the reply is 400 and the balance is still 250.

### R9. Amount must be a whole number of cents
If `amount_cents` is given, it must be a whole number (not a string, not a decimal). Anything else is refused with 400 and nothing changes.
Source: API policy 3 (money is an integer number of cents) and 2 (400 for a malformed request); same check as `fines.pay`.
Example: given fine 1 (amount 250, nothing paid), when staff s1 posts `{"reason": "Bus strike", "amount_cents": "100"}`, then the reply is 400 and the balance is still 250.

### R10. Payments respect waivers
A payment is refused with 409 (`too_much`) if it is more than what is still owed after waivers.
Source: intent "What they want", bullet 2 ("It covers the unpaid rest") together with R5 and R7; the 409 rule is the existing check in `fines.pay`.
Example: given fine 1 (amount 250, nothing paid), when staff s1 waives 250 with a reason and then pays 100 on fine 1, then the payment is refused with 409 (`too_much`) and `paid_cents` stays 0.

### R11. Waiver can lift a member over the borrowing block
The borrowing rule uses the balance after waivers. A member who is blocked because they owe at least the library limit can borrow once a waiver brings the balance below it.
Source: intent "Who it affects" (members: "a waiver can change whether they can borrow"); the limit (1000 cents, `block_at_cents`) and the 409 `fines_owed` rule are in `lendline/config.py` and `lendline/loans.py`.
Example: given member 3 owes exactly 1000 on one fine with nothing paid, when member 3 tries to borrow a copy, then the reply is 409 (`fines_owed`); after staff s1 waives 100 of that fine, the same borrow request is accepted (201).

### R12. Any staff can waive up to 2000 cents per waiver
Any member of staff can waive up to and including 2000 cents in one waiver, with no manager needed.
Source: intent "Rules and limits", bullet 3 ("Any member of staff can waive up to 2000 cents per waiver.").
Example: given fine 1 (amount 5000, nothing paid), when staff s1 waives 2000 with a reason, then the reply is 200 and member 3's balance is 3000.

### R13. Over 2000 cents needs a manager
A waiver of more than 2000 cents can only be made by a caller whose staff id starts with `mgr-`. Any other caller is refused with 403 and nothing changes. The amount counted is the amount waived, so when `amount_cents` is left out, the unpaid rest counts.
Source: intent "Rules and limits", bullet 4 ("A waiver of more than 2000 cents needs a manager. The requester says a manager's staff id starts with `mgr-`."); API policy 2 (403 for the wrong caller).
Example: given fine 1 (amount 5000, nothing paid), when staff s1 waives 2001 with a reason, then the reply is 403 and the balance is still 5000; when staff `mgr-7` waives 2001 with a reason, then the reply is 200 and the balance is 2999.

### R14. Each waiver is audited
Each successful waiver writes exactly one audit entry in the same transaction as the waiver. The entry holds the staff id, the action `fine.waive`, the entity `fine`, the fine's id, and the reason.
Source: audit policy 1 and 2; the action name is a proposal (open question 13).
Example: given fine 1 (amount 250, nothing paid), when staff `s1` waives 100 with the reason "Bus strike", then `audit_log` gains one row with staff_id `s1`, action `fine.waive`, entity `fine`, entity_id 1 and reason "Bus strike".

### R15. A refused waiver writes nothing
When a waiver is refused, nothing is written: no waiver, no audit entry, no message to the member.
Source: audit policy 4 ("A refused action writes nothing."); architecture ("An error rolls the whole request back").
Example: given fine 1 (amount 250, nothing paid), when staff s1 posts a waiver with `"reason": ""`, then the reply is 400 and `audit_log` and `outbox` have no new rows.

### R16. Member is told how much was waived
Each successful waiver queues one message to the member in the outbox. The message states the amount waived in dollars with two decimal places, such as `$2.50`.
Source: intent "What they want", bullet 5 ("the member gets a message that says how much was waived, written like `$2.50`"); outbox rule in `docs/architecture.md`.
Example: given fine 1 (amount 250, nothing paid) for member 3, when staff s1 waives 250 with a reason, then `outbox` gains one row for member 3 whose body contains `$2.50`.

### R17. The member message holds nothing else identifying
The message to the member says only the amount waived. It never contains a staff id, a title or an author.
Source: staff data policy 3 (a staff id is never shown to members); privacy policy 4 (no title or author in outbox messages).
Example: given fine 1 (amount 250, nothing paid) for member 3, when staff `mgr-7` waives 250 with a reason, then the new `outbox` body for member 3 does not contain `mgr-7`.

### R18. The reason is kept as typed
The reason is stored and audited exactly as staff typed it. It is not shortened, trimmed or translated.
Source: staff data policy 2 ("Free text typed by staff is kept as it was typed. Don't shorten or translate it.").
Example: given fine 1 (amount 250, nothing paid), when staff s1 waives 100 with the reason "Bus strike, 3 Oct", then the audit entry's reason is exactly "Bus strike, 3 Oct".

## Design notes

- **`lendline/fines.py`** holds the rules: check the reason and the amount, resolve the amount (partial, or the unpaid rest when it is left out), check the 2000-cent limit against the manager prefix, and record the waiver. The module gets the caller's staff id as a plain value; it does not import `app` or `web`. Refusals are raised with the helpers in `lendline/errors.py` (`bad_request`, `forbidden`, `refused`, `not_found`).
- **Owed amount.** Today `fines.balance_cents` and the check in `fines.pay` both use `amount_cents - paid_cents`. Both have to subtract the waived amount as well (R7, R10). `loans.borrow` already reads `balance_cents`, so R11 follows without a change there.
- **Storage.** Add a new migration after `001_init.sql` (do not edit 001). Recommended: a `waivers` table with one row per waiver: fine id, staff id, amount in cents, reason as typed, and created time. A table is preferred over a single column on `fines` because a fine can take several partial waivers, and the 2000-cent limit is per waiver. Balance and payment checks then sum the waivers for the fine.
- **Route.** In `lendline/app.py`, add a handler for `POST /fines/{id}/waive` beside `pay_fine`. It calls `require_staff`, reads the JSON body, calls the `fines` rule, calls `audit.record(..., reason=...)` and `outbox.send(...)`, and returns the fine with `fine_view`. The request already runs in one transaction, so the waiver, the audit entry and the message commit or roll back together (R15).
- **Audit.** Record the fine's id and the staff id. Do not put the member id in the audit entry; privacy policy 3 forbids placing member ids next to titles, and the entry does not need one.
- **Message.** Use `outbox.send` with a new message kind for waivers. Format the amount from cents to dollars in one helper. The body names only the amount.
- **Limits.** The 2000-cent cap and the `mgr-` prefix are fixed by the intent. Putting the cap in `lendline/config.py` beside the other loan rules would let the library change it; this is an option, not a requirement.
- **Tests.** Add cases to `tests/test_fines.py` using the `Library` helper in `tests/conftest.py` (members, loans, a clock that can be advanced). Each example in the requirements above maps to one test. Existing tests in that file must still pass (the payment checks keep their current results when nothing is waived).
- **Not touched:** copies, holds, catalogue, jobs, and the fine list shape (see open question 8).

## Out of scope

- Recording payments against fines. This already exists; only its check against waivers changes (R10).
- Changing the amount of a fine or the rule that sets it.
- Undoing a waiver (intent "Out of scope").
- Showing a waived amount on the member's fine list (waiting on intent question 8).
- Sending the message. The outbox only queues it; the mail service sends it.
- Changing the borrowing limit (1000 cents) itself.

## Open questions

Intent questions, numbers kept from the intent. None of them is decided, so none is a requirement.

1. (Intent Q1) What does `amount_cents` mean when it is more than is still owed on the fine? Should the request be refused? The payment rule refuses with 409 `too_much`, but nothing says the waiver should do the same.
2. (Intent Q2) Does a waiver need a second person to approve it? If so, does a manager approve a waiver someone else asked for, or is R13 about the caller only?
3. (Intent Q3) Are reasons a fixed list to pick from, or free text written by the staff member?
4. (Intent Q4) Is there a limit on how many waivers one person may make, or a ceiling on what a manager may waive?
5. (Intent Q5) Should the member's message also say why the fine was waived? Until this is decided the message holds only the amount (R17).
6. (Intent Q6) If the same waiver is sent twice, or the fine is already paid in full or already waived, should the request be refused with a message, or quietly do nothing? Which code applies?
7. (Intent Q7) Is there a time limit on how old a fine can be before it can no longer be waived?
8. (Intent Q8) On a member's fine list, how should a waived amount be shown, so that it can be told apart from a payment? This decides whether the fine reply (R2) and the list carry the waived amount.
9. (Intent Q9) Is there any kind of fine that can never be waived, whatever the reason?

Found while writing this spec:

10. A blank reason is refused in R8 with 400, following API policy 2 (malformed request). The intent says only "refused". Confirm 400, or use 409.
11. Is a reason made only of spaces "blank"? R8 assumes it is not checked beyond missing or empty. Decide, since R18 says the reason is kept as typed.
12. Is an `amount_cents` of 0 or below refused? `fines.pay` refuses these with 400. The intent does not say. R9 covers only non-whole numbers.
13. The audit action name `fine.waive` (R14) is a proposal that follows `fine.pay`. No document sets it.
14. The text and outbox kind of the member message (R16) are not set. Only the `$2.50` format is fixed.
15. What makes a reason "good" (intent: "A waiver is only made when there is a good reason")? Is it only a staff judgement, with the system checking only that a reason is given, or does anything else check it?
16. Does the `mgr-` prefix match case-sensitively? For example, is `MGR-7` a manager?
17. R13 reads the 2000-cent limit against the amount waived, including the unpaid rest when `amount_cents` is left out. Confirm this reading.
