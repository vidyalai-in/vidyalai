# Intent: Overdue loans list for the desk

Status: draft

## Problem

The library desk wants to phone members whose loans are overdue, and needs a list to work from. Today Lendline
has no list of overdue loans. It can show the loans of one member at a time, and nothing gives the desk every
overdue loan in one place. Without that list, the desk cannot easily find who to call.

## Who it affects

- Desk staff, who would use the list to phone people.
- Members with overdue loans, who would receive those calls.

## What they want

- A spreadsheet of overdue loans that the desk can open and use to phone people.
- It is downloaded from Lendline at /reports/overdue.csv.
- The file is CSV text with a header row.

## Rules and limits

- The list is of overdue loans.
- The format is CSV, with a header row.
- The list has no separate column for late fees. The requester says the amount owed per member already includes
  the late fees building up on that member's overdue loans, plus what they owe now. This conflicts with how
  Lendline works today (see Open questions).

Nothing else has been stated yet. See Open questions.

## Out of scope

- Sending reminders or other messages to members through the outbox. Not asked for.
- Recording that a call was made, or changing a loan because of a call. Not asked for.

## Open questions

- Who may download the list: any member of staff, or only the desk?
- Lendline stores no phone number for members (it holds name, email and card number). Where should the desk get
  a phone number from, or should Lendline store one?
- What the desk needs on each row. Which member and loan details are needed, and which should be left out?
- What counts as overdue: any loan not returned by its due date? Are there any loans that should not count?
- Late fees: the requester says the owed amount already includes late fees on overdue loans. Lendline has no field
  called owed_cents. The owed amount it does have (balance_cents on a member) counts only fines already charged,
  and a late fee is charged only when the copy is returned. Which is wanted: the amount owed as Lendline holds it
  today, or an amount that also counts late fees still building up on loans not yet returned?
- Which loans should be on the list: every open loan past its due date, or only some of them?
- How should the list be sorted, and how up to date must it be when the desk opens it?
- Should a download of the list be recorded in the audit log?
