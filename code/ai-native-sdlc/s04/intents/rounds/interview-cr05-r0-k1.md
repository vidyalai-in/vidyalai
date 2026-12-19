# Intent: Show borrowing history

Status: draft

## Problem

Members can see the loans they have open now, but not what they borrowed before. Once a loan is returned it no longer
appears in the member's loan list (`GET /members/{id}/loans` shows only loans that are still out), so a member has no
way to look back at what they borrowed.

## Who it affects

- Members, who want to see what they have borrowed in the past.
- Staff, who will be asked to help members find this.

## What they want

Let members see what they borrowed in the past. The ticket asks for `GET /members/{id}/history`, which returns a list
of past loans. Each entry shows the title and the author of the item borrowed.

## Rules and limits

- The list holds only loans that have been returned. Loans still out are not in it.
- Each entry shows only the title and the author. No borrowing or return dates are shown.
- The list shows returns from the last 365 days only.

## Out of scope

- Nothing has been ruled out yet. See Open questions.

## Open questions

1. Is the 365 days counted back from today, or from the return date of each loan? (Not yet asked.)
2. Can a member remove entries from their history? (Not yet asked.)
3. In what order should the entries appear? (Not yet asked.)
