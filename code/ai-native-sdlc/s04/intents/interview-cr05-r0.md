# Intent: Show borrowing history

Status: draft

## Problem

Members can see the loans they have open now, but not what they borrowed before. Once a loan is returned it no longer
appears in the member's loan list (`GET /members/{id}/loans` shows only loans that are still out), so a member has no
way to look back at what they borrowed.

## Who it affects

- Members, who want to see what they have borrowed in the past.

## What they want

Let members see what they borrowed in the past. The ticket asks for `GET /members/{id}/history`, which returns a list
of past loans. Each entry shows the title and the author of the item borrowed.

## Rules and limits

- The list holds only loans that have been returned. Loans still out are not in it.
- Each entry shows only the title and the author. No borrowing or return dates are shown.
- The list shows returns from the last 365 days, counted back from today.
- The most recently returned entries come first.

## Out of scope

- Nothing has been ruled out yet. See Open questions.

## Open questions

1. Can a member remove entries from their own history, or is it permanent until they fall outside the 365 days?
   The requester did not know the answer.
