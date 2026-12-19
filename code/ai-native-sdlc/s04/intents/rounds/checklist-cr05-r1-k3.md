# Intent: Show borrowing history

Status: draft

## Problem

Members can see what they have on loan now, but not what they borrowed in the past. The ticket asks that members
be able to look back over their earlier loans. The ticket does not say why this is needed.

## Who it affects

- Members, who would be able to see their own past loans.
- Library staff, who may be asked to look up a member's past loans at the desk.
- The legacy catalogue, which owns titles and authors and is shared with other libraries. Lendline does not store
  titles or authors itself, so the history depends on the catalogue for them.

## What they want

- A way to get a member's past loans: `GET /members/{id}/history`.
- The result is a list of past loans. Each entry shows the title and the author of the item borrowed.

## Rules and limits

- Only loans that have been returned appear. Loans still out are not in the history.
- Only loans returned in the last 365 days are shown. The 365 days are counted back from today.
- Staff see the same list, with the same 365-day limit, as the member does.
- The list is newest first: the loan returned most recently is at the top.
- Each entry has a title and an author.
- Apart from the 365-day limit, the requester knows of no loans that must never appear in a history. This includes
  loans whose copy was later reported missing.
- Nothing else is stated yet. Anything about the exact edge of the 365 days, what else is shown, or items the
  catalogue doesn't know is an open question below.

## Out of scope

- Showing current loans, holds or fines. The ticket asks only for past loans.
- Any change to how loans are made or returned.
- Any change to the legacy catalogue.

## Open questions

- Should each entry show anything besides the title and author, such as the date borrowed or the date returned?
  The requester does not know yet.
- Does a loan returned exactly 365 days ago appear? The requester does not know yet.
- What should happen to an entry when the catalogue has no title or author for the item: keep the entry with those
  fields empty, or leave the entry out? The requester does not know yet.
