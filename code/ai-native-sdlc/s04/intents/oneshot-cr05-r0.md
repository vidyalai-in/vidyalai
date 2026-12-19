# Intent: Show borrowing history

Status: draft

## Problem

A member cannot see what they have borrowed in the past. The member-facing loan list shows only loans that are still
open, so once a copy is returned, the member has no way in the app to see that they had it or what it was.

## Who it affects

Members of the library, who borrow copies and want to look back at their own reading.

## What they want

A way for a member to see a list of their past loans. Each entry shows the title and the author of the work that was
borrowed. The ticket asks for a read-only view, looked up by member.

## Rules and limits

- The list is of past loans.
- Each entry shows the title and the author.

## Out of scope

Nothing in the ticket is explicitly excluded. Loans that are still open are not mentioned, so they are treated as an
open question below.

## Open questions

- Does "past loans" mean only loans that have been returned, or also loans that are still open? Today the loan list
  shows open loans only.
- Should the list include every past loan, or only loans from a certain period?
- How should entries be ordered, and should the list be paged? If it is paged, how many entries per page?
- Titles and authors are held by the legacy catalogue, not by the lending app. What should a member see for an entry
  when the catalogue does not know the work, or cannot be reached at that moment?
- Should staff be able to see a member's history, or only the member?
- How long should a loan stay in the history: is there a point after which it is no longer shown?
- Why is this wanted? The ticket does not say what problem it solves for members or for the library.
