# Intent: Overdue loans list for the desk

Status: draft

## Problem

Library desk staff phone members whose loans are overdue, but the system gives them no list to work from. Loans
already record when each item is due and, once it comes back, when it was returned. Nothing in the system lists the
loans that are past their due date and still not returned.

## Who it affects

- Desk staff, who would phone the members on the list.
- Members with a loan that is at least a week overdue. They appear on the list by card number, not by name.

## What they want

A spreadsheet of overdue loans that the desk can open and use to phone each member. The ticket asks for it to be
available at `GET /reports/overdue.csv` as CSV text with a header row.

Each row is one member and shows:

- the member's id and card number;
- how many overdue loans the member has;
- the oldest due date among those loans;
- how many days late the oldest loan is;
- `owed_cents`: what the member owes now, plus the late fees building up on the overdue loans in that row.

The rows are ordered so that the member who is longest overdue comes first.

The list has no titles and no member names. It has no phone number either.

## Rules and limits

- Only loans that are 7 or more days late are on the list.
- A loan on the list is not yet returned.
- Each row is one member.
- Rows run from the longest overdue member to the shortest.
- `owed_cents` is in cents: what the member owes now, plus the late fees building up on the overdue loans in that row.
- The list has no titles and no member names.
- The list has no phone number.
- The output is CSV text with a header row.
- If no loan is 7 or more days late, the list is just the header row.

## Out of scope

- Sending reminders to members by the system. The desk phones them.
- Titles of the items. The requester does not want them.

## Open questions

- Where does the desk get the phone number it needs to phone a member? The list does not carry one.
- Who may download the list: desk staff only, or any staff member? (Not known yet.)
- From which day is a loan overdue: the day after its due date, or the due date itself? (Not known yet.)
- Do closed days (the library is closed on Sundays) count toward how late a loan is? (Not known yet.)
- Should any member or loan be left off the list, for example a member the desk has been asked not to phone? (Not
  known yet.)
- If the list can't be produced, what should the desk be told? (Not known yet.)
- How often will the desk download the list, and does it need to be current each time? (Not known yet.)
- Roughly how many members could be on the list at one time? (Not known yet.)
