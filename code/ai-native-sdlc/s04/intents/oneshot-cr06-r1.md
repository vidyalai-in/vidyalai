# Intent: Show titles in the loans list

Status: draft

## Problem

The loans list for a member shows each loan as a copy number and its dates. It does not say what the item is.
Someone looking at what they have out cannot tell the books apart from the list alone, so they have to find the
titles somewhere else. Library staff who look up a member's loans see the same thing.

The loans service does not hold titles or authors. The legacy catalogue does, and the loans list does not pass
them on today.

## Who it affects

- Members who look at the loans on their own account.
- Library staff who look up a member's loans while helping them.

## What they want

Each item in the loans list shows the title and the author of the item on that loan. The list keeps everything
it shows today.

The ticket gives no reason beyond the request itself. The reading is that a list of copy numbers does not tell a
person what they borrowed, and a list with titles does.

## Rules and limits

- The loans list keeps its current fields.
- Each item in the loans list gets two more fields: `title` and `author`.

Nothing else in the ticket is a rule.

## Out of scope

- Any other endpoint or screen. The ticket names only the loans list for a member.
- Changes to the legacy catalogue, or moving titles and authors into the loans service.

## Open questions

1. What should an item show for title and author when they cannot be found, for example because the catalogue does
   not know the work, or cannot be reached at the time?
2. How should a work with more than one author show its author?
3. Which loans belong in the list? Today it shows only loans that are still open. Should returned loans show titles
   too?
4. Should the single-loan view show the title and author as well? The ticket does not mention it.
