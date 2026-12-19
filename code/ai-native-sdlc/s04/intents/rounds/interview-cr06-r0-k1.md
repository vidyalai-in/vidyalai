# Intent: Show titles in the loans list

Status: draft

## Problem

The loans list shows only copy numbers, the ids of the physical copies a member has borrowed. From the list alone,
nobody can tell which title each loan is. Titles and authors are not stored with loans today: they belong to the
library's legacy catalogue, which the loans service does not own.

Who raised this, why, and what people do today without titles is not known yet (see Open questions).

## Who it affects

- Members who look at their own loans in the phone app. The phone app uses the loans list.
- Library staff who look up a member's loans, if they see the list (not yet confirmed; see Open questions).

## What they want

- The loans list shows the title and the author of each loan, not only its copy number.
- The list is `GET /members/{id}/loans`. Each item keeps the fields it has today and gains `title` and `author`.
- The single-loan page, `GET /loans/{id}`, shows the title and the author too.

## Rules and limits

- Only what the requester has said: each item in `GET /members/{id}/loans` keeps its current fields and adds
  `title` and `author`.
- The single-loan page shows the title and the author too.

## Out of scope

- Anything the ticket does not name. The ticket covers the loans list.
- Changes to what the list contains. It lists open loans, as it does today.

## Open questions

- Does `GET /loans/{id}` need to gain `title` and `author` as part of this change? It does not return them today.
- Should titles also appear on the holds list? The requester does not know.
- Which other screens or apps show the loans list, and do members, staff or both see it? The requester knows only
  that the phone app uses it.
- What problem prompted this, who raised it, and what do they do today without titles? The requester does not know.
