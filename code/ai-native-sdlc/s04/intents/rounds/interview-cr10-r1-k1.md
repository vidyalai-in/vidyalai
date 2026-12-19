# Intent: Overdue loans list for the desk

Status: draft

## Problem

Lendline has no list of overdue loans. Nothing in the app shows which loans are past their due date, so the
desk has no list to work from when it phones members about items that have not come back.

## Who it affects

- Desk staff, who would phone members from the list.
- Members who have a loan past its due date. Their details would appear on the list.

## What they want

- A spreadsheet of overdue loans, so the desk can phone people about them.
- It is downloaded from `GET /reports/overdue.csv` and returns CSV text with a header row.
- Each row shows `owed_cents`: what the member owes now, plus the late fees building up on their overdue loans in
  that row.

## Rules and limits

- The file is CSV text with a header row.
- Titles are left off the sheet, because whoever sees it shouldn't learn what people read.
- `owed_cents` is what the member owes now, plus the late fees building up on their overdue loans in that row.

## Out of scope

- Sending messages to members. The ticket asks for a spreadsheet for phone calls.
- Titles, as above.

## Open questions

- Where the desk gets a phone number for each member. Members have a name, an email and a card number on
  record, but no phone number. The requester does not know.
- Who downloads the list, and how often: each time the desk asks, or once a day. The requester does not know.
- Whether each row is one overdue loan, or one member with all of their overdue loans. The wording of
  `owed_cents` ("in that row") depends on this.
- Whether a loan counts as overdue from the day after its due date, or only after a grace period.
- Which member details each row shows, so the desk can find and phone the member.
