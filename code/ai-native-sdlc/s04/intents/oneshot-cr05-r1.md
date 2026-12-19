# Intent: Show borrowing history

Status: draft

## Problem

Members cannot see what they have borrowed in the past. The library keeps a record of every loan, including
loans that were returned, but the service offers no way to read the closed ones. The one loan list it does offer
shows only loans that are still out, by copy number and dates, not by what the book is. A member who wants to
remember a title they read last year has nowhere to look.

## Who it affects

- Members, who borrow from the library and want to look back at their reading.
- Anyone who depends on titles and authors being attached to loans. Those come from the legacy catalogue, which
  owns them. The lending service does not hold them today.

## What they want

- A member can see a list of their past loans.
- Each loan in the list shows the title and the author of the item borrowed.
- The ticket proposes a read-only route for this, per member: `GET /members/{id}/history`.

## Rules and limits

- The ticket gives no rules or limits beyond the above. Anything about who may see the list, which loans it
  covers, how it is ordered or how many it returns is open (see below).

## Out of scope

- Holds, fines and reminders. The ticket asks only about loans.
- Changing how loans are borrowed or returned.
- Changing the catalogue, or adding titles and authors to the lending service's own records.
- Any change to the current open-loans list.

## Open questions

- Who may read a member's history: the member only, or staff too? The ticket does not say.
- Which loans count as "past": only those already returned, or also loans that are still out?
- What should a loan show when the catalogue cannot supply its title or author, for example because the catalogue
  is down or does not know the item? Show a blank, show a placeholder, or fail the whole list?
- Is there a limit on how far back the history goes, or does it show every loan a member has ever had?
- In what order should the loans appear: most recent first, or oldest first?
- Should the list be split into pages if a member has many past loans? If so, how many per page?
- Should a loan still appear if its copy has since been marked missing or withdrawn?
