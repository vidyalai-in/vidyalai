# Intent: Delete a member's data

Status: draft

## Problem

When someone leaves the library, their personal data stays in the system. Today the app has no way to delete it.
A member's record holds their name, email and card number. The member is also linked to their loans, holds, fines
and the messages sent to them, and staff audit entries refer to some of those records. Nothing removes any of this
on request.

The ticket gives one reason: people who leave the library should have their data deleted. It gives no other reason.

## Who it affects

- Members who have left the library. Their personal data is what would be deleted.
- Library staff, who would carry out the deletion. Only staff may do it (see Rules and limits).
- Anyone who reads the member's records afterwards, since those records would no longer hold the deleted data.

## What they want

- An action on a member, called "erase", that deletes that member's data. The ticket names it as
  `POST /members/{id}/erase`.
- When it succeeds, the answer is `{"erased": true}`.
- Afterwards the member is treated as if they never existed: looking them up gives "not found".

## Rules and limits

- The action is for people who leave the library, as the ticket states.
- Only library staff may run the erase. A member asking for their own erase is refused with 403.
- Name, email and card number are erased.
- The messages sent to the member are deleted.
- Loan records stay, for statistics.
- The erase is refused with 409 while the member still has items on loan or still owes money.
- Open holds do not block the erase. They are cancelled.

## Out of scope

- Writing the spec and building the feature. This document only says what is wanted.
- Data that is not about a member, such as titles and authors, which the legacy catalogue owns.
- The library's existing policies in `docs/policies/` still apply to this work. They are not repeated here.

## Open questions

Not yet answered. The requester said they do not know the answer to items 1 to 8. Nobody has decided these yet.

1. Fine history: when a member is erased, are their fines deleted too, paid ones included, or kept?
2. Loan records stay for statistics. Do they keep the link to the member, or is the link removed?
3. Do the staff audit entries about the member's loans, holds and fines stay as they are?
4. Is the erase immediate and final? Does anyone get told when it is done, and if so, who and what?
5. What happens when the erase fails partway, or is called again for a member already erased?
6. Does the erase also apply to members who left before it is built, and to records already in the system?
7. Is there a waiting period between a member leaving and the erase, or can staff run it on the day the member leaves?
8. When an erase is refused with 409, does the member or staff member get told, and what does it say?
