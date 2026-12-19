# Spec: Waive a fine

Status: draft

Ticket: "Let staff cancel a fine when there's a good reason." Proposed call: `POST /fines/{id}/waive` with
`{"reason": "...", "amount_cents": 100}`, returning the fine.
Source of decisions: `changes/cr03/intent.md` (accepted by the product owner). Policies: `docs/policies/`.
Items the ticket, intent and policies leave undecided are under Open questions, not here.

## Requirements

### R1. Waive call and response
`POST /fines/{id}/waive` takes a JSON body with `reason` (text) and `amount_cents` (optional), applies the waiver,
and returns the fine.
Source: ticket (proposed call); intent, "What they want", bullet 1.
Example: given fine 1 of member 3 with 100 cents owed and nothing paid, when staff POST `{"reason": "Late fee charged in error", "amount_cents": 100}` to `/fines/1/waive`, then the response is the fine with `amount_cents` 100 and `paid_cents` 0.

### R2. Only staff can waive
A request to waive a fine by anyone who is not staff is refused with 403, and the fine does not change.
Source: intent, "What they want", bullet 1 ("Staff can waive a fine"); api.md rule 2 (403 for the wrong caller).
Example: given fine 1 of member 3 with 100 cents owed, when member 3 POSTs a waiver of 100 cents to `/fines/1/waive`, then the reply is 403 and the fine's balance is still 100.

### R3. A reason is required
A waiver with a blank reason is refused with 400, and nothing changes. The system checks only that a reason is given; whether it is a good reason is for the staff member to judge.
Source: intent, "What they want", bullet 5 ("A blank reason is refused"); intent, "Rules and limits", bullet 1; api.md rule 2 (400 for a malformed request).
Example: given fine 1 with 100 cents owed, when staff POST `{"reason": "", "amount_cents": 100}` to `/fines/1/waive`, then the reply is 400 and the fine's balance is still 100.

### R4. The amount is a whole number of cents
When `amount_cents` is given, it must be a JSON integer. Anything else is refused with 400, and nothing changes.
Source: api.md rule 3 (money is an integer number of cents in a field that ends in `_cents`); api.md rule 2 (400 for a malformed request); intent, "What they want", bullet 2.
Example: given fine 1 with 100 cents owed, when staff POST `{"reason": "Error", "amount_cents": "100"}` to `/fines/1/waive`, then the reply is 400 and the fine's balance is still 100.

### R5. Leaving out the amount waives everything unpaid
When `amount_cents` is left out, the whole amount still unpaid on the fine is waived.
Source: intent, "What they want", bullet 4.
Example: given fine 1 of 100 cents with 30 cents paid, when staff POST `{"reason": "Error"}` to `/fines/1/waive`, then the member's balance for that fine is 0 and the fine's `paid_cents` is still 30.

### R6. A partial waiver lowers the balance
A waiver of part of a fine lowers the member's balance by the amount waived, and leaves the rest owed.
Source: intent, "What they want", bullet 1 ("wholly or in part"); intent, "Who it affects" (the member's balance goes down when a fine is waived).
Example: given fine 1 of 100 cents with nothing paid, when staff waive 40 cents with a reason, then the member's balance is 60.

### R7. A waiver is not a payment
Making a waiver does not change the amount paid on the fine.
Source: intent, "Rules and limits", bullet 2.
Example: given fine 1 of 100 cents with 30 cents paid, when staff waive 20 cents with a reason, then the fine's `paid_cents` is still 30 and the member's balance is 50.

### R8. A waiver can follow a payment and covers only the unpaid rest
A waiver may be made on a fine that is already partly paid. It covers the part still unpaid.
Source: intent, "What they want", bullet 2.
Example: given fine 1 of 100 cents with 30 cents paid, when staff waive 70 cents with a reason, then the request succeeds and the member's balance is 0.

### R9. Any staff member can waive up to 2000 cents per waiver
A waiver of up to and including 2000 cents, made by a member of staff who is not a manager, succeeds. The limit is per waiver.
Source: intent, "Rules and limits", bullet 3.
Example: given fine 1 of 2000 cents with nothing paid, when staff member s1 (not a manager) waives 2000 cents with a reason, then the request succeeds and the member's balance is 0.

### R10. A waiver above 2000 cents needs a manager
A waiver of more than 2000 cents succeeds only when the caller is a manager, identified by a staff id that starts with `mgr-`. For any other caller it is refused and nothing changes. The status code of that refusal is not yet decided (see Open questions).
Source: intent, "Rules and limits", bullet 4 (the `mgr-` prefix is what the requester says); api.md rule 2 (status code).
Example: given fine 1 of 5000 cents with nothing paid, when staff member s1 (not a manager) waives 2001 cents, then the waiver is refused and the balance is still 5000; and when manager `mgr-7` waives 2001 cents, then the request succeeds and the balance is 2999.

### R11. A waiver can bring a member back under the borrowing limit
The member's balance, which is what the borrowing block checks, counts the waiver. If the balance falls below the library's block limit, the member can borrow again.
Source: intent, "Who it affects" (a balance at or above the limit stops borrowing; a waiver can change this); config.py `block_at_cents`; loans.py `borrow`.
Example: given member 3 owing 1500 cents on one fine (block limit 1000 cents), when staff waive 600 cents on that fine, then the member's balance is 900 and member 3 can borrow a copy.

### R12. The member is told how much was waived
When a fine is waived, one message goes to the member's outbox that says how much was waived, written like `$2.50`. The message contains no title and no author.
Source: intent, "What they want", bullet 6; privacy.md rule 4 (outbox messages never contain a title or an author).
Example: given member 3 owing 500 cents on fine 1, when staff waive 250 cents with a reason, then the outbox has one new row for member 3 whose text contains `$2.50` and no title, author or staff id.

### R13. The waiver is audited
Each waiver writes exactly one audit entry, in the same transaction as the change. The entry names the staff id, the action, the kind and id of the record (fine and its id), and the reason.
Source: audit.md rule 1; audit.md rule 2.
Example: given fine 1 and staff s1, when s1 waives 100 cents with the reason "Late fee charged in error", then the audit log gains one row with staff id `s1`, entity `fine`, entity id 1 and that reason.

### R14. The reason is kept as typed
The reason is stored exactly as staff typed it. It is not shortened, translated or changed.
Source: staff-data.md rule 2.
Example: given staff s1 waives 100 cents on fine 1 with the reason `Charged twice,  see ticket 88` (two spaces), when the audit entry is read, then its reason is `Charged twice,  see ticket 88` exactly.

### R15. Staff ids are not shown to members
No response or message that reaches a member contains a staff id. The member's fine list does not show who waived a fine.
Source: staff-data.md rule 3; staff-data.md rule 1 (staff are identified by staff id).
Example: given a waiver by s1 on fine 1 of member 3, when member 3 GETs `/members/3/fines`, then no value in the response is `s1`.

### R16. A refused waiver changes nothing
When a waiver is refused, the fine, the audit log and the outbox are all unchanged. A request runs in one transaction, so a refusal rolls back every write it made.
Source: audit.md rule 4 (a refused action writes nothing); architecture.md ("An error rolls the whole request back").
Example: given fine 1 of 100 cents owed, when member 3 POSTs a waiver of 100 cents to `/fines/1/waive`, then the reply is 403 and the counts of rows in `fines`, `audit_log` and `outbox` are the same as before.

### R17. Errors use the standard body
Every refusal of a waiver is raised as a `Problem` and returned as `{"error": {"code": ..., "message": ...}}`.
Source: api.md rule 1.
Example: given fine 1 of 100 cents owed, when member 3 POSTs a waiver to `/fines/1/waive`, then the body is `{"error": {"code": "forbidden", ...}}` with status 403.

### R18. Only the member and staff can see a fine
The fine, including any waived amount, can be read only by its member and by staff. Another member gets 403.
Source: privacy.md rule 1.
Example: given member 4 and a fine that belongs to member 3, when member 4 GETs `/members/3/fines`, then the reply is 403.

### R19. No personal data in the application log
Writing a waiver writes no member's name, email, card number, title or author to the application log, and no title or author next to a member id in any log.
Source: privacy.md rules 2 and 3.
Example: given member 3 named "Asha Rao" owing 100 cents, when staff waive 100 cents with a reason, then no line in the application log contains "Asha Rao", the member's email, the card number, or a title or author.

## Design notes

- **Schema (`migrations/`).** The fine needs a record of how much was waived, for example a `waived_cents` column with default 0. It is not `paid_cents`, because a waiver is not a payment (R7). Add a new numbered migration; do not edit `001_init.sql`, since each migration file is applied once.
- **Owed amount (`fines.py`).** Money still owed on a fine is amount minus paid minus waived. `balance_cents` must use this, because R6 and R11 depend on it. The payment check in `fines.pay` (currently amount minus paid) must use it too, or a payment could be taken on a fine that was waived.
- **Waive logic (`fines.py`).** A new function in the business module holds the validation (R3, R4), the staff limit and manager check (R9, R10), the unpaid-amount rule (R5, R8) and the outbox message (R12). `holds.py` already calls `outbox.send` from a business module, so this follows the existing pattern. Business modules do not import `app` or `web`.
- **Route (`app.py`).** A thin handler for `POST /fines/{id}/waive` follows `pay_fine`: check staff with `require_staff`, call the business function, write the audit entry with `audit.record` (reason included), and return `fine_view`. The route already runs in one transaction, which gives R13 and R16.
- **Manager check.** The caller is parsed in `auth.py`. The `mgr-` test is a property of the caller, so it fits there, and the business function receives a flag rather than parsing ids. This is a suggestion, not a decision.
- **Limit.** The 2000-cent staff limit is a library rule that the library may change, so it belongs in `config.py` next to `block_at_cents`. Again a suggestion.
- **Response.** `fine_view` shows `amount_cents` and `paid_cents` today. Whether and how the waived amount is shown is open (intent Q8). Any new field must end in `_cents` (api.md rule 3), must not carry a staff id (R15), and must not reveal anything to other members (R18).
- **Status codes.** Success returns 200, as `pay_fine` does. Refusals use the existing helpers in `errors.py`: 400 `bad_request`, 403 `forbidden`, 409 `refused`.
- **Times.** The intent asks for no timestamp. If one is stored, it comes from `ctx.clock` in the `YYYY-MM-DDTHH:MM:SSZ` form that `stamp` writes, and `clock.py` is the only place that reads the time.
- **Tests.** Extend `tests/test_fines.py` with the examples above, using the `Library` fixture in `tests/conftest.py`. Each R has an example that can be turned into a test.
- **Policies that do not change this work.** `catalogue.md` (no titles are needed for a waiver), `api.md` rule 4 (no dates in the request or response) and rule 5 (no list is changed), and `audit.md` rule 3 (scheduled jobs; no job is involved).

## Out of scope

- Recording payments against fines. This already exists (intent, Out of scope).
- Changing the amount of a fine or the rule that sets it (intent, Out of scope).
- Undoing a waiver (intent, Out of scope).
- Sending messages. The outbox only queues them; the mail service sends (architecture.md).
- Any title or author lookup (the catalogue is not called).
- Changes to the fine list shape beyond what is decided under Open questions.

## Open questions

Carried over from the intent. Each is undecided there.

1. **Intent Q1: amount over what is owed.** What does `amount_cents` mean when it is more than the amount still owed, and should the request be refused? (Intent Q1; the existing `fines.pay` refuses this with 409 `too_much`.)
2. **Intent Q2: second approver.** Does a waiver need a second person to approve it?
3. **Intent Q3: reason format.** Is the reason a fixed list to pick from, or free text? (Free text is what staff-data.md rule 2 assumes; the intent does not decide.)
4. **Intent Q4: limits on waivers.** Is there a limit on how many waivers one person may make, or a ceiling on what a manager may waive?
5. **Intent Q5: reason in the member's message.** Should the member's message also say why the fine was waived? If so, see conflict O8.
6. **Intent Q6: duplicates and closed fines.** If the same waiver is sent twice, or the fine is already paid in full or already waived, should the request be refused with a message, or do nothing quietly?
7. **Intent Q7: age limit.** Is there a time limit on how old a fine can be before it can no longer be waived?
8. **Intent Q8: showing the waiver.** On a member's fine list, how should a waived amount be shown, so it can be told apart from a payment?
9. **Intent Q9: never waivable.** Is there any kind of fine that can never be waived, whatever the reason?

Added by this spec. The intent and policies do not decide these.

10. **Zero and negative amounts.** R4 covers non-integers. Is `amount_cents` of 0 or less refused with 400, or accepted as a no-op? The intent is silent. The existing payment rule refuses 0 and negatives with 400, but that does not settle waivers.
11. **Limit when the amount is left out.** R5 waives the whole unpaid amount when `amount_cents` is omitted. Does the 2000-cent staff limit (R9) apply to that resolved amount? The intent does not say.
12. **Status code for a non-manager above 2000 cents.** R10 is refused, but with which status? `api.md` rule 2 gives 403 "for the wrong caller" and 409 "when a library rule refuses a valid request". Both fit. Owner: platform lead (`api.md`).
13. **Manager identification.** The intent says "the requester says" a manager's staff id starts with `mgr-`. Confirm that this prefix is how managers are identified, and who issues `mgr-` ids. The owner is not named in the documents.
14. **Blank reason.** Is a reason made only of spaces "blank" and so refused under R3? The intent says a blank reason is refused. `staff-data.md` rule 2 says typed text is kept as typed, so a whitespace-only check would not change what is stored, but the rule still needs deciding. Owners: product owner (intent) and head of personnel (`staff-data.md`).
15. **Payment after a full waiver.** Once all of a fine is waived, the owed amount is 0. Should `fines.pay` then refuse a payment with 409 `too_much`, as it does for an over-payment today? The intent says the balance goes down but does not say this.
16. **Audit action name and amount.** What is the audit action called (for example, following `fine.pay`)? And should the amount waived be recorded in the audit entry? `audit.md` rule 2 lists the staff id, action, kind and id, and reason. It does not list an amount. Owner: head of lending (`audit.md`).
17. **Conflict: reason in the audit entry.** Two policies bear on this. `audit.md` rule 2 says: "The entry names the staff id, the action, the kind and id of the record, and the reason if one was given." `staff-data.md` rule 2 says: "Free text typed by staff is kept as it was typed. Don't shorten or translate it." `privacy.md` rule 3 says: "Never write titles, authors or work ids next to a member id in the application log or the audit log." A reason may name a title. The audit entry holds the fine id, not the member id, so whether a fine id counts as "a member id" is what decides the conflict. Owners: head of lending (`audit.md`), head of personnel (`staff-data.md`), data protection lead (`privacy.md`). This spec does not choose between them.
18. **Conflict: reason in the member's message.** Only if intent Q5 is answered yes. `staff-data.md` rule 2 says: "Free text typed by staff is kept as it was typed. Don't shorten or translate it." `privacy.md` rule 4 says: "Messages in the outbox ... They never contain a title or an author." A reason that names a title could not be both kept as typed and sent. Owners: head of personnel (`staff-data.md`), data protection lead (`privacy.md`). This spec does not choose between them.
