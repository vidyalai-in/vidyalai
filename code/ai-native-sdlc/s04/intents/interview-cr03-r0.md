# Intent: Waive a fine

Status: draft

## Problem

Staff can record a payment against a fine, but they cannot cancel what a member owes on it. There is no way to waive a fine today. The ticket asks for one, for the case where there is a good reason to let a fine go.

Money still owed on fines counts toward a member's balance, and the library stops new loans once a member owes too much. A fine that should not stand therefore keeps blocking the member until someone can take it off the record.

## Who it affects

- Library staff, who would make the waiver.
- Library managers, who must make any waiver above the staff limit.
- Members who have a fine. Their balance goes down when a fine is waived, and they are told how much was waived.
- Anyone who later checks what staff did to a member's fines. Staff actions on fines are already written to the audit log.

## What they want

- Staff can waive a fine, or part of one, when there is a good reason for it.
- The waiver request gives the reason, and optionally the amount to waive in cents.
- The response is the fine as it stands after the waiver, the same way the payment action returns the fine.
- The member gets a message saying how much was waived, written like $2.50.

## Rules and limits

- Only staff can waive a fine.
- Every waiver needs a reason. A missing or blank reason is refused with a 400.
- If the amount is given, only that much is waived.
- If the amount is left out, the whole unpaid rest of the fine is waived.
- A fine that is already partly paid keeps what was paid. Only the unpaid part is waived.
- Any member of staff can waive up to 2000 cents in one request. A larger waiver needs a manager, whose staff id starts with `mgr-`.
- If the amount is left out and the unpaid rest is more than 2000 cents, a manager has to make the waiver.

## Out of scope

- Changing how fines are created or how late fees are worked out.
- Changing how payments work.

## Open questions

- If the amount given is more than the member still owes on the fine, should the request be refused, or should only what is owed be waived? (Requester: don't know.)
- Is there a fixed list of good reasons that staff pick from, or does staff type the reason in their own words? (Requester: don't know.)
- Can a fine be waived again after a waiver, or can a waiver be undone? (Requester: don't know.)
- Do waivers on the same fine add up toward the 2000-cent limit, or does each request start again? (Requester: don't know.)
