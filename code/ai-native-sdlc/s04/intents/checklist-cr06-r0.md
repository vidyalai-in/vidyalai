# Intent: Show titles in the loans list

Status: draft

## Problem

The loans list shows a member's loans by copy number only. A copy number doesn't say which book it is, so the list
doesn't tell the reader what the member has borrowed. The list should show the title, not just the copy number.

The ticket doesn't say what people do with the list or why the title is needed. The requester doesn't know either
(see open questions).

## Who it affects

- Anyone who reads a member's loans list today: the member, and library staff. (Today the list is only readable by
  the member it belongs to and by staff.)
- Whoever consumes `GET /members/{id}/loans`. The ticket says the endpoint keeps its current fields, so existing
  readers should not break.
- The legacy catalogue, which holds the titles and authors. This list would start depending on it for those fields.

## What they want

- The member's loans list shows the title of each loan's book, not only its copy number.
- The list also shows the author of each book.
- Everything the list shows today stays as it is.

## Rules and limits

- `GET /members/{id}/loans`: each item keeps its current fields and adds `title` and `author`.
- Where the catalogue doesn't know the work at all, the title shows as "Unknown title" and `author` is null.

The requester has not set any other limit.

## Out of scope

- Anything the ticket doesn't mention.
- Titles and authors on the other member lists, such as holds and fines. The requester doesn't know whether these
  are wanted; see open questions.

## Open questions

- Should the list show only the loans that are still open, as it does now, or also loans that have been returned?
- A book can have several authors, or the catalogue can list none for a known work. How should `author` show these
  cases? Only the unknown-work case is settled, above.
- Who looks at this list, and what does the title help them do?
- Should titles and authors also appear on the holds and fines lists, or only on loans?

The requester answered "I don't know" to the first, third and fourth questions, and to the several-authors case.
They can't settle these, so someone else needs to decide them before a spec is written.
