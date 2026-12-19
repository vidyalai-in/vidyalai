# Intent: Pause a hold

Status: draft

## Problem

Members can place holds on titles that are out on loan. When a copy comes back, the first person in line gets it
and is told to collect it. A member who is away cannot collect, and a hold has no way to wait for them. Today the
only thing a member can do with a hold is cancel it. Cancelling closes the hold for good, so the member loses their
place, and if their copy is already waiting on the shelf, it goes to the next person in line.

The ticket does not give the reason in its own words. The reading above comes from the code: a cancel closes the
hold, and cancelling a ready hold passes its copy on to the next waiting hold.

## Who it affects

- Members who have holds and will be away for a while.
- Other members waiting for the same titles, since a paused hold may change who gets a returned copy next.
- Library staff who handle holds on the desk. The ticket does not say whether they are involved.

## What they want

A member can pause one of their own holds while they are away, and set the day the pause ends. The pause is
requested with that end date, and the hold comes back in the reply, so the member can see its new state.

## Rules and limits

- Only what the ticket states:
  - A member can pause a hold while they are away.
  - The pause is given an end date, as a calendar day (YYYY-MM-DD).
  - The request returns the hold.

## Out of scope

- Placing, collecting or returning holds and loans, and the rules for them, except where the pause has to affect them.
- Fines, copies and the legacy catalogue.
- Any change to how holds are placed or queued that the pause does not need.

## Open questions

1. Who may pause a hold: only the member it belongs to, or also staff acting for a member at the desk?
2. Can a hold that already has a copy waiting on the shelf be paused? If so, does the copy stay reserved for the
   member, or does it go to the next person in line?
3. Does a paused hold keep its place in the queue, or does it lose it?
4. Does the pause end by itself on the end date? Can the member end it early, and can they change the date later?
5. What dates are allowed? Must the end date be later than today? Is there a longest pause? Can a hold be paused
   more than once?
6. The code says a copy is kept for a set number of days once it is ready, but nothing in the code ends that
   period. Does a pause stop that clock, and does the clock run out for a paused hold?
7. Should the member be told when a pause starts or ends? If so, what should the message say?
8. Can a member still cancel a hold while it is paused?
9. The ticket asks for a pause to return the hold. Is that enough to show the member the end date and the state
   of the hold, or do they need anything more?
