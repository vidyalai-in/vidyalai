# Intent: Show titles in the loans list

Status: draft

## Problem

The loans list for a member shows each loan as a copy number and dates only. It doesn't say what the item is, so a
reader can't tell from the list what they have borrowed. Titles and authors are kept in the legacy catalogue, not in
Lendline, which only stores a catalogue id for each copy. Why the list needs this, and what happens today when a
reader can't tell the items apart, has not yet been stated by the requester.

## Who it affects

Anyone who can read a member's loans list today: the member it belongs to, and library staff. The list is open to
exactly these two, and today both see only copy numbers.

## What they want

The loans list shows the title and the author of each loan, in addition to what it shows today.

## Rules and limits

- The list keeps its current fields.
- Each item in the list gains a title and an author.
- When the catalogue doesn't know the item behind a loan, its title is "Unknown title" and its author is null.
- The single-loan view (one loan, looked up by its id) also gains a title and an author, the same as the list.

## Out of scope

Not asked for in the ticket, so treated as out of scope until confirmed:

- Changing any other list (holds, fines).
- Changing which loans appear in the list, or how it is paged.

## Open questions

1. Why is this wanted, and what goes wrong for members or staff today when the list shows only copy numbers?
   The requester doesn't know the full reasons. The ticket only asks for titles instead of copy numbers.
2. What happens when the catalogue can't be reached at all? The requester doesn't know.
3. Should the list also show loans that have been returned, or only the loans still out, as it does now?
   The requester doesn't know.
4. If the catalogue knows the item but has no author for it, what should the author be: null, or something else?
   The requester doesn't know.
