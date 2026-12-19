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
- The requester describes the sheet's columns as: member_id, card_number, items, oldest_due_on, days_late and
  owed_cents. The sheet has no member names and no titles.

## Rules and limits

- The list is of overdue loans.
- The format is CSV, with a header row.
- The owed amount on each row includes the late fees building up on that member's overdue loans, plus what they
  owe now. Lendline does not do this today: it works out a late fee only when a copy is returned (see Open
  questions).

Nothing else has been stated yet. See Open questions.

## Out of scope

- Sending reminders or other messages to members through the outbox. Not asked for.
- Recording that a call was made, or changing a loan because of a call. Not asked for.

## Open questions

- Who may download the list: any member of staff, or only the desk? (Requester: don't know.)
- The desk has to phone people, but the sheet described has no name or phone number, and Lendline stores no phone
  number for members. Where should the desk get a phone number from, or should Lendline store one? (Requester:
  don't know.)
- What counts as overdue: any loan not returned by its due date? Are any loans to be left out?
- What does "items" count: overdue loans, or the copies on them?
- Does owed_cents cover all the money the member owes, or only the overdue loans?
- How often must the list be up to date: whenever the desk opens it, or once each morning? (Requester: don't know.)
- How should the list be sorted? Not yet discussed.
- Should a download of the list be recorded in the audit log? Not yet discussed.
