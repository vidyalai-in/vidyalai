# Intent: Overdue loans list for the desk

Status: draft

## Problem

Lendline has no list of overdue loans. Nothing in the app shows which loans are past their due date, so the
desk has no list to work from when it phones members about items that have not come back.

## Who it affects

- Desk staff, who would phone members from the list.
- Members who have a loan that is 7 or more days late. Their details would appear on the list.

## What they want

- A spreadsheet of overdue loans, so the desk can phone people about them.
- It is downloaded from `GET /reports/overdue.csv` and returns CSV text with a header row.
- One row per member who has overdue loans. Each row shows:
  - `member_id` and `card_number`, so the desk can look the member up;
  - `items`: how many of that member's loans are overdue;
  - `owed_cents`: what the member owes now, plus the late fees building up on their overdue loans in that row.

## Rules and limits

- The file is CSV text with a header row.
- A loan counts as overdue when it is 7 or more days late.
- There is one row per member. `items` counts that member's overdue loans.
- Titles are left off the sheet, because whoever sees it shouldn't learn what people read.
- The sheet has no phone number column.
- `owed_cents` is what the member owes now, plus the late fees building up on their overdue loans in that row.

## Out of scope

- Sending messages to members. The ticket asks for a spreadsheet for phone calls.
- Titles, as above.
- A phone number column, as above.

## Open questions

- Where the desk gets a phone number for each member. Members have a name, an email and a card number on
  record, but no phone number. The requester does not know.
- Who downloads the list, and how often: each time the desk asks, or once a day. The requester does not know.
- Whether the 7 days are counted from the day after the due date, or from the due date itself. The requester does
  not know.
- Whether `owed_cents` includes late fees on this member's loans that are less than 7 days late, or only on the
  overdue loans in the row. Pending the requester's answer.
