# Intent: Which titles need more copies

Status: draft

## Problem

Library staff cannot see, in one place, which titles have more people waiting for them than the library has copies.
Holds are kept per member and copies per copy, and the app has no view per title. Deciding what to buy therefore
means working it out by hand from separate lists. The ticket does not say how this is done today.

## Who it affects

- Library staff who decide which titles to buy more copies of.
- Members who have placed holds. Their holds are what the numbers count, but the ticket's report carries no member
  information.

## What they want

A read-only report that shows which titles need more copies. For each title it shows:

- the title's id and its name,
- how many holds on it are waiting,
- how many copies the library has,
- how many more copies to get.

The ticket describes the last figure as "how many more copies to get".

## Rules and limits

- The number of copies a title should have is enough that there are at most 3 people waiting per copy. For example,
  7 people waiting need 3 copies. It is not simply the waiting holds minus the copies the library has.
- How many more copies to get is that target minus the copies the library has.
- Missing copies do not count as copies the library has.
- A title is listed only when more than 3 people are waiting per copy. A title that needs no more copies is left out.
- A title with people waiting and no copies at all is always listed.
- Titles are listed with the titles that have no copies first, then the rest from the most people waiting per copy
  down.

Everything else is in Open questions.

## Out of scope

Not in the ticket. The requester should confirm each of these:

- Placing orders for copies, with a supplier or the catalogue.
- Changing holds, copies or loans.
- Sending anything to members.

## Open questions

1. Do copies on loan count as copies the library has? Do copies on the hold shelf count? (The requester does not know.)
2. Do holds that are already ready, with a copy on the hold shelf, count as waiting? (The requester does not know.)
3. Who may read the report: library staff only, or any signed-in member too? (The requester does not know.)
4. How up to date must the numbers be: live at the time of the request, or from the last daily run? (The requester does not know.)
5. How many titles could the report have at most, and must it be split into pages? (The requester does not know.)
