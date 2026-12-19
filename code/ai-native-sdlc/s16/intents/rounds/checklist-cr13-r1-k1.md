# Intent: Delete a member's data

Status: draft

## Problem

When someone leaves the library, the app keeps their personal data. Today there is no way to delete it: once a
member has been added, nothing in Lendline removes their details or their history, so the data stays on after they
have left.

## Who it affects

- Members who leave the library. Their name, email, card number, messages they have been sent, and their loan
  records are the data in question.
- Library staff, who would carry out the deletion and need to know whether it has happened.

## What they want

People who leave the library have their data deleted.

The ticket also names the call the app should offer for this: `POST /members/{id}/erase`, which answers
`{"erased": true}`.

When a member leaves:

- Their name, email and card number are removed.
- The messages the library sent them are deleted.
- Their loan records stay, because the library counts loans for statistics.

Only library staff can carry this out. The member has to come to the desk, and a member asking for it themselves
gets 403.

## Rules and limits

Only what the requester has said so far:

- People who leave the library have their data deleted.
- Name, email and card number are removed.
- The messages the library sent the member are deleted.
- Loan records are kept, because the library counts loans for statistics.
- Only staff may do it. A member asking for their own deletion gets 403.
- It is refused with 409 while the member still has items on loan or owes money. The member must return everything
  and pay before it can go ahead.

Everything else still has to be decided. See Open questions.

## Out of scope

Nothing has been agreed as out of scope yet.

## Open questions

Not known by the requester (they said they don't know; these are not to be asked again):

1. Paid fines: are they kept, and if so for how long?
2. If the deletion is asked for twice, or fails halfway, what should happen?
3. Timing: does the deletion happen straight away, or after a waiting period?
4. Does it also apply to members who left before this is built?

Round 2 (asked, no answer yet):

5. Open holds (waiting, or ready to collect): when a member is deleted, should the deletion be refused, should the
   holds be cancelled, or should the holds be removed with the rest?
6. After the name, email and card number are removed, should each kept loan still point to a member id? And how long
   are loan records kept?
7. Output: what does staff get back when the deletion succeeds, and is anyone else told, such as the member, by what
   channel and with what text?
8. The messages the library sent are also held by the mail service after the app has passed them on. Must those be
   deleted there too?
