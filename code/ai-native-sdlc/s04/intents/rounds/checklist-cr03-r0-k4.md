# Intent: Waive a fine

Status: draft

## Problem

Staff can record a payment against a fine, but nothing lets them cancel a fine that should not be owed. The ticket
says a fine should be cancelled when there is a good reason, and today there is no way to do that in Lendline.

## Who it affects

- Library staff who handle members' fines. They are the ones who would waive a fine.
- Managers, who are needed for larger waivers (see below).
- Members who owe a fine. Their balance goes down when a fine is waived. Today, a balance at or above the
  library's limit stops the member from borrowing, so a waiver can change whether they can borrow.

## What they want

Staff can waive a fine, wholly or in part, with a stated reason. The ticket proposes this call:

`POST /fines/{id}/waive` with a body of `{"reason": "...", "amount_cents": 100}`. It returns the fine.

- `amount_cents` is the part of the fine to waive. A partial waiver is allowed.
- A waiver can be made after part of the fine has been paid. It covers the unpaid rest.
- If `amount_cents` is left out, the whole amount still unpaid on the fine is waived.
- A reason is required. A blank reason is refused.
- When a fine is waived, the member gets a message that says how much was waived, written like `$2.50`.

## Rules and limits

- A waiver is only made when there is a good reason, as the ticket says.
- A waiver is not a payment. Making a waiver does not change the amount paid on the fine.
- Any member of staff can waive up to 2000 cents per waiver.
- A waiver of more than 2000 cents needs a manager. The requester says a manager's staff id starts with `mgr-`.

## Out of scope

- Recording payments against fines. This already exists and is not part of this ticket.
- Changing the amount of a fine or the rule that sets it.
- Undoing a waiver. The ticket does not ask for it.

## Open questions

1. What does `amount_cents` mean when it is more than is still owed on the fine? Should the request be refused?
   (Not known.)
2. Does a waiver need a second person to approve it? (Not known.)
3. Are reasons a fixed list to pick from, or free text written by the staff member? (Not known.)
4. Is there a limit on how many waivers one person may make, or a ceiling on what a manager may waive?
   (Not known.)
5. Should the member's message also say why the fine was waived? (Not known.)
6. If the same waiver is sent twice, or the fine is already paid in full or already waived, should the request be
   refused with a message, or quietly do nothing? (Not known.)
7. Is there a time limit on how old a fine can be before it can no longer be waived? (Not known.)
8. On a member's fine list, how should a waived amount be shown, so that it can be told apart from a payment?
   (Not known.)
9. Is there any kind of fine that can never be waived, whatever the reason? (Not known.)
