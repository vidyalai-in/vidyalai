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
  check it in. Late fees are worked out from that return date. For example, a check-in on Tuesday gives Monday as the
  return date, if Monday is open.
- Short codes besides `returned`:
  - `unknown_copy`: the copy id does not exist.
  - `not_on_loan`: the copy is not out on loan. This also covers a copy that was already checked in. So if the same
    list is sent twice, the copies checked in by the first send come back as `not_on_loan` on the second.

## Out of scope

- Nothing has been said yet about what is excluded. The requester has not ruled anything out.

## Open questions

- Which days is the library closed? The requester did not know which days are open, so the return date for a
  check-in on a day after a closed day is not settled. The code at present closes the library on Sundays only, and
  has no list of other closed dates. Whether the code's rule is right is not yet confirmed.
- "Last open day before today": is "before today" strictly earlier? That is, on an open day, is the return date the
  day before it?
- If the list fails part way (for example the connection drops), what should staff see? The requester does not know.
  Is it safe to send the same list again after a failure? The requester does not know.
- Is any other short code needed, for example for a copy marked missing or a copy on the hold shelf? The requester
  does not know.
- When a checked-in copy has a waiting hold, should the member's "ready" message still go out for each copy? The
  requester does not know.
- When a late fee is charged from the drop, should the member be told? The requester does not know.
