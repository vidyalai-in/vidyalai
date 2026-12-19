# Intent: No late fees for closed days

Status: draft

## Problem

When a member returns a borrowed item late, the late fine counts every calendar day after the due date. If the
library was closed for some of those days, the member is charged for time when they could not have brought the item
back. Today the system has no notion of closed days in the fine, so those days are charged anyway.

## Who it affects

- Members who return an item after its due date, where some of the days in between were days the library was closed.
- Staff who take returns and see the fine that results.
- The library, whose late fine income goes down by the fines that are no longer charged.

## What they want

When a loan is returned, the late fine is charged only for the days the library was open after the due date. A day
on which the library was closed does not add to the fine.

## Rules and limits

- The library does not charge members for days it is closed.
- The change is to the fine charged when a loan is returned (`POST /loans/{id}/return`).
- No new endpoints.

## Out of scope

- New endpoints. The ticket asks for none.
- Any change to the interface beyond the fine charged on return. The ticket names no other change.

## Open questions

- Which days are closed? The code already has a closure setting: Sundays by default, plus a list of extra closed
  dates. Nothing uses it yet. Is that the closure schedule to use, and who sets the extra closed dates, given that no
  new endpoint is wanted?
- Does a closed day count when the due date itself falls on a closed day? Does the first day of lateness start on
  the next open day?
- Does a closed day count when the item is returned on that day? Can returns be taken on closed days at all?
- Should the due date move past closed days, or should only the fine change? The ticket asks only about the fine.
- Does the change apply to fines already charged before it goes live? If so, are they refunded or adjusted, or left
  as they are?
- Does the change apply to loans that are already open when it goes live?
