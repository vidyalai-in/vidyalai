# Intent: Show borrowing history

Status: draft

## Problem

Members cannot see what they borrowed in the past. Today, the member's loan list shows only loans that are still
open. Once a copy is returned, the loan drops out of that list and the member has no way to look it up again.

Titles and authors are not kept in Lendline. They are held by the legacy catalogue, which the library shares with
other libraries. So the history a member sees has to be built from loan records plus catalogue data.

The ticket does not say why members need this. That is an open question.

## Who it affects

- Members, who want to see what they borrowed.
- Library staff, who may also need to look up a member's history.

## What they want

Members can see a list of their past loans. Each entry in the list shows the title and the author of the item
borrowed.

- "Past" means loans that have already been returned. Loans that are still open are not in this list. Open loans
  are already on the member's loans list.
- Only loans returned in the last 365 days are shown.
- The most recently returned loan comes first.

## Rules and limits

- The list holds only returned loans.
- Only loans returned in the last 365 days are shown.
- Entries are ordered by most recent return first.
- Each entry shows the title and the author. The requester has not asked for anything else.

## Out of scope

- Open loans. They are already on the member's loans list and are not part of this list.
- Anything the ticket does not mention. Anything not listed under "What they want" is not part of this request
  unless the requester adds it below.

## Open questions

1. Should each entry show more than title and author, such as the date borrowed or the date returned?
   The requester does not know. (Answered in round 1: "I don't know".)
2. Is the 365 days counted back from today, or from each loan's return date? Is 365 days the same limit for every
   member?
3. Should staff see the same list, with the same 365-day limit, when they look up a member?
4. Why is this needed now? The ticket does not say.

## Interview log

- Round 1
  - Q: Does "past" mean only returned loans, or also open loans?
    A: Only loans that have already been returned. Open loans are not included.
  - Q: Should each entry show anything besides title and author, such as dates?
    A: I don't know. The ticket specifies only title and author.
  - Q: How far back should the list go, and in what order?
    A: Only loans returned in the last 365 days are shown, and the most recently returned comes first.
