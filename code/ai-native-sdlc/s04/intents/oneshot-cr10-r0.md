# Intent: Overdue loans spreadsheet for the desk

Status: draft

## Problem

The library desk has no way to see, in one place, which loans are overdue. Lendline records when each loan is due
(`due_on`) and when it comes back, but the only ways to read loans today are per member, one member at a time
(`GET /members/{id}/loans`) and per loan (`GET /loans/{id}`). Nothing lists open loans across all members, so the
desk cannot work down the list of people to phone about items that are late.

## Who it affects

- Desk staff, who would open the spreadsheet and phone members.
- Members with overdue loans, who would be phoned about them. They are not asked to do anything in the app.

## What they want

A spreadsheet of overdue loans that the desk can open and use to phone people.

- It is a CSV file, returned by `GET /reports/overdue.csv`.
- The first row is a header row.
- Each further row is one overdue loan.

## Rules and limits

- The file lists overdue loans only.
- It is for the desk, to phone people.

## Out of scope

- Sending reminders to members automatically. The request is for the desk to phone people.
- Changing loans, holds, fines or members from this report.
- Anything else in the app, beyond producing this file.

## Open questions

1. What makes a loan "overdue"? Is it any open loan (not yet returned) whose due date has passed, and is the due
   date counted in library open days or in calendar days?
2. Which details go in each row? The request only says the desk will phone people. The members table holds a name,
   email and card number, and no phone number. Where do the phone numbers come from, and should they be added to the
   app?
3. Should each row say which item is late (title, author, or copy and work id)? Titles and authors live in the legacy
   catalogue, which can be down.
4. Should the file hold every overdue loan at once, or only a page of them? The rest of the app returns lists in
   pages of 50, so this needs a decision.
5. Which order should the rows come in, for example the most overdue first?
6. Who may download the file? The request names the desk, but does not say whether only staff may call it or whether
   members must be kept out.
7. Should downloading the file leave a record in the audit log, given that it contains member contact details?
8. Should the file include loans that were returned late, or only loans that are still out now?
9. What should the file be called when downloaded, and should the response carry a file name?
