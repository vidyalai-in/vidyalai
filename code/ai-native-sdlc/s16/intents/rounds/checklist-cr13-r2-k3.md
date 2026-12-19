# Intent: Delete a member's data

Status: draft

## Problem

When a person leaves the library, their data stays in the system. The app has no way to delete it: there is no route
or function that removes a member's data today. A member's record holds a name, an email address and a card number,
and it links to their loans, holds, fines and messages. The requester gives no reason beyond the wish that people who
leave the library have their data deleted.

## Who it affects

- People who have left the library and whose data would be deleted.
- Library staff, who carry out the deletion at the desk when the member comes in.
- Whoever uses the loan records that are kept for statistics (the ticket does not name them).
- The records that point at a member: their loans, holds, fines and queued messages, and any audit entries about them.

## What they want

Let people who leave the library have their data deleted.

When a member has left, staff delete their data at the desk. The member's name, email address and card number are
removed, and the messages sent to them are deleted. Their loan records are kept, for statistics. Their open holds are
cancelled. Afterwards the member's page gives 404.

The ticket gives this interface: `POST /members/{id}/erase`, which answers `{"erased": true}`.

## Rules and limits

- Only staff may start a deletion. The member has to come to the desk; a request from the member themselves is refused
  with 403.
- A deletion is refused with 409 if the member still has items on loan or owes money.
- A waiting hold does not block a deletion, because open holds are cancelled.
- Removed: the member's name, email address and card number.
- Removed: the messages sent to the member.
- Kept: the member's loan records, for statistics.
- Cancelled: the member's open holds.
- After a deletion, the member's page gives 404.
- No exception to the refusal rule has been named, and no members with different rules have been named.

## Out of scope

None stated yet.

## Open questions

- Fines: are the member's fine records kept or deleted? (Not known.)
- Audit entries: are the audit entries about the member's loans, holds or fines kept or deleted? (Not known.)
- Undo and waiting: can a deletion be undone? (Not known.)
- Timing: does a deletion take effect as soon as staff ask for it, or from a date counted from something, such as the
  member's last loan being returned? Can a deletion be asked for on a day when the library is closed? (Not known.)
- Messages: is anyone told that the data was deleted, or that a deletion was refused, and what should it say or show?
  (Not known.)
- Re-joining: can someone whose data was deleted join again later with the same name, email address or card number?
  (Not known.)
- Failure: what should the caller get back when a deletion is asked for twice, or when it fails partway through? (Not
  known.)
