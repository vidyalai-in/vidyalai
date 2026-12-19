# Intent: Overdue list for the desk

Status: draft

## Problem

The desk needs to phone members who have overdue loans, but there is no list of them. Each loan has a due date and
stays open until it is returned. Today the loans service can show the open loans of one member at a time, but nothing
gathers the overdue loans of all members into one place.

## Who it affects

- Desk staff, who would phone members from the list.
- Members with overdue loans, whose details would appear in the list.

## What they want

A spreadsheet of overdue loans, so that the desk can phone people. It is to be served as CSV text with a header row,
from `GET /reports/overdue.csv`.

## Rules and limits

- The list has one row per member.
- Only loans that are 7 or more days late count.
- The columns are: member_id, card_number, items, oldest_due_on, days_late, owed_cents.
- `items` is the number of the member's loans that are 7 or more days late.
- `owed_cents` is what the member owes now, including the late fees building up on the overdue loans in that row,
  not only fees already charged.
- It is CSV text, and its first row is a header row.
- When no loan is 7 or more days late, the file is only the header row.

Everything else about the list is still to be decided. See Open questions.

## Out of scope

- The ticket asks for no change to how loans, due dates, fines or holds work.
- The ticket asks for no messages to members. The desk phones them.

## Open questions

- Where does the desk get members' phone numbers? The list has no phone column, and the requester does not know the
  source. A member record holds a name, an email address and a card number, but no phone number.
- Why is card_number in the list, and does the desk need it to phone anyone? The requester does not know.
- How is `days_late` counted from the due date? The requester does not know.
- When does a loan first count as overdue? The requester has only said that 7 or more days late is the limit. What
  happens when a due date falls on a day the library is closed? The requester does not know.
- Late fees: today a late fee is charged only when a loan is returned. The requester wants fees that are still
  building up on unreturned loans to be included in `owed_cents`. How those fees are worked out is not yet decided.
- Who may download the list: staff only, or any member of staff? The requester does not know. Should each download be
  recorded?
- Is the list only fetched on demand, or also produced by the daily job at 07:00 UTC? The requester does not know.
