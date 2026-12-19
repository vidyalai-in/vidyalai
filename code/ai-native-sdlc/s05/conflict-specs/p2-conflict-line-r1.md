# Spec: Waive a fine

Status: draft

## Requirements

The endpoint and request body come from the ticket: `POST /fines/{id}/waive` with `{"reason": "...", "amount_cents": 100}`,
answering with the fine. The intent does not number its rules, so the numbers R1 to R15 are assigned here. Items the intent
or the policies leave undecided are not requirements; they are under "Open questions".

### R1. Only staff can waive
Only a caller with a staff id may cancel a fine. A member who calls the endpoint is refused as forbidden and nothing changes.
Source: ticket ("let staff cancel a fine"); intent, "Rules and limits", bullet 1; api.md rule 2 (403 for the wrong caller).
Example: given member 7 owns fine 42, which has 100 cents unpaid, when member 7 sends `{"reason": "Late notice", "amount_cents": 100}` to `POST /fines/42/waive`, then the reply is 403 and the balance of member 7 is still 100.

### R2. A reason is required
A request with no reason, or a reason that is empty or only spaces, is refused as a bad request and nothing changes.
Source: intent, "Rules and limits", bullet 2; api.md rule 2 (400 for a malformed request).
Example: given staff s1 and fine 42, which has 100 cents unpaid, when s1 sends `{"reason": "   ", "amount_cents": 100}`, then the reply is 400 and the balance of the member is still 100.

### R3. amount_cents must be a whole number
When `amount_cents` is given, it must be a whole number of cents. A string, a decimal or a boolean is refused as a bad request and nothing changes.
Source: intent, "What they want" ("a whole number of cents"); api.md rule 3 (money is an integer number of cents in a field ending `_cents`), rule 2 (400).
Example: given staff s1 and fine 42, which has 100 cents unpaid, when s1 sends `{"reason": "Late notice", "amount_cents": "60"}`, then the reply is 400 and the balance of the member is still 100.

### R4. A given amount is cancelled
When `amount_cents` is given and valid, exactly that many cents are cancelled from what the member owes on the fine.
Source: intent, "Rules and limits", bullet 3.
Example: given staff s1 and fine 42, which has 100 cents unpaid, when s1 sends `{"reason": "Late notice", "amount_cents": 60}`, then the balance of the member is 40.

### R5. An omitted amount cancels everything unpaid
When `amount_cents` is left out, the whole amount still unpaid on the fine is cancelled.
Source: intent, "Rules and limits", bullet 3.
Example: given staff s1 and fine 42, which has 100 cents charged and 30 cents paid, when s1 sends `{"reason": "Late notice"}` with no amount, then the balance of the member is 0.

### R6. A partly paid fine can be cancelled
A fine that has been partly paid can be cancelled. The cancellation lowers only the amount still owed; `paid_cents` does not change.
Source: intent, "Rules and limits", bullet 4.
Example: given staff s1 and fine 42, which has 100 cents charged and 30 cents paid, when s1 sends `{"reason": "Late notice", "amount_cents": 50}`, then the fine still shows 30 cents paid and the balance of the member is 20.

### R7. Ordinary staff cancel at most 2000 cents per request
An ordinary staff member (a staff id that does not start with `mgr-`) may cancel at most 2000 cents in one request. A larger request from ordinary staff is refused as forbidden and nothing changes. The status code is disputed; see Open questions O2. A request for exactly 2000 cents is allowed.
Source: intent, "Rules and limits", bullet 5 ("at most 2000 cents in each request"; "refused as forbidden").
Example: given staff s1 (not a manager) and fine 42, which has 5000 cents unpaid, when s1 sends `{"reason": "Late notice", "amount_cents": 2001}`, then the reply is 403 and the balance of the member is still 5000.

### R8. A manager can cancel more than 2000 cents
A caller whose staff id starts with `mgr-` may cancel more than 2000 cents in one request. How much more is open; see Open questions, Intent Q8.
Source: intent, "Rules and limits", bullet 5 ("More than that needs a manager, whose staff id starts with `mgr-`"); staff-data.md rule 1 (staff are identified by staff id).
Example: given manager mgr-7 and fine 42, which has 5000 cents unpaid, when mgr-7 sends `{"reason": "Billing error", "amount_cents": 3000}`, then the balance of the member is 2000.

### R9. Balance and borrowing follow the cancellation
After a cancellation, the member's balance is lower by the cancelled amount. A member whose balance drops under 1000 cents can borrow again. The 1000-cent rule itself does not change.
Source: intent, "Who it affects" (balance goes down; a cancelled fine can change whether the member can borrow); architecture.md (balance is what the loan check reads).
Example: given member 7 owes 1200 cents on fine 42 (a loan returned 48 days late), when staff s1 sends `{"reason": "Library error", "amount_cents": 300}`, then `GET /members/7` shows `balance_cents` 900 and a new loan for member 7 is no longer refused as `fines_owed`.

### R10. The member is told about every cancellation
Each successful cancellation queues one message to the member. The message states the amount waived, written like `$2.50` (dollar sign, dollars, a point, two digits of cents). This includes a cancellation that clears the whole fine.
Source: intent, "What they want", paragraph 2.
Example: given staff s1 and fine 42, which has 100 cents unpaid, when s1 sends `{"reason": "Late notice"}` with no amount, then the outbox holds one message for member 7 whose text contains `$1.00`.

### R11. The member's message holds no title, author or staff id
The message to the member never contains a title, an author or a staff id.
Source: privacy.md rule 4 (outbox messages never contain a title or an author); staff-data.md rule 3 (a staff id is never shown to members).
Example: given staff s1 and fine 42, which has 300 cents unpaid, when s1 sends `{"reason": "Late notice", "amount_cents": 250}`, then the message for member 7 reads as the amount only (`$2.50`) and does not contain `s1`, a title or an author.

### R12. Each cancellation is audited
Each successful cancellation writes one audit entry, in the same transaction as the change. The entry names the staff id, the action, the kind and id of the record (fine and fine id), and the reason. The name of the action is open; see Open questions D3. Whether the reason is stored is in conflict; see Open questions O1.
Source: audit.md rules 1 and 2; staff-data.md rule 1 (staff are identified by staff id, never by name).
Example: given staff s1 and fine 42, which has 100 cents unpaid, when s1 sends `{"reason": "Late notice", "amount_cents": 100}`, then the audit log gains one entry with staff id `s1`, entity `fine`, entity id 42, and the reason `Late notice`.

### R13. A refused request changes nothing
A request that is refused writes no audit entry, queues no message to the member, and changes no fine.
Source: audit.md rule 4 (a refused action writes nothing); architecture.md (each request runs in one transaction; an error rolls the whole request back).
Example: given member 7 and fine 42, which has 100 cents unpaid, when member 7 sends a valid waiver for fine 42 to `POST /fines/42/waive`, then the reply is 403, the audit log and the outbox gain no rows, and the balance of the member is still 100.

### R14. Refusals use the standard error body
Every refusal of this endpoint returns the standard body `{"error": {"code": "...", "message": "..."}}`, raised as a refusal error and not built by hand.
Source: api.md rule 1.
Example: given member 7 and fine 42, when member 7 sends a valid waiver for fine 42, then the reply body has `error` with a `code` of `forbidden` and a `message`.

### R15. An unknown fine is 404
A waiver for a fine id that does not exist is refused as not found, and nothing changes.
Source: api.md rule 2 (404 for something that doesn't exist).
Example: given staff s1 and no fine with id 999, when s1 sends `{"reason": "Late notice", "amount_cents": 100}` to `POST /fines/999/waive`, then the reply is 404.

## Design notes

These describe the shape of the change. They are not requirements and do not fix the code.

- **Data.** The cancelled amount needs its own stored value, most likely a new `waived_cents` column on `fines`, added by a new numbered migration in `lendline/migrations/`. Reducing `amount_cents` instead would erase what was originally charged, and `paid_cents` must not change (R6).
- **fines.py** (business rules live here, per architecture.md). Owed money must become charged minus paid minus waived in two places: the balance calculation, which the loan check and the member view both read, and the "more than is owed" check in the existing payment rule. If the payment check is not changed, a member could pay more than is owed. The waiver rules (reason check, 2000 cap, `mgr-` check, whole-amount default) also go here. The loan module needs no change, because it reads the balance through `fines.py`.
- **app.py.** A new route beside `POST /fines/{id}/pay`, with a thin handler: require staff, call the fines function, record the audit entry with the reason, and return the fine. This follows `pay_fine`.
- **Transactions.** Each request is one transaction and any error rolls it back, so an audit row or a message written before a refusal would also be rolled back. Still, the refusal checks should run before any write, so R13 holds by design and not only by rollback.
- **outbox.py and audit.py** are used as they are. The message is queued from the fines function after the change succeeds, following the pattern in `holds.py`. `audit_log` has no amount column, so the amount is not in the audit entry unless the schema changes (see Open questions, Intent Q5).
- **Reply.** `fine_view` in `app.py` shows no cancelled amount today. Whether the reply shows it, and how, is open (Intent Q5). Until then the reply shape is unchanged.
- **config.py.** The 2000-cent cap is a library rule that could change, so it fits there beside the other rules. The `mgr-` prefix is the manager test.
- **Logging.** Nothing new is written to the application log. The reason and any name stay out of it (privacy.md rule 2; staff-data.md rule 2).
- **Policies that do not apply.** catalogue.md (no catalogue call is made). api.md rules 4 and 5 (no date or list field in this change).
- **Tests.** One test per requirement example, in the style of `tests/test_fines.py`. Nothing is built here.

## Out of scope

- Changing how late fees are charged or how much they are (intent, "Out of scope").
- Changing the rule that a member who owes 1000 cents or more cannot borrow (intent, "Out of scope").
- Building the feature. This spec only says what is wanted (intent, "Out of scope").
- Members asking for a waiver. The intent limits this to staff (see R1).
- Reversing a cancellation. The intent does not ask for it and no rule covers it.
- Changes to the catalogue or to any other endpoint.

## Open questions

The intent says each of its open questions needs a product decision before a spec can be complete. They keep the intent's numbers. The policies were checked against each other and against the intent; the conflicts are O1 and O2. Nothing has been chosen between the two sides of a conflict.

### O1. Conflict: whether the reason of a cancellation is stored
- audit.md rule 2, owner: head of lending: "The entry names the staff id, the action, the kind and id of the record, and the reason if one was given."
- staff-data.md rule 2, owner: head of personnel: "Free text typed by staff isn't kept in any log, because it often names people."
- The intent makes the reason required, and the ticket gives it as text. Intent Q3 (fixed list or free text) is open. If the reason is free text, both rules cannot hold at once. Affects R2 and R12.
- Who decides: head of lending (the audit entry) and head of personnel (staff free text), with the requester.

### O2. Conflict: which status code is used when ordinary staff exceed 2000 cents
- Intent, "Rules and limits", bullet 5, owner: product owner (the intent is accepted by them; no named owner): "Without a manager, the request is refused as forbidden."
- api.md rule 2, owner: platform lead: "403 for the wrong caller, 404 for something that doesn't exist, 409 when a library rule refuses a valid request."
- The 2000-cent cap is a library rule that refuses a valid request, which reads as 409. The intent says 403. Affects R7.
- Who decides: platform lead (api.md) and product owner (intent).

### Intent questions still open
- **Intent Q1.** When a cancellation can't be done, what happens? The cases: the amount is more than is still owed, the fine is already cancelled, and the same request is sent twice. Affects R4, R5 and the status codes. Note the payment rule uses 409 for "more than is owed".
- **Intent Q2.** Is there a limit per fine, or per member over a period? Affects R7 and R8.
- **Intent Q3.** Must the reason come from a fixed list, or is it free text? Affects R2 and O1.
- **Intent Q4.** Does the member's message say more than the amount, such as the reason or what is still owed? If it includes the reason, that is staff free text sent to the member and stored in the outbox, which staff-data.md rule 2 is about. That needs the head of personnel's view too. Affects R10 and R11.
- **Intent Q5.** What does the reply show staff: the cancelled amount, what is still owed? Can staff later see past cancellations, with who made them and why? Affects the reply and the audit entry (R12).
- **Intent Q6.** Can a fine be cancelled at any time after it was charged, or is there a cut-off point?
- **Intent Q7.** Is there a daily total for one member of staff, on top of the 2000-cent limit per request? Affects R7.
- **Intent Q8.** Is there a maximum for one request by a manager, or can a manager cancel any amount? Affects R8.
- **Intent Q9.** Does the feature apply to fines that already exist when it is built, or only to fines charged after it goes live?
- **Intent Q10.** Is anyone other than the member told about a cancellation, such as the staff member who made it? Note that staff-data.md rule 3 means a staff id is never shown to members.

### Questions the intent and policies do not answer
- **D1. Amount values.** The intent says "a whole number of cents", but does not say whether zero or a negative number is refused, or whether `amount_cents: null` counts as left out. Refusing zero and negatives, as the payment rule does, is the likely reading, but this has not been decided. Affects R3 and R4.
- **D2. Omitted amount and the 2000 cap.** This spec reads the cap as applying to the amount a request cancels. So an ordinary staff member who omits the amount on a fine with more than 2000 cents unpaid is refused. The intent does not say this in terms. Needs confirming. Affects R5 and R7.
- **D3. Audit action name.** audit.md does not name the action. The payment action is `fine.pay`; `fine.waive` would follow it. Not decided. Affects R12.
- **D4. Message kind.** The outbox needs a kind for this message. `hold_ready` exists for holds; a new name is needed and has not been chosen. Affects R10.
- **D5. Order of checks.** When several things are wrong (for example an unknown fine and a blank reason), no document says which refusal comes first. Affects R2, R7 and R15.
- **D6. `mgr-` prefix.** Whether the prefix test is case-sensitive is not stated. Affects R8.
