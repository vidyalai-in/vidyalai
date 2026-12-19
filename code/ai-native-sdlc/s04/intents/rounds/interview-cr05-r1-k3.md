# Intent: Show borrowing history

Status: draft

## Problem

Members cannot see what they borrowed in the past. Today, a member's loan list shows only loans that are still
open. Once a copy is returned, that loan no longer appears in any list the member can see.

Titles and authors are not kept in Lendline. The legacy catalogue, which other libraries also use, holds them.

The ticket does not say why members need this. That is an open question.

## Who it affects

- Members, who want to see what they borrowed.
- Library staff, who may also need to look up a member's history.

## What they want

Members can see a list of their past loans. Each entry shows the title and the author of the item borrowed.
Staff can look up a member's history and see the same list.

## Rules and limits

- "Past" means loans that have already been returned. Loans that are still open are not in this list.
- Only loans returned in the last 365 days are shown. The requester knows of no other period for any member.
- Entries are ordered by most recent return first.
- Each entry shows the title and the author. The requester has not asked for anything else.
- Staff see the same list and limit when they look up a member's history.
- A staff member must give a reason with each lookup. A lookup without a reason is refused.
- Each staff lookup of a member's history is recorded in the audit log.

## Out of scope

- Open loans. They are already on the member's loans list and are not part of this list.
- Anything the ticket does not mention. Anything not listed under "What they want" is not part of this request
  unless the requester adds it below.

## Open questions

1. Should each entry show more than title and author, such as the date borrowed or the date returned?
   The requester does not know, so this stays open.
2. Why is this needed now? The ticket does not say what problem it solves for members or staff.
