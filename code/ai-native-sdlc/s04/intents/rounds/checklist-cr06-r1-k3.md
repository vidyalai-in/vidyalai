# Intent: Show titles in the loans list

Status: draft

## Problem

The loans list for a member, `GET /members/{id}/loans`, shows only copy numbers. Each item has an id, the member
id, a copy id, the borrowed and due dates and the return date. Nothing on the list says which book an item is.

The ticket asks for the title and the author of each loan to be shown in the list. The requester does not know
yet why this is needed. See open questions.

## Who it affects

- Members who look at their own loans.
- Staff who look at a member's loans.
- The legacy catalogue, which owns titles and authors and is shared by eleven libraries. The list gets its titles
  and authors from there.

## What they want

- Each item in the loans list also shows the title and the author of the loan's work. The fields the list already
  shows stay as they are.
- The single-loan view, `GET /loans/{id}`, also shows the title and the author of the loan's work.

## Rules and limits

- `GET /members/{id}/loans` keeps its current fields and adds `title` and `author` to each item.
- If the catalogue has no record of a loan's work, the item's title shows as "Unknown title" and its author as null.

## Out of scope

- Anything in the ticket beyond the loans list and the single-loan view. Holds are not decided; see open questions.
- Changes to how loans are made, returned or charged.

## Open questions

1. Should the title and author also show on holds, `GET /members/{id}/holds`? The requester does not know.
2. When a work has more than one author, what should the author show: all of them, the first, or something else?
   The catalogue record has one author field. The requester does not know.
3. Why do members or staff need titles here? What do they do with this list today that copy numbers do not let
   them do? The requester does not know.
