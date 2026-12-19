# Intent: Show borrowing history

Status: draft

## Problem

Members cannot look back at what they borrowed in the past. The service keeps a record of every loan, including
loans that have been returned, but the only list it gives a member shows loans that are still out. Once an item is
returned, the member has no list in the service that shows it.

The titles and authors are not kept with the loan records. They come from the legacy catalogue, which is shared with
other libraries.

The ticket gives no reason beyond wanting members to see what they borrowed in the past.

## Who it affects

- Members, who would be able to see their own past borrowing.
- Library staff, who can look at a member's history. Which staff may do so is still open.
- The integrations lead, because titles and authors would be read from the legacy catalogue.

## What they want

Members can see a list of the loans they had in the past. Each entry shows the title and author of what was borrowed.

Staff can also look at a member's history. When they do, they give a reason, and an audit entry is written for the
member.

The ticket also suggests a read endpoint for this list, `GET /members/{id}/history`. The spec writer decides the
details.

## Rules and limits

- Members can see what they borrowed in the past.
- Only loans that have been returned are shown. Loans that are still out are not.
- Only loans returned in the last 365 days are shown.
- Each entry shows the title and the author.
- Staff can look at a member's history too. They must give a reason.
- An audit entry is written for the member when staff look at their history.

Nothing else has been set yet. The open questions below are what still has to be decided.

## Out of scope

Nothing has been ruled out yet. See Open questions.

## Open questions

Still open, not yet asked:

- Should each entry show when it was borrowed and when it was returned? The requester does not know yet. Dates
  stay open.

Round 2, waiting for the answers:

1. Which staff may look at a member's history: any member of staff, or only some of them?
2. When staff look at a member's history, is the member told? If so, how, and what should it say?
3. Does a loan returned today count among the last 365 days, and does a loan returned exactly 365 days ago count?
4. Should the reason staff give be free text, or chosen from a list?
