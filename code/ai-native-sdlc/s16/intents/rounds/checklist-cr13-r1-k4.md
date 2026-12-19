# Intent: Delete a member's data

Status: draft

## Problem

When someone leaves the library, the app keeps their personal data. Today there is no way to delete it: once a
member has been added, nothing in Lendline removes their details or their history, so the data stays on after they
have left.

## Who it affects

- Members who leave the library. Their name, email, card number, the messages they have been sent, their open
  holds and their loan records are the data in question.
- Library staff, who would carry out the deletion and need to know whether it has happened.
- Other members waiting for a copy that a leaving member has on hold. When that member's hold is cancelled, the copy
  goes to the next person waiting.

## What they want

People who leave the library have their data deleted.

The ticket also names the call the app should offer for this: `POST /members/{id}/erase`, which answers
`{"erased": true}` when the deletion has gone through.

When a member leaves:

- Their name, email and card number are removed.
- The messages the library sent them are deleted.
- Their open holds are cancelled, and a copy kept for one of those holds goes to the next person waiting.
- Their loan records stay, because the library counts loans for statistics.

Only library staff can carry this out. The member has to come to the desk, and a member asking for it themselves
gets 403.

## Rules and limits

Only what the requester has said:

- People who leave the library have their data deleted.
- Name, email and card number are removed.
- The messages the library sent the member are deleted.
- Open holds are cancelled. A copy kept for a cancelled hold goes to the next person waiting.
- Loan records are kept, because the library counts loans for statistics.
- Only staff may do it. A member asking for their own deletion gets 403.
- It is refused with 409 while the member still has items on loan or owes money. The member must return everything
  and pay before it can go ahead.
- When it succeeds, the answer is `{"erased": true}`.

Everything else still has to be decided. See Open questions.

## Out of scope

Nothing has been agreed as out of scope yet.

## Open questions

The requester does not know the answer to these yet:

1. Paid fines: are they kept, and if so for how long?
2. If the deletion is asked for twice, or fails halfway, what should happen?
3. Timing: does the deletion happen straight away, or after a waiting period?
4. Does it also apply to members who left before this is built?
5. Do the kept loan records still point to the member's id after the name, email and card number are removed?
6. For how long are loan records kept?
7. Is anyone else told that the deletion happened, such as the member? If so, by what channel and with what text?
8. The messages the library sent are also passed to the mail service. Must they be deleted there too, or only in
   the app?
