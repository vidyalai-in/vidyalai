# Intent: Delete a member's data

Status: draft

## Problem

When a person leaves the library, their data stays in the system. The app has no way to delete it: there is no route
or function that removes a member's data today. A member's record holds a name, an email address and a card number,
and it links to their loans, holds, fines and messages. The ticket does not say why the data should be deleted.

## Who it affects

- People who have left the library and whose data would be deleted.
- Library staff, who would carry out the deletion.
- Whoever uses the loan records that are kept for statistics (the ticket does not name them).
- The records that point at a member: their loans, holds, fines and queued messages, and any audit entries about them.

## What they want

Let people who leave the library have their data deleted.

When a member has left, staff delete their data. The member's name, email address and card number are removed, and the
messages sent to them are deleted. Their loan records are kept, for statistics. Their open holds are cancelled.

The ticket gives this interface: `POST /members/{id}/erase`, which answers `{"erased": true}`.

## Rules and limits

- Only staff may ask for a deletion. A request from the member themselves is refused with 403.
- A deletion is refused with 409 if the member still has items on loan or owes money.
- A waiting hold does not block a deletion, because open holds are cancelled.
- Removed: the member's name, email address and card number.
- Removed: the messages sent to the member.
- Kept: the member's loan records, for statistics.
- Cancelled: the member's open holds.

## Out of scope

None stated yet.

## Open questions

- Why: what is the reason for deleting the data?
- Trigger: does a deletion start from the member asking, or from staff recording that they have left?
- Fines: are the member's fine records kept or deleted? (Not known yet.)
- Audit entries: are the audit entries about the member's loans, holds or fines kept or deleted? (Not known yet.)
- Undo and waiting: can a deletion be undone, and is there a waiting period before it happens? (Not known yet.)
- Timing: from which day is any period counted, and what happens on closed days and to existing records? (Not asked yet.)
- Exceptions: should any case go ahead despite the refusal rules above, or do any members have different rules? (Not asked yet.)
- Messages: is anyone told that the data was deleted, or that a deletion was refused, and what should it say or show?
  (Not asked yet.)
- Re-joining: can someone whose data was deleted join again later with the same name, email address or card number?
  (Not asked yet.)
- Failure: what should the caller get back when a member is already deleted, when a deletion is asked for twice, or
  when it fails partway through? (Not known yet.)
