# Intent: Check in the night book drop in one go

Status: draft

## Problem

Items that members return through the night book drop have to be checked in by staff. Today the lending service
records a return one loan at a time (as far as the code shows, each return is one request for one loan). The
ticket asks for staff to be able to check in everything from the drop in one action, instead of one at a time.
The ticket does not say how long this takes today or how many items a typical drop holds.

## Who it affects

- Library staff who empty the night book drop and check the items in.
- Members whose items are in the drop, because their loans close and any late fee or hold notice follows from the
  check-in.
- The other parts of the library that read the same loans, copies and holds.

## What they want

- Staff hand over a list of copies from the drop and get back one answer for the whole list.
- The answer has one entry per copy, in the order the copies were scanned, saying either that the copy was
  returned or a short code for what went wrong with it.
- A problem with one copy does not stop the other copies in the list from being checked in.
- The check-in does the same things a single return does today: the loan closes, late fees are charged, and a copy
  with a waiting hold is kept for that member.

## Rules and limits

- Only staff check items in. The ticket does not say anything about members doing it.
- A list holds at most 100 scans. A longer list is refused as a bad request, and nothing in it is checked in.
- The request is a list of copy ids. Each entry in the answer is either `returned` or a short code.
- The answer lists entries in the order the copies were scanned.
- A copy scanned twice in one list appears only once in the answer.
- The return date for an item from the drop is the last open day before the day of check-in, not the day staff
  check it in. Late fees are worked out from that return date.
- Short codes besides `returned`:
  - `unknown_copy`: the copy id does not exist.
  - `not_on_loan`: the copy is not out on loan. This also covers a copy that was already checked in.

## Out of scope

- Nothing has been said yet about what is excluded. The requester has not ruled anything out.

## Open questions

- "Last open day before today": is "before today" strictly earlier? So a check-in on Monday gives the return date
  as the last open day before Monday, and a check-in on an open day gives the day before it?
- If the list fails part way (for example the connection drops), or the same list is sent twice, what should staff
  see, and can they safely send it again without checking anything in twice?
- Is any other short code needed, for example for a copy marked missing?
- When a checked-in copy has a waiting hold, should the member's "ready" message still go out for each copy?
- When a late fee is charged from the drop, should the member be told?
