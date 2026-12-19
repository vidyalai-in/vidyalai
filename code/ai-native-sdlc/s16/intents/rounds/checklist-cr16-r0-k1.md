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

- The number of copies to get is set so that there are at most 3 people waiting per copy. It is not simply the
  waiting holds minus the copies the library has.
- Missing copies do not count as copies the library has.
- A title with people waiting and no copies at all is always listed.

Everything else is in Open questions.

## Out of scope

Not in the ticket. The requester should confirm each of these:

- Placing orders for copies, with a supplier or the catalogue.
- Changing holds, copies or loans.
- Sending anything to members.

## Open questions

1. When the waiting holds do not divide evenly by 3, is the copy target rounded up? For example, does 7 waiting need 3 copies?
2. Do copies on loan count as copies the library has? Do copies on the hold shelf count?
3. Do holds that are already ready, with a copy on the hold shelf, count as waiting?
4. Who may read the report: library staff only, or any signed-in member too? (The requester does not know.)
5. Is a title listed when it needs no more copies (buy is 0), or only the ones that need copies?
6. In what order are the titles listed?
7. How up to date must the numbers be: live at the time of the request, or from the last daily run?
8. How long can the report get? Must it be split into pages?
