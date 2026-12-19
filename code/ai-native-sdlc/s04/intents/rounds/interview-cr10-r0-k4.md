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
- "items" is the number of overdue loans for the member, not the number of copies.
- "owed_cents" is what the member owes now, plus the late fees building up on their overdue loans.

## Rules and limits

- Only loans 7 or more days late are on the list. Loans less than 7 days late are left off.
- The format is CSV, with a header row.
- The rows are sorted by how many days late the loan is, the most days late first.
- The owed amount includes the late fees building up on the member's overdue loans, plus what they owe now.
  Lendline does not do this today: it works out a late fee only when a copy is returned.

Nothing else has been stated yet. See Open questions.

## Out of scope

- Sending reminders or other messages to members through the outbox. Not asked for.
- Recording that a call was made, or changing a loan because of a call. Not asked for.

## Open questions

- Who may download the list: any member of staff, or only the desk? (Requester: don't know.)
- The desk has to phone people, but the sheet described has no name or phone number, and Lendline stores no phone
  number for members. Where should the desk get a phone number from, or should Lendline store one? (Requester:
  don't know.)
- Are copies marked missing left off the list? (Requester: don't know.)
- How often must the list be up to date: whenever the desk opens it, or once each morning? (Requester: don't know.)
- Should each download of the list be recorded in the audit log, with who downloaded it and when? (Requester: don't
  know.)
