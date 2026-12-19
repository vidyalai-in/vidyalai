# Intent: Which titles need more copies

Status: draft

## Problem

Lendline records the holds people place and the copies the library owns, but it has no report that puts the two
together. From the application, nobody can see which titles have more people waiting than copies, or how many more
copies the library should get. The ticket does not say what is done today instead, or why this is needed now.

## Who it affects

The ticket was filed by someone who works at the library and can answer questions. It does not name the people who
would read the report. The requester did not know who would read it.

## What they want

A report that shows which titles need more copies. For each title it shows:

- the title;
- how many holds are waiting for it;
- how many copies the library has;
- how many more copies to get.

The ticket asks for something to read. It does not ask for anything to be bought, ordered or changed.

## Rules and limits

- Only titles that need more copies are shown. A title with 3 or fewer people waiting per copy is not shown.
- The copies needed for a title are the people waiting divided by 3, rounded up. For example, 7 people waiting
  needs 3 copies in total.
- `buy` is the copies needed minus the copies the library has. For example, 7 people waiting and 1 copy the library
  has gives `buy` of 2.
- Missing copies do not count as copies the library has.

The ticket gives no other rules. What counts as waiting, whether copies out on loan count, who may read the report,
how many titles it shows, and what it shows when something can't be found are all open questions below.

## Out of scope

- Buying, ordering or adding copies. The ticket only asks to show the numbers.
- Showing who is waiting for a title. The fields the ticket asks for do not include members.

## Open questions

- Does "waiting" count only holds that have no copy yet, or also holds whose copy is already on the hold shelf?
  (Requester: don't know.)
- Do copies that are out on loan count as copies the library has? (Requester: don't know.)
- What do people do today to decide which titles to buy, and why is this needed now? (Requester: don't know.)
- Who may open the report: staff only, or members too?
- Is there a limit on how many titles the report shows? (Requester: don't know.)
- In what order are the titles listed?
- Are the numbers taken as they are right now, or for a day the reader chooses? (Requester: don't know.)
- Titles come from the legacy catalogue, which Lendline does not own. What should the report show for a title the
  catalogue can't give, or when the catalogue is down? (Requester: don't know.)
- What should happen when the numbers can't be worked out?
