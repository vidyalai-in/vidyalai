# Intent: No late fees for closed days

Status: draft

## Problem

When a loan comes back after its due date, the member is charged a fine for every calendar day it was late. The
library's closed days count as late days too, so a member can be charged for days when the library was not open.
The ticket asks for the library to stop charging for those days.

Today the library already keeps a record of its closed days: a weekly closed day (Sunday by default) and a list of
extra closed dates. The fine calculation does not look at that record, so closed days are charged in full.

## Who it affects

- Members who return a loan after its due date across one or more days the library was closed. They are the ones
  overcharged today.
- Staff who take returns. The fine they see on a return will change.
- Members' balances. Fines add to what a member owes, and the amount owed can stop a member borrowing. A smaller
  fine therefore also changes that.
- The library, which would collect less in late fees.

## What they want

Stop charging a late fee for any day the library is closed. The member is charged only for late days on which the
library was open.

The change is seen when a loan is returned through `POST /loans/{id}/return`: the fine charged there is the one that
changes. No new endpoints are wanted.

## Rules and limits

- No late fee is charged for a day the library is closed.
- The fine is still charged when the loan is returned through `POST /loans/{id}/return`.
- No new endpoints.

## Out of scope

- New endpoints, of any kind.
- Any change to the fine beyond the late fee charged on return. The ticket says nothing about other fines, payments
  or balances.

## Open questions

1. Which days count as closed? Is the library's existing record of closed days (the weekly closed day and the list of
   extra dates) the source of truth? If so, who keeps the extra dates up to date, for example public holidays and
   one-off closures?
2. Does a day count as closed if the library was open for only part of it, or on a reduced timetable?
3. Which time zone decides whether a day was closed? Times are stored in UTC, and a return late in the evening may fall
   on a different date in the library's local time.
4. If the due date itself falls on a closed day, does that change anything? The ticket does not say whether the due
   date moves.
5. If the loan is returned on a closed day, is any fine charged for that day?
6. Does this apply to fines that were already charged before the change goes live? Should those be corrected, refunded
   or left alone?
7. Does the daily late-fee rate stay as it is? The ticket does not mention the rate.
8. Does this affect anything besides the fine charged on return, such as when a loan counts as overdue or when a
   member is reminded?
9. What is the reason behind the ticket? The ticket states the rule but gives no reason, so the intent cannot record
   one.
