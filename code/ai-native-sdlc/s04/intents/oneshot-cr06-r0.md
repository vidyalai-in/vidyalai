# Intent: Show titles in the loans list

Status: draft

## Problem

The loans list for a member shows only copy numbers. A copy number says nothing about what the member
borrowed, so the list isn't useful to the person looking at it. Today the library's own records hold only a
work id for each copy; the titles and authors are kept by the legacy catalogue, which the list doesn't read.

## Who it affects

- Members, who see the list of loans they currently have out.
- Staff, who can also call the same list for a member.
- Whoever maintains the loans API, since the response changes shape.

## What they want

The loans list should show the title and author of each loan, not only the copy number.

## Rules and limits

- `GET /members/{id}/loans` keeps all of its current fields.
- Each item in the list also gets `title` and `author`.

## Out of scope

- Any change to the other loan endpoints (one loan, borrowing, returning).
- Changes to how titles and authors are stored or to the legacy catalogue itself.

## Open questions

- What should an item show when the catalogue has no record of its work, or cannot be reached at the time of
  the request? Should the list still load?
- What should `author` show for a work with more than one author?
- Should `title` and `author` be shown on the single-loan endpoint and on the response to borrowing a copy as
  well, or only on the member's list?
- Is the list still limited to loans that are not yet returned, as it is today?
