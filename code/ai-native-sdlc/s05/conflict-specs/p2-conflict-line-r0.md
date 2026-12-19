# Spec: Waive a fine

Status: draft

Ticket: "Waive a fine. Let staff cancel a fine when there's a good reason." Endpoint:
`POST /fines/{id}/waive` with `{"reason": "...", "amount_cents": 100}`, which returns the fine.
Accepted intent: `changes/cr03/intent.md`. Policies that apply: `docs/policies/api.md`, `audit.md`, `privacy.md`,
`staff-data.md`. `catalogue.md` does not apply, because the change never looks up titles.

## Requirements

### R1. The endpoint returns the fine
`POST /fines/{id}/waive` takes a JSON body with `reason` and an optional `amount_cents`, and on success replies with
the fine, including its paid amount and its waived amount.
Source: ticket, Interface; intent, "What they want".
Example: given staff `s1` and fine 9 with 100 cents owed and nothing paid, when `s1` posts reason "lost notice" to `/fines/9/waive`, then the reply is 200 and its body is fine 9 with `waived_cents` 0 (the waiver amount is set by R5 and R6).

### R2. Only staff may waive
A member who is signed in cannot waive a fine, and gets 403.
Source: intent, "What they want" (staff waive fines); api policy 2 (403 for the wrong caller).
Example: given member 3 is signed in and fine 9 has 100 cents owed, when member 3 posts to `/fines/9/waive` with reason "lost notice", then the reply is 403 and fine 9 is unchanged.

### R3. A reason is required
A waiver with an empty reason is refused with 400, and nothing changes.
Source: intent, "What they want" ("A reason is required. A blank reason is refused.").
Example: given staff `s1` and fine 9 with 100 cents owed, when `s1` posts reason "" to `/fines/9/waive`, then the reply is 400 and fine 9 is unchanged.

### R4. The amount must be a whole number of cents above zero
When `amount_cents` is sent, it must be a whole number of cents above zero. Any other value, including null, is refused with 400, as it is for payments today.
Source: intent, "What they want" (`amount_cents` is a part of the fine); api policy 2 (400 for a malformed request) and 3 (money is an integer number of cents).
Example: given staff `s1` and fine 9 with 100 cents owed, when `s1` posts `amount_cents` "30" as a string, then the reply is 400 and fine 9 is unchanged.

### R5. A partial waiver reduces what is owed by that amount
When `amount_cents` is given, that many cents of the fine are waived, and the fine's waived amount goes up by that much.
Source: intent, "What they want", bullet 1 (partial waiver allowed).
Example: given fine 9 of 100 cents with nothing paid, when `s1` waives 30 cents with reason "system error", then the reply shows `waived_cents` 30 and member 3's balance is 70 cents.

### R6. Without an amount, the waiver covers the whole unpaid rest
When `amount_cents` is left out, the waiver covers the whole amount still unpaid on the fine. This also applies after part of the fine has been paid.
Source: intent, "What they want", bullets 2 and 3.
Example: given fine 9 of 100 cents with 60 cents already paid, when `s1` posts reason "duplicate charge" with no `amount_cents`, then the reply shows `waived_cents` 40 and member 3's balance is 0.

### R7. A waiver is not a payment
Making a waiver does not change the amount paid on the fine.
Source: intent, "Rules and limits", bullet 2.
Example: given fine 9 of 100 cents with 60 cents paid, when `s1` waives 10 cents, then the fine's `paid_cents` is still 60.

### R8. A waiver lowers the member's balance
The member's balance goes down by the amount waived. Borrowing is refused while the balance is at or above the library limit (`block_at_cents`, currently 1000), so a waiver can make a member able to borrow again.
Source: intent, "Who it affects" (balance goes down; balance at or above the limit blocks borrowing); `lendline/loans.py` borrow rule.
Example: given member 3 with one fine of 1000 cents unpaid, when `s1` waives 100 cents with reason "system error", then member 3's balance is 900 cents and member 3's next loan is not refused with `fines_owed`.

### R9. Any staff member may waive up to 2000 cents per waiver
A single waiver of up to 2000 cents, inclusive, may be made by any staff member, with no manager.
Source: intent, "Rules and limits", bullet 3.
Example: given staff `s1` and fine 9 with 2500 cents unpaid, when `s1` waives 2000 cents with reason "system error", then the waiver is made and member 3's balance is 500 cents.

### R10. More than 2000 cents needs a manager
A waiver of more than 2000 cents needs a manager. A manager is a caller whose staff id starts with `mgr-`. Any other staff member who asks for more than 2000 cents is refused, and nothing changes. The check applies to the amount actually waived, including the amount that R6 fills in.
Source: intent, "Rules and limits", bullet 4 (the prefix is what the requester said; see Open questions).
Example: given staff `s1` and fine 9 with 2500 cents unpaid, when `s1` waives 2001 cents, then the waiver is refused and fine 9 is unchanged; and when `mgr-7` makes the same request, then the waiver is made and member 3's balance is 499 cents.

### R11. The member is told how much was waived
When a waiver is made, the member gets one new outbox message. Its text states the amount waived in dollars and cents, written like `$2.50`.
Source: intent, "What they want" (last bullet); `lendline/outbox.py`.
Example: given fine 9 with 250 cents unpaid, when `s1` waives 250 cents with reason "system error", then there is one new outbox row for member 3 whose body contains "$2.50".

### R12. Member messages never name a title, an author or a work
The waiver message says the amount and nothing about the work, the loan or the title.
Source: privacy policy 4 (messages go out by post, text and email and never contain a title or an author).
Example: given fine 9 charged for a late return of a copy of work "w1" (title "Title of w1"), when `s1` waives the fine, then no new outbox body contains "Title of w1", the title, or the author, or "w1".

### R13. Each waiver writes one audit entry, in the same transaction
Each waiver that is made writes exactly one audit entry, in the same transaction as the change. The entry names the staff id, the action, and the kind and id of the record (the fine).
Source: audit policy 1 and 2 (for the reason, see Open questions 1); staff-data policy 1 (staff are identified by staff id).
Example: given staff `s1` waives fine 9 successfully, when the request ends, then exactly one new audit entry exists with staff id `s1`, entity `fine`, entity id 9 and an action that names the waiver; and it is committed only if the fine change is committed.

### R14. A refused waiver changes nothing and writes nothing
When a waiver is refused, the fine is unchanged, and no audit entry and no outbox message are written.
Source: audit policy 4 (a refused action writes nothing); architecture ("An error rolls the whole request back").
Example: given staff `s1` and fine 9 with 100 cents owed, when `s1` posts reason "" to `/fines/9/waive`, then the audit log and outbox have no new rows and fine 9 is unchanged.

### R15. Staff ids are never shown to members
A member's fine view, including the fine returned to the member, contains no staff id, so the member cannot see who waived a fine.
Source: staff-data policy 3 (a staff id is never shown to members).
Example: given `s1` has waived fine 9 of member 3, when member 3 lists `/members/3/fines`, then the listed fine shows `waived_cents` and no field holds a staff id.

### R16. Only the member and staff can see a member's fines
A waived fine is visible only to that member and to staff; any other member gets 403 when reading it.
Source: privacy policy 1.
Example: given fine 9 belongs to member 3 and has been waived, when member 4 lists `/members/3/fines`, then the reply is 403.

### R17. Logs hold no personal data about a waiver
The application log and the audit entry for a waiver never hold a member's name, email or card number, and never hold a title, author or work id next to a member id. Member ids are allowed.
Source: privacy policy 2 and 3; staff-data policy 1 (staff by id, never by name).
Example: given member 3 is named "Asha Rao" and `s1` waives fine 9, when the waiver is made, then no log line or audit entry contains "Asha Rao", member 3's email or card number, or any work id.

### R18. Errors use the standard shape, and an unknown fine is 404
Every refusal comes back as `{"error": {"code": ..., "message": ...}}`, raised through the shared error type. A fine id that does not exist gets 404.
Source: api policy 1 and 2.
Example: given no fine with id 999, when `s1` posts reason "x" to `/fines/999/waive`, then the reply is 404 with error code `not_found`.

## Design notes

- Money: a fine gets a new stored amount of cents, the amount waived, default 0, for existing fines. It is added by a new numbered migration in `lendline/migrations/`, which runs once at startup. Name in this note (`waived_cents`) is a proposal, chosen to match API policy 3; the intent does not name it.
- `lendline/fines.py` holds the rules. The unpaid figure becomes the amount, minus paid, minus waived. Three things use it: `balance_cents` (so balances and borrowing see waivers, R8), `pay` (so a payment cannot go past what is still owed once a waiver has been made), and the new waive function (R5, R6, R10). The new waive function also queues the member message through `lendline/outbox.py` (R11). It does not import `app` or `web`, as the architecture requires.
- `lendline/app.py`: one thin route, `POST /fines/{id}/waive`, shaped like the existing `pay_fine`: check staff, call the fines function, record the audit entry, return the fine. The fine view adds the waived amount and does not add the staff id (R15).
- The manager test (R10) reads the caller's staff id. `lendline/auth.py` already holds the caller, so a small "is a manager" property next to `is_staff` fits there. The 2000-cent figure is a rule of the library; it can sit as a constant next to the other fines rules, or in `lendline/config.py` beside `block_at_cents`. Either is fine; the intent does not say whether the library can change it.
- Transactions: each request already runs in one transaction and rolls back on any error. The fine change, the audit entry and the outbox message therefore commit together or not at all (R13, R14). No new transaction code is needed.
- Time: the rules do not depend on a time. If a time is stored later, it must come from `lendline/clock.py` in the `stamp` format (API policy 4).
- Unchanged: `lendline/audit.py` (its `reason` parameter already exists), `lendline/outbox.py`, `lendline/db.py`, `lendline/web.py`, the fines list paging (API policy 5), and the late-fee code.
- Tests: add cases to `tests/test_fines.py` using the existing `fine` fixture and `Library` helper. The examples in R1 to R18 map to them one to one.

## Out of scope

- Recording payments against fines. It exists already; only its unpaid check changes, as the design notes say.
- Changing a fine's amount or the rule that sets it (late fees).
- Undoing a waiver.
- Any lookup of titles or authors from the catalogue, and any change to scheduled jobs (`POST /jobs/<name>`), which write no audit entries (audit policy 3).
- Anything the intent lists as undecided (see Open questions): these are not built until they are answered.

## Open questions

Each of these is undecided in the ticket, the intent or the policies. None is decided here.

1. **Reason and the audit log: two policies disagree.** The reason is free text if Open question 3 is answered "free text".
   - `docs/policies/audit.md`, rule 2 (owner: head of lending): "The entry names the staff id, the action, the kind and id of the record, and the reason if one was given."
   - `docs/policies/staff-data.md`, rule 2 (owner: head of personnel): "Free text typed by staff isn't kept in any log, because it often names people."
   - If the reason is free text, these rules cannot both be followed for the audit entry. The head of lending and the head of personnel need to decide. Until then R13 leaves the reason out of the audit entry, and the reason is not stored anywhere by this spec.
2. Intent question 1: what happens when `amount_cents` is more than is still owed? Should the waiver be refused? The API policy says a valid request turned down by a library rule is 409. Payments today refuse an overpayment with 409 (`too_much`). Owner not named.
3. Intent question 2: does a waiver need a second person to approve it?
4. Intent question 3: is the reason a fixed list to pick from, or free text typed by staff? This decides whether Open question 1 applies.
5. Intent question 4: is there a limit on how many waivers one person can make, or a ceiling on what a manager can waive? (R9 and R10 are per waiver only.)
6. Intent question 5: should the member's message also say why the fine was waived? Privacy policy 4 bars titles and authors from the message, and a free-text reason can name a title, so the data protection lead should be asked too.
7. Intent question 6: if the same waiver is sent twice, or the fine is already paid in full or already waived, should the request be refused with a message, or quietly do nothing? Owner not named.
8. Intent question 7: is there a time limit on how old a fine can be and still be waived?
9. Intent question 8: how is a waived amount shown on a member's fine list, so that it cannot be mistaken for a payment? R1 and R15 only require the field to exist.
10. Intent question 9: is any kind of fine never waivable, whatever the reason?
11. Manager identification: the `mgr-` prefix is what the requester said; the intent does not confirm it. Who sets staff ids, and does the gateway in front of Lendline guarantee them? Who confirms that the prefix is the real rule? (`lendline/auth.py` trusts the `x-staff-id` header set by the gateway.)
12. Status code for a waiver over 2000 cents by a non-manager: 403 (the caller is the wrong kind of staff, API policy 2) or 409 (a library rule refuses a valid request, API policy 2)? Owner of the API policy is the platform lead; the owner of the 2000-cent rule is not named.
13. Is a reason made only of spaces "blank" (R3)? The intent says "blank" without defining it.
14. "A waiver is only made when there is a good reason" (intent): does the system check more than a non-blank reason, or is a non-blank reason enough, with the judgement left to staff?
15. Does the 2000-cent check (R10) apply to the amount actually waived when `amount_cents` is left out, as R10 currently says? This is a reading of "a waiver of more than 2000 cents", and the requester should confirm it.
