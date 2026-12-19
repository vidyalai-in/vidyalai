# Intent: Show borrowing history

Status: draft

## Problem

A member can see the loans they have out now, but not the ones they have already returned. The loans list
(`GET /members/{id}/loans`) shows only open loans, and no other list of loans exists. Once a book is back, a
member has no way to see that they borrowed it. The ticket asks for a way to see that history.

The requester's reason is only that members should be able to see what they borrowed in the past. They did not
say more about why.

## Who it affects

- Members, who would see their own past borrowing.
- Library staff, who answer questions from members and handle the loans service.
- The legacy catalogue team. Titles and authors come from the catalogue, which is a shared system with a low
  request limit, so each page of history adds lookups to it.

## What they want

- A way for a member to see what they borrowed in the past.
- Each entry shows the title and the author of the item borrowed.
- Served at `GET /members/{id}/history`, which returns a list of past loans.

## Rules and limits

- Members can see what they borrowed in the past.
- The history includes only loans that have been returned. Loans that are still out are not included.
- The history shows only loans returned in the last 365 days.
- The most recently returned loan comes first.
- Each entry has a title and an author. Nothing else is stated yet.

## Out of scope

- Nothing has been ruled out by the requester yet. The ticket names no other features.
- Not part of the ticket as written: changes to the current loans list or the loan records, and any history of
  holds or fines.

## Open questions

1. Besides title and author, should each entry show dates, such as when it was borrowed, when it was due and
   when it was returned? Or only title and author? The requester did not know.
2. Should the 365-day limit be fixed, or should the library be able to change it? The requester did not know.
3. Are old loan records ever deleted? The requester did not know.
4. Who should decide questions 1 to 3? The requester did not know. A product owner needs to name the decider.
