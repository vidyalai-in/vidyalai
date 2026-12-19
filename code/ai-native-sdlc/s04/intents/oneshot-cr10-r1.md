# Intent: Overdue loans spreadsheet for the desk

Status: draft

## Problem

The library desk phones members whose books are overdue, but there is no way to see every overdue loan in one
place. Lendline can list the open loans of one member at a time, and nothing lists overdue loans across members.
To find who to call, staff would have to check member by member.

## Who it affects

- Desk staff, who would open the list and phone the members on it.
- Members with overdue loans, who would be phoned.
- Anyone else who could open the file. It identifies members who have not returned items on time, so who may
  open it is an open question.

## What they want

A spreadsheet of overdue loans that the desk can use to phone people. It is delivered as CSV text with a header
row, from `GET /reports/overdue.csv`.

The reason given is that the desk needs to phone people about overdue items, and needs one list to do it from.

## Rules and limits

- The file lists overdue loans.
- The file is CSV text, and its first row is a header row.
- It is fetched with `GET /reports/overdue.csv`.

## Out of scope

Not asked for in this ticket:

- Sending anything to members, including reminders, or writing to the outbox.
- Recording the calls the desk makes, or what came of them.
- Changing loans, holds, fines or members.
- Any screen for the desk. The ticket asks for the file only.

## Open questions

1. What counts as overdue, and as of when? The moment the file is requested, or the end of a day? Do days when
   the library is closed count? Is there a grace period?
2. Who may open the file? Staff only, or members as well?
3. Which columns should it have? The ticket asks only for a header row.
4. The desk phones people, but the member record holds no phone number today. Where should the number come from?
5. Should the file include titles and authors? They are held in the legacy catalogue, not in Lendline.
6. Should the file show what each member owes in fines?
7. In what order should the rows come?
8. Should the file be made when it is asked for, or built once a day with the other scheduled work?
9. Is one file with every overdue loan acceptable, however many there are?
