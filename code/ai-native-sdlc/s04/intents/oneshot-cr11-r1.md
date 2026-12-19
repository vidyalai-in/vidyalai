# Intent: Check in the night book drop

Status: draft

## Problem

Items that members put through the night book drop have to be checked in by staff. Today the system checks in one
loan per request, and the request names the loan, not the copy that was scanned. So the staff member has to work out
which loan each scanned copy belongs to and check them in one by one. The ticket asks for a way to check in everything
from the drop in one go.

## Who it affects

- Library staff, who check the drop in.
- Members whose items come back through the drop. Checking an item in today can charge a late fee, and it can tell
  the next member waiting for that title that their item is ready. The ticket does not say whether check-ins from the
  drop should do the same.
- Members waiting for a title that comes back through the drop.

## What they want

- Staff can check in every copy from the night book drop in a single action, by giving the list of scanned copies.
- The answer gives one result for each scanned copy, in the order the copies were scanned.
- Each result is either "returned", or a short code saying what went wrong for that copy.

The ticket gives no other reason than wanting everything checked in in one go.

## Rules and limits

- Only staff check items in.
- The input is the list of copies scanned from the drop.
- The answer lists the copies in the order they were scanned.
- Each result is "returned" or a short code for what went wrong.

The ticket sets no other limits.

## Out of scope

- Scanning the items, and the drop itself. The ticket starts from the list of scanned copies.
- Changing how a single loan is returned today. The ticket does not ask for that.

## Open questions

- A scanned copy has to be matched to the loan that is open on it. What should happen when there is no open loan for a
  copy: it is on the shelf, it is marked missing, or the copy is not known at all? Which short codes are needed, and
  what does each one mean?
- If one copy in the list fails, do the others still get checked in, or does the whole list fail?
- Is there a largest number of copies allowed in one list? What happens with an empty list?
- What is the result for a copy that appears twice in the same list?
- Should a check-in from the drop do everything a normal return does, including charging a late fee and telling the
  next waiting member? Or is it only the check-in?
- For a late fee, which day counts as the return day for an item from the drop: the day it was dropped, or the day it
  was checked in? The ticket does not say.
- What happens when the request itself is wrong, for example when the list is missing or is not a list of copies?
